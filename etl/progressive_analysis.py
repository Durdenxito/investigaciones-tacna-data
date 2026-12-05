"""Durable, sharded analysis results and a small public dashboard snapshot."""
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re

STATES = {'real_application_documented', 'no_real_application_documented', 'insufficient_evidence'}
POLICY_FILES = ('application_assessment.py', 'thesis_sections.py', 'thesis_retrieval.py',
                'thesis_ocr.py', 'thesis_document.py', 'quality_gate.py', 'local_model.json')
SNAPSHOT_FIELDS = ['record_id', 'processing_status', 'application_status', 'review_status',
                   'faculty', 'school', 'program', 'degree_level', 'purpose', 'approach', 'contribution',
                   'execution_start_year', 'execution_end_year', 'academic_status', 'academic_source',
                   'academic_mapping_source', 'model', 'analyzed_at', 'pdf_sha256', 'analysis_policy',
                   'stale', 'evidence_shard', 'categorization_status', 'categorized_at', 'categorization_signature']


def source_revision(record):
    keys = ('titulo', 'abstract', 'enlace', 'fecha_publicacion', 'precision_fecha')
    return hashlib.sha256(json.dumps({k: record.get(k) for k in keys}, sort_keys=True,
                                    ensure_ascii=False).encode()).hexdigest()


def policy_code_hash(root=None):
    root = Path(root or Path(__file__).parent)
    digest = hashlib.sha256()
    for name in POLICY_FILES:
        digest.update((root / name).read_bytes())
    return digest.hexdigest()


def shard_key(record_id):
    return hashlib.sha256(record_id.encode()).hexdigest()[:2]


def public_result(result):
    if not re.fullmatch(r'hdl:20\.500\.(?:12510|12969)/\d+', result.get('record_id', '')):
        raise ValueError('Invalid analysis record identifier')
    if result.get('application_status') not in STATES or result.get('analysis_status') not in ('completed', 'partial_ocr'):
        raise ValueError('Only completed analyses with explicit outcomes can be published')
    if not re.fullmatch('[a-f0-9]{64}', result.get('pdf_sha256', '')):
        raise ValueError('Missing PDF fingerprint')
    if type(result.get('pdf_pages')) is not int or result['pdf_pages'] < 1:
        raise ValueError('Invalid PDF page count')
    stamp = datetime.fromisoformat(result['analyzed_at'].replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('Analysis date must have a timezone')
    keys = ('record_id', 'application_status', 'analysis_status', 'pdf_sha256', 'pdf_pages',
            'model', 'analyzed_at', 'processing_signature', 'analysis_policy', 'source_revision')
    row = {k: result.get(k, '') for k in keys}
    row['review_status'] = 'pending'
    row['categorization_status'] = result.get('categorization_status') or 'not_attempted'
    if row['categorization_status'] not in ('not_attempted','completed','error'):
        raise ValueError('Invalid methodology processing status')
    for key in ('categorized_at','categorization_signature','categorization_processing_signature','categorization_model'):
        if result.get(key): row[key]=result[key]
    if row.get('categorized_at'):
        stamp=datetime.fromisoformat(row['categorized_at'].replace('Z','+00:00'))
        if stamp.tzinfo is None: raise ValueError('Categorization date must have a timezone')
    if result.get('categorization_error'):
        row['categorization_error_type']=str(result['categorization_error']).split(':',1)[0][:80]
    row['academic'] = {k: v for k, v in result.get('academic', {}).items() if k in (
        'faculty', 'school', 'program', 'degree_level', 'academic_status', 'academic_source', 'academic_mapping_source') and isinstance(v, str)}
    claims = result.get('claims', [])
    if not isinstance(claims, list) or len(claims) > 16:
        raise ValueError('Invalid evidence list')
    row['claims'] = []
    for claim in claims:
        if type(claim.get('page')) is not int or not 1 <= claim['page'] <= result['pdf_pages']:
            raise ValueError('Evidence page outside PDF')
        if not isinstance(claim.get('quote'), str) or not 0 < len(claim['quote']) <= 6200:
            raise ValueError('Invalid evidence quote')
        row['claims'].append({k: claim[k] for k in ('dimension', 'label', 'page', 'quote', 'section',
                                                     'evidence_role', 'text_method', 'ocr_confidence') if k in claim})
    if row['application_status'] == 'real_application_documented':
        roles = {c.get('evidence_role') for c in row['claims'] if c.get('section') in ('methodology', 'results', 'conclusions')}
        if not {'execution', 'context', 'outcome'} <= roles:
            raise ValueError('Application lacks own-study execution/context/outcome evidence')
    dimensions = result.get('research_dimensions', {})
    if dimensions:
        from thesis_analysis import LABELS
        clean = {}
        for key in ('purpose','approach','contribution','execution_start_year','execution_end_year'):
            value = dimensions.get(key, '')
            if not value or value == 'not_identified': continue
            dimension = key.removesuffix('_year')
            supported = {str(c['label'])[:4] if key.endswith('_year') else c['label'] for c in row['claims'] if c['dimension'] == dimension}
            if str(value) not in supported or (not key.endswith('_year') and value not in LABELS[key]):
                raise ValueError('Research category lacks a supporting citation')
            clean[key] = value
        row['research_dimensions'] = clean
    return row


def merge_results(existing, incoming):
    merged = dict(existing)
    for result in incoming:
        row = public_result(result)
        old = merged.get(row['record_id'])
        def revision(value):
            return tuple(datetime.fromisoformat((value.get(key) or value['analyzed_at']).replace('Z','+00:00')) for key in ('analyzed_at','categorized_at'))
        if old is None or revision(row) >= revision(old):
            merged[row['record_id']] = row
    return merged


def read_results(output):
    rows = {}
    for path in (Path(output) / 'analysis/records').glob('*.json'):
        payload = json.loads(path.read_text(encoding='utf-8'))
        for rid, row in payload.items():
            if shard_key(rid) != path.stem or row['record_id'] != rid:
                raise ValueError('Analysis shard identifier mismatch')
        rows = merge_results(rows, payload.values())
    return rows


def snapshot(model, rows, academics=None, errors=None, policy=None):
    records = {r['registro_id']: r for r in model['registros']}
    selected = {r['registro_id'] for r in model['hechos'] if r['menciona_tacna']}
    view = []
    for rid in sorted(selected):
        raw = rows.get(rid)
        item = {'record_id': rid, 'processing_status': 'pending', 'application_status': 'not_analyzed',
                'categorization_status':'not_attempted', 'catalog_revision': source_revision(records[rid])}
        if raw:
            stale = (raw.get('source_revision') and raw['source_revision'] != source_revision(records[rid])) or (policy and raw.get('analysis_policy') != policy)
            item.update({k: raw.get(k, '') for k in ('model', 'analyzed_at', 'pdf_sha256', 'review_status', 'analysis_policy')})
            item.update(processing_status='pending' if stale else 'completed',
                        application_status='not_analyzed' if stale else raw['application_status'],
                        stale=bool(stale), evidence_shard=shard_key(rid))
            if not stale:
                item.update({key:raw.get(key,'') for key in ('categorized_at','categorization_signature')})
                item['categorization_status']=raw.get('categorization_status','not_attempted')
        elif rid in (errors or {}):
            item.update(processing_status='error')
        item.update({k: v for k, v in (academics or {}).get(rid, {}).items() if k in ('faculty', 'school', 'program', 'degree_level', 'purpose', 'approach', 'contribution', 'execution_start_year', 'execution_end_year', 'academic_status', 'academic_source', 'academic_mapping_source')})
        if raw:
            item.update({k:v for k,v in raw.get('academic', {}).items() if v and v != 'not_identified' and (not item.get(k) or item[k] == 'not_identified')})
            if not stale:
                item.update(raw.get('research_dimensions', {}))
            else:
                item.update(purpose='not_identified', approach='not_identified', contribution='not_identified', execution_start_year='', execution_end_year='')
        view.append(item)
    return {'schema_version': 1, 'records': view}


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


def write_snapshot(output, model=None, rows=None, errors=None, policy=None):
    from thesis_catalog import write_json
    output = Path(output)
    if policy is None and (output / 'analysis_manifest.json').exists():
        policy = json.loads((output / 'analysis_manifest.json').read_text(encoding='utf-8')).get('analysis_policy') or None
    rows = rows if rows is not None else read_results(output)
    if errors is None and (output / 'analysis_errors.json').exists():
        errors = json.loads((output / 'analysis_errors.json').read_text(encoding='utf-8'))
    model = model or json.loads((output / 'modelo_web.json').read_text(encoding='utf-8'))
    academics = {}
    if (output / 'research_features.csv').exists():
        with (output / 'research_features.csv').open(encoding='utf-8', newline='') as stream:
            academics = {r['record_id']: r for r in csv.DictReader(stream)}
    data = snapshot(model, rows, academics, errors, policy)
    content = json_bytes(data)
    revision = hashlib.sha256(content).hexdigest()
    path = output / 'analysis_snapshot.json'
    temporary = path.with_suffix('.tmp'); temporary.write_bytes(content); temporary.replace(path)
    manifest = {'schema_version': 1, 'revision': revision, 'snapshot': 'analysis_snapshot.json',
                'generated_at': datetime.now(timezone.utc).isoformat(), 'record_count': len(data['records']),
                'analysis_policy': policy or ''}
    write_json(output / 'analysis_manifest.json', manifest)
    with (output / 'analysis_features.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=SNAPSHOT_FIELDS, extrasaction='ignore'); writer.writeheader(); writer.writerows(data['records'])
    return manifest


def preserve_feature_analyses(output):
    """Reapply durable analyses after the metadata ETL rebuilds its CSVs."""
    output = Path(output)
    rows = read_results(output)
    feature = output / 'research_features.csv'
    if rows and feature.exists():
        with feature.open(encoding='utf-8', newline='') as stream:
            reader = csv.DictReader(stream); columns = list(reader.fieldnames); features = list(reader)
        for name in ('analysis_signature', 'analysis_policy'):
            if name not in columns: columns.append(name)
        manifest_path = output / 'analysis_manifest.json'
        policy = json.loads(manifest_path.read_text(encoding='utf-8')).get('analysis_policy') if manifest_path.exists() else None
        view = {r['record_id']: r for r in snapshot(json.loads((output / 'modelo_web.json').read_text(encoding='utf-8')), rows, policy=policy)['records']}
        for row in features:
            if row['record_id'] in rows:
                value = rows[row['record_id']]
                row.update({k: value[k] for k in ('application_status', 'analysis_status', 'review_status', 'analyzed_at')})
                if view.get(row['record_id'], {}).get('stale'):
                    row.update(application_status='not_analyzed', analysis_status='stale_requires_reanalysis')
                row.update(analysis_model=value['model'], analysis_signature=value['processing_signature'], analysis_policy=value.get('analysis_policy', ''))
                if not view.get(row['record_id'], {}).get('stale'):
                    row.update({k:v for k,v in value.get('research_dimensions', {}).items() if k in columns})
                row.update({k:v for k,v in value.get('academic', {}).items() if k in columns and v and v != 'not_identified' and (not row.get(k) or row[k] == 'not_identified')})
        temporary = feature.with_suffix('.tmp')
        with temporary.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns); writer.writeheader(); writer.writerows(features)
        temporary.replace(feature)
        evidence = output / 'research_evidence.csv'
        previous = []
        if evidence.exists():
            with evidence.open(encoding='utf-8', newline='') as stream:
                previous = [r for r in csv.DictReader(stream) if r['record_id'] not in rows]
        columns = ['record_id','dimension','label','page','quote','section','pdf_sha256','review_status','model','evidence_role','text_method','ocr_confidence']
        temporary = evidence.with_suffix('.tmp')
        with temporary.open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore'); writer.writeheader(); writer.writerows(previous)
            for rid, result in rows.items():
                writer.writerows({'record_id':rid, **claim, 'pdf_sha256':result['pdf_sha256'], 'review_status':result['review_status'], 'model':result['model']} for claim in result['claims'])
        temporary.replace(evidence)
    return write_snapshot(output, rows=rows)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(); parser.add_argument('--output', default='data')
    args = parser.parse_args(); print(json.dumps(preserve_feature_analyses(args.output)))
