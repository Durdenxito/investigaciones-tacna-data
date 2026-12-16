"""Checkpoint each result to Drive; compute and PDF caches stay in the Colab VM."""
import json
import shutil
import time
import requests
from pathlib import Path


def save_checkpoint(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
    temporary.replace(path)


def restore_checkpoints(destination, store, signature, policy=None, revisions=None):
    from thesis_catalog import write_json, record_key
    count = 0
    for path in Path(destination).glob('*/*.json'):
        result = json.loads(path.read_text(encoding='utf-8'))
        if record_key(result.get('record_id', '')) != path.stem:
            raise ValueError('Checkpoint identifier does not match its filename')
        compatible = result.get('processing_signature') == signature or (policy and result.get('analysis_policy') == policy)
        # A changed source must still be available for PDF-fingerprint verification before reuse.
        if compatible and result.get('analysis_status') in ('completed', 'partial_ocr'):
            write_json(Path(store) / path.stem / 'assessment.json', result)
            count += 1
    return count


def run_session(project, persistent, hours=4, publisher=None, priority_university='', priority_from=2021, prefetch=True):
    from concurrent.futures import ThreadPoolExecutor
    from repository_metadata import RepositoryClient
    from thesis_catalog import STORE, export_results, record_key, write_json, acquire
    from thesis_processing import process_document, analysis_policy_signature
    from quality_gate import require_gate
    from progressive_analysis import write_snapshot, public_result, shard_key, merge_results
    from research_dimensions import categorization_signature
    project, persistent = Path(project), Path(persistent)
    gate = require_gate(project / 'evaluation/quality_gate.json')
    policy = analysis_policy_signature(gate['model'])
    category_version=categorization_signature(gate['model'],policy)
    records = json.loads((project / 'data/catalog_queue.json').read_text(encoding='utf-8'))
    records.sort(key=lambda r: (bool(priority_university and r['university'] != priority_university),
                                (r.get('publication_year') or 0) < priority_from, -(r.get('publication_year') or 0)))
    revisions = {r['record_id']: r.get('source_revision', '') for r in records}
    checkpoints = persistent / 'checkpoints'
    restored = restore_checkpoints(checkpoints, STORE, gate['processing_signature'], policy, revisions)
    print(f'Restored {restored} compatible results. Priority affects order, not catalog inclusion.', flush=True)
    started = time.monotonic(); exported = 0; client = RepositoryClient(); future = None
    errors = {}
    for path in (persistent / 'errors').glob('*.json'):
        row = json.loads(path.read_text(encoding='utf-8')); errors[row['record_id']] = row

    def publish():
        export_results(records, STORE, project / 'data', gate['processing_signature'], policy)
        analyses = []
        for row in records:
            path = STORE / record_key(row['record_id']) / 'assessment.json'
            if path.exists():
                value = json.loads(path.read_text(encoding='utf-8'))
                if value.get('analysis_policy') == policy and value.get('source_revision') == revisions[row['record_id']]:
                    analyses.append(public_result(value))
        shards = {}
        for value in analyses:
            shards.setdefault(shard_key(value['record_id']), {})[value['record_id']] = value
        for key, batch in shards.items():
            path = project / 'data/analysis/records' / (key + '.json')
            previous = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
            write_json(path, merge_results(previous, batch.values()))
        manifest = write_snapshot(project / 'data', rows={a['record_id']:a for a in analyses}, errors=errors, policy=policy)
        for name in ('research_features.csv', 'research_evidence.csv', 'analysis_features.csv', 'analysis_manifest.json', 'analysis_snapshot.json'):
            target = persistent / name; temporary = target.with_suffix('.tmp')
            shutil.copyfile(project / 'data' / name, temporary); temporary.replace(target)
        if publisher:
            try:
                snapshot_rows = json.loads((project / 'data/analysis_snapshot.json').read_text(encoding='utf-8'))['records']
                published = publisher.publish(analyses, policy, snapshot_rows, errors)
                print('Dashboard publication:', published['status'], flush=True)
                write_json(persistent / 'publication_status.json', published | {'updated_at': manifest['generated_at']})
            except Exception as error:
                write_json(persistent / 'publication_status.json', {'status':'retry_pending', 'error':type(error).__name__, 'updated_at':manifest['generated_at']})
                print('Dashboard publication failed; results are safe in Drive. Will retry on the next batch.', flush=True)

    def reusable(row):
        path = STORE / record_key(row['record_id']) / 'assessment.json'
        if not path.exists(): return False
        previous = json.loads(path.read_text(encoding='utf-8'))
        return previous.get('analysis_policy') == policy and previous.get('source_revision') == revisions[row['record_id']] and previous.get('analysis_status') in ('completed', 'partial_ocr') and previous.get('categorization_status')=='completed' and previous.get('categorization_signature')==category_version

    pending = [r for r in records if not reusable(r)]
    executor = ThreadPoolExecutor(max_workers=1) if prefetch else None
    publish()
    try:
        for index, row in enumerate(pending):
            if time.monotonic() - started > hours * 3600:
                print('Session budget reached. Run this cell again to continue.', flush=True); break
            if index % 25 == 0: require_gate(project / 'evaluation/quality_gate.json')
            if shutil.disk_usage(STORE).free < 2 * 1024**3: raise RuntimeError('VM disk is full; Drive checkpoints are safe.')
            if future:
                try: future.result()
                except Exception: pass  # The normal acquisition below retries a failed prefetch.
            if executor and index + 1 < len(pending):
                future = executor.submit(acquire, pending[index + 1]['record_id'], STORE, RepositoryClient())
            key = record_key(row['record_id'])
            try:
                result = process_document(row['record_id'], row['title'], model=gate['model'], signature=gate['processing_signature'],
                                          client=client, source_revision=revisions[row['record_id']], policy=policy)
                save_checkpoint(checkpoints / key[:2] / (key + '.json'), result)
                errors.pop(row['record_id'], None); (persistent / 'errors' / (key + '.json')).unlink(missing_ok=True)
                print(index + 1, '/', len(pending), row['record_id'], result['application_status'], 'categories='+result.get('categorization_status','not_attempted'), result.get('timings', {}), flush=True)
                folder = STORE / key
                if folder.resolve().is_relative_to(Path('/content').resolve()):
                    for name in ('document.pdf','document.pages.json','review_packet.txt','semantic_index.json','semantic_index.npz'):
                        (folder / name).unlink(missing_ok=True)
            except Exception as error:
                if isinstance(error, requests.ConnectionError) and '127.0.0.1' in str(error):
                    raise RuntimeError('Ollama is unavailable; checkpoints are safe.') from error
                value = {'record_id':row['record_id'], 'error':f'{type(error).__name__}: {error}'}
                errors[row['record_id']] = value; write_json(persistent / 'errors' / (key + '.json'), value)
                print('ERROR', row['record_id'], str(error), flush=True)
            if time.monotonic() - exported > 300:
                publish(); exported = time.monotonic()
    finally:
        if executor: executor.shutdown(wait=False, cancel_futures=True)
        publish()
    print('Results and evidence saved in', persistent, flush=True)
