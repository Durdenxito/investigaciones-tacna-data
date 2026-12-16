"""Resumable document acquisition and catalog processing, with a measured quality gate."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import csv
import os
import shutil
from collections import Counter
import requests
from datetime import datetime, timezone

from repository_metadata import RepositoryClient, resolve_thesis_pdf
from thesis_document import download_public_file, extract_pdf
from thesis_sections import review_packet

STORE = Path(os.environ.get('THESIS_STORE', 'D:/Ollama/catalog'))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(path)


def record_key(record_id):
    return hashlib.sha256(record_id.encode()).hexdigest()[:24]


def build_queue(model_path, output_path):
    model = json.loads(Path(model_path).read_text(encoding='utf-8'))
    selected = {r['registro_id'] for r in model['hechos'] if r['menciona_tacna']}
    years = {r['registro_id']: r['anio_id'] for r in model['hechos']}
    from progressive_analysis import source_revision
    rows = [{'record_id': r['registro_id'], 'title': r['titulo'], 'source_revision': source_revision(r),
             'publication_year': years[r['registro_id']],
             'university': r['repositorio_id'].removeprefix('repo_').upper()}
            for r in model['registros'] if r['registro_id'] in selected]
    if not rows or len(rows) != len(selected) or any(r['university'] not in ('UPT', 'UNJBG') for r in rows):
        raise ValueError('Invalid Tacna catalog queue')
    rows.sort(key=lambda r: record_key('tacna-catalog-v1:' + r['record_id']))
    write_json(output_path, rows)
    return rows


def acquire(record_id, store=STORE, client=None, refresh=False):
    from pypdf.errors import PdfReadError
    folder = Path(store) / record_key(record_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'document.pages.json'
    if path.exists() and not refresh:
        saved = json.loads(path.read_text(encoding='utf-8'))
        if saved.get('record_id') != record_id:
            raise ValueError('Cached PDF text belongs to a different record')
        return saved
    client = client or RepositoryClient()
    pdf_path = folder / 'document.pdf'
    document = None
    if not refresh and pdf_path.exists() and (folder / 'source.json').exists():
        try:
            content = pdf_path.read_bytes()
            source = json.loads((folder / 'source.json').read_text(encoding='utf-8'))['url']
            document = extract_pdf(content)
        except (ValueError, PdfReadError, OSError):
            document = None
    if document is None:
        source = resolve_thesis_pdf(record_id, client)
        content, source = download_public_file(source, get=client.get)
        if not content.startswith(b'%PDF-'):
            raise ValueError('Repository did not return a PDF')
        document = extract_pdf(content)
        write_json(folder / 'source.json', {'record_id': record_id, 'url': source})
        temporary = pdf_path.with_suffix('.pdf.tmp')
        temporary.write_bytes(content)
        temporary.replace(pdf_path)
    document.update({'record_id': record_id, 'source': source})
    academic = getattr(client, 'academic_records', {})
    if isinstance(academic, dict):
        document.update(academic.get(record_id, {}))
    write_json(path, document)
    (folder / 'review_packet.txt').write_text(review_packet(document), encoding='utf-8')
    return document


def export_results(records, store, output, signature, policy=None):
    """Publish features and evidence separately from the unchanged web/legacy CSV contracts."""
    output = Path(output)
    feature_path = output / 'research_features.csv'
    with feature_path.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames
        features = {r['record_id']: r for r in reader}
    if 'analysis_signature' not in columns:
        columns.append('analysis_signature')
    if 'analysis_policy' not in columns:
        columns.append('analysis_policy')
    selected_ids = {r['record_id'] for r in records}
    for rid, feature in features.items():
        if rid in selected_ids and feature.get('analysis_status') in ('completed', 'partial_ocr') and feature.get('analysis_signature') != signature:
            feature.update({'application_status': 'not_analyzed', 'analysis_status': 'stale_requires_reanalysis'})
    evidence_path = output / 'research_evidence.csv'
    temporary = evidence_path.with_suffix('.csv.tmp')
    evidence_columns = ['record_id', 'dimension', 'label', 'page', 'quote', 'section', 'pdf_sha256',
                        'review_status', 'model', 'evidence_role', 'text_method', 'ocr_confidence']
    with temporary.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=evidence_columns)
        writer.writeheader()
        for row in records:
            path = Path(store) / record_key(row['record_id']) / 'assessment.json'
            if not path.exists():
                continue
            result = json.loads(path.read_text(encoding='utf-8'))
            if result.get('processing_signature') != signature and (not policy or result.get('analysis_policy') != policy):
                continue
            if row.get('source_revision') and result.get('source_revision') != row['source_revision']:
                features[row['record_id']].update(application_status='not_analyzed', analysis_status='stale_requires_reanalysis')
                continue
            if row['record_id'] not in features:
                continue
            features[row['record_id']].update({
                'application_status': result['application_status'], 'analysis_status': result['analysis_status'],
                'review_status': 'pending', 'analysis_model': result['model'], 'analyzed_at': result['analyzed_at'],
                'analysis_signature': result['processing_signature'], 'analysis_policy': result.get('analysis_policy', '')})
            features[row['record_id']].update({key:value for key,value in result.get('research_dimensions', {}).items() if key in columns})
            for claim in result['claims']:
                writer.writerow({'record_id': row['record_id'], **claim, 'pdf_sha256': result['pdf_sha256'],
                                 'review_status': 'pending', 'model': result['model']})
    temporary.replace(evidence_path)
    temporary = feature_path.with_suffix('.csv.tmp')
    with temporary.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(features.values())
    temporary.replace(feature_path)


def run_catalog(records, store, gate_path, output):
    from quality_gate import require_gate
    from thesis_processing import process_document
    gate = require_gate(gate_path)
    store = Path(store)
    store.mkdir(parents=True, exist_ok=True)
    lock = (store / 'worker.lock').open('a+b')
    if os.name == 'nt':
        import msvcrt
        lock.seek(0)
        if not lock.read(1):
            lock.write(b'0'); lock.flush()
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise RuntimeError('A catalog worker is already running')
    else:
        import fcntl
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    client = RepositoryClient()
    states = {}
    for row in records:
        path = store / record_key(row['record_id']) / 'state.json'
        if path.exists():
            states[row['record_id']] = json.loads(path.read_text(encoding='utf-8'))
        assessed = path.with_name('assessment.json')
        if assessed.exists():
            result = json.loads(assessed.read_text(encoding='utf-8'))
            if result.get('processing_signature') == gate['processing_signature']:
                states[row['record_id']] = {'record_id': row['record_id'], 'status': result['analysis_status'],
                    'application_status': result['application_status'], 'processing_signature': gate['processing_signature']}
    elapsed = []
    exported_at = 0
    summary_path = Path(output) / 'catalog_processing_summary.json'
    def publish_summary(status, current=None):
        counts = Counter(s['status'] for s in states.values())
        completed = counts['completed'] + counts['partial_ocr']
        average = sum(elapsed[-20:]) / len(elapsed[-20:]) if elapsed else None
        summary = {'status': status, 'pid': os.getpid(), 'scope': 'mentions_tacna', 'total': len(records),
                   'visited': len(states), 'completed_or_partial': completed, 'counts': dict(counts),
                   'remaining_unvisited': len(records) - len(states), 'current_record': current,
                   'mean_recent_seconds_per_record': average,
                   'eta_hours_rough': average * max(0, len(records)-completed) / 3600 if average else None,
                   'processing_signature': gate['processing_signature'], 'model': gate['model'],
                   'updated_at': datetime.now(timezone.utc).isoformat()}
        write_json(summary_path, summary)
    publish_summary('running')
    export_results(records, store, output, gate['processing_signature'])
    try:
        for index, row in enumerate(records):
            rid = row['record_id']
            previous = states.get(rid, {})
            if previous.get('processing_signature') == gate['processing_signature'] and previous.get('status') in ('completed', 'partial_ocr'):
                continue
            if shutil.disk_usage(store).free < 2 * 1024**3:
                raise RuntimeError('Less than 2 GiB free on D:; processing stopped without deleting documents')
            if index % 25 == 0:
                require_gate(gate_path, gate['model'])
            publish_summary('running', rid)
            started = time.monotonic()
            state = None
            for attempt in range(1, 4):
                try:
                    result = process_document(rid, row['title'], store, gate['model'], gate['processing_signature'], client)
                    state = {'record_id': rid, 'status': result['analysis_status'], 'application_status': result['application_status'],
                             'processing_signature': gate['processing_signature'], 'attempts': attempt}
                    break
                except Exception as error:
                    request = getattr(error, 'request', None)
                    url = getattr(request, 'url', '') or ''
                    if isinstance(error, requests.ConnectionError) and url.startswith('http://127.0.0.1:11434'):
                        raise RuntimeError('Local model service unavailable; restart the worker after restoring Ollama') from error
                    state = {'record_id': rid, 'status': 'processing_error', 'error': f'{type(error).__name__}: {error}', 'attempts': attempt}
                    if attempt < 3:
                        time.sleep(min(10, attempt * 2))
            state['elapsed_seconds'] = round(time.monotonic() - started, 2)
            state['updated_at'] = datetime.now(timezone.utc).isoformat()
            states[rid] = state
            write_json(store / record_key(rid) / 'state.json', state)
            elapsed.append(state['elapsed_seconds'])
            print(index + 1, '/', len(records), rid, state['status'], state.get('application_status', state.get('error')), flush=True)
            publish_summary('running')
            if not exported_at or time.monotonic() - exported_at >= 600:
                export_results(records, store, output, gate['processing_signature'])
                exported_at = time.monotonic()
        export_results(records, store, output, gate['processing_signature'])
        publish_summary('completed_with_gaps' if any(s['status'] != 'completed' for s in states.values()) else 'completed')
    except BaseException:
        publish_summary('stopped')
        raise
    finally:
        lock.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--records', type=Path, default=Path('data/catalog_queue.json'), help='JSON array of records with record_id')
    parser.add_argument('--build-queue', action='store_true', help='Create the queue from the Tacna web model and exit')
    parser.add_argument('--store', type=Path, default=STORE)
    parser.add_argument('--acquire-only', action='store_true')
    parser.add_argument('--limit', type=int)
    parser.add_argument('--gate', type=Path, default=Path('evaluation/quality_gate.json'))
    parser.add_argument('--output', type=Path, default=Path('data'))
    args = parser.parse_args()
    if args.build_queue:
        rows = build_queue(Path(__file__).resolve().parents[1] / 'data/modelo_web.json', args.records)
        print(f'{len(rows)} Tacna records queued')
        return
    records = json.loads(args.records.read_text(encoding='utf-8'))
    if not args.acquire_only:
        run_catalog(records[:args.limit] if args.limit else records, args.store, args.gate, args.output)
        return
    client = RepositoryClient()
    started = time.monotonic()
    for index, row in enumerate(records[:args.limit] if args.limit else records, 1):
        rid = row['record_id']
        folder = args.store / record_key(rid)
        try:
            document = acquire(rid, args.store, client)
            state = {'record_id': rid, 'status': 'downloaded', 'pages': document['page_count'], 'sha256': document['sha256']}
        except Exception as error:
            state = {'record_id': rid, 'status': 'download_error', 'error': f'{type(error).__name__}: {error}'}
        state['updated_at'] = datetime.now(timezone.utc).isoformat()
        write_json(folder / 'state.json', state)
        print(index, rid, state['status'], state.get('pages', state.get('error')), f'{time.monotonic()-started:.0f}s', flush=True)


if __name__ == '__main__':
    main()
