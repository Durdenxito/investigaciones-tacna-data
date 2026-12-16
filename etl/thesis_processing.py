"""Full-PDF processing with local OCR, semantic retrieval and auditable assessment."""
import hashlib
import os
import time
import json
from pathlib import Path
from datetime import datetime, timezone

import requests
from thesis_catalog import acquire, record_key, write_json, STORE
from thesis_analysis import MODEL_CONFIG
from thesis_sections import annotate_sections
from thesis_ocr import recover_document_text
from thesis_retrieval import retrieve_evidence, EMBEDDING_MODEL
from application_assessment import audit_delivery, BODY, REAL_STAGES
from progressive_analysis import policy_code_hash
from research_dimensions import categorization_signature, classify_dimensions, select_methodology_passages


def analysis_policy_signature(model=None):
    model = model or MODEL_CONFIG.get('application_model', MODEL_CONFIG['model'])
    response = requests.get('http://127.0.0.1:11434/api/tags', timeout=10)
    response.raise_for_status()
    tags = {r['name']: r['digest'] for r in response.json()['models']}
    value = {'code': policy_code_hash(), 'model': model, 'weights': tags[model], 'embedding': tags[EMBEDDING_MODEL]}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def processing_signature(model=None):
    model = model or MODEL_CONFIG.get('application_model', MODEL_CONFIG['model'])
    names = ['application_assessment.py', 'thesis_sections.py', 'thesis_retrieval.py', 'thesis_ocr.py', 'thesis_processing.py', 'quality_gate.py', 'local_model.json', 'research_dimensions.py', 'thesis_analysis.py']
    digest = hashlib.sha256()
    for name in names:
        digest.update(Path(__file__).with_name(name).read_bytes())
    digest.update(json.dumps({'num_gpu': int(os.environ.get('THESIS_NUM_GPU', '0')),
                              'num_threads': int(os.environ.get('THESIS_NUM_THREADS', '6')),
                              'runtime': os.environ.get('THESIS_RUNTIME_ID', 'local')}, sort_keys=True).encode())
    response = requests.get('http://127.0.0.1:11434/api/tags', timeout=10)
    response.raise_for_status()
    tags = {r['name']: r['digest'] for r in response.json()['models']}
    if model not in tags or EMBEDDING_MODEL not in tags:
        raise ValueError('Required local analysis/embedding model is not installed')
    digest.update(json.dumps({'model': model, 'digest': tags[model], 'embedding_digest': tags[EMBEDDING_MODEL]}, sort_keys=True).encode())
    return digest.hexdigest()


def complete_categorization(result, document, folder, result_path, model, signature, policy, passages=()):
    started=time.monotonic()
    try:
        if document.get('text_quality_version') != 2:
            document=recover_document_text(document, folder/'document.pdf')
            write_json(folder/'document.pages.json',document)
        fallback=passages or [p for p in annotate_sections(document) if p['section'] in ('results','conclusions')]
        selected=select_methodology_passages(document,fallback)
        dimensions,claims=classify_dimensions(selected,model)
        for claim in claims:
            source=next((p for p in document['pages'] if p['page']==claim['page']),{})
            claim.update(text_method=source.get('text_status','pdf_text_layer'),ocr_confidence=source.get('ocr_confidence'))
        dimension_keys={'purpose','approach','contribution','execution_start','execution_end'}
        result['claims']=[c for c in result['claims'] if c['dimension'] not in dimension_keys]+claims
        result.update(research_dimensions=dimensions,categorization_status='completed',
                      categorization_signature=categorization_signature(model,policy),
                      categorization_processing_signature=signature,categorization_model=model)
        result.pop('categorization_error',None)
    except Exception as error:
        result.update(categorization_status='error',categorization_error=f'{type(error).__name__}: {error}'[:300])
        print('CATEGORY ERROR',result['record_id'],result['categorization_error'],flush=True)
    result['categorized_at']=datetime.now(timezone.utc).isoformat()
    result.setdefault('timings',{})['categorization_seconds']=round(time.monotonic()-started,3)
    write_json(result_path,result)
    return result


def process_document(record_id, title, store=STORE, model=None, signature=None, client=None, source_revision=None, policy=None):
    model = model or MODEL_CONFIG.get('application_model', MODEL_CONFIG['model'])
    signature = signature or processing_signature(model)
    category_version=categorization_signature(model,policy)
    folder = Path(store) / record_key(record_id)
    result_path = folder / 'assessment.json'
    saved = None
    if result_path.exists():
        saved = json.loads(result_path.read_text(encoding='utf-8'))
        compatible = saved.get('processing_signature') == signature or (policy and saved.get('analysis_policy') == policy)
        same_source=source_revision is None or saved.get('source_revision') == source_revision
        categories_current=saved.get('categorization_status')=='completed' and saved.get('categorization_signature')==category_version
        if compatible and same_source and categories_current:
            if policy and saved.get('analysis_policy') != policy:
                saved['analysis_policy'] = policy
                write_json(result_path, saved)
            return saved
    changed = bool(saved and source_revision is not None and saved.get('source_revision') != source_revision)
    started = time.monotonic()
    document = acquire(record_id, store, client, refresh=True) if changed else acquire(record_id, store, client)
    timings = {'acquisition_seconds': round(time.monotonic() - started, 3)}
    if saved and compatible and saved['pdf_sha256'] == document['sha256']:
        saved['source_revision'] = source_revision
        if policy: saved['analysis_policy'] = policy
        write_json(result_path, saved)
        if categories_current: return saved
        return complete_categorization(saved,document,folder,result_path,model,signature,policy)
    started = time.monotonic()
    if document.get('text_quality_version') != 2:
        document = recover_document_text(document, folder / 'document.pdf')
        write_json(folder / 'document.pages.json', document)
    timings['ocr_seconds'] = round(time.monotonic() - started, 3)
    started = time.monotonic()
    passages, retrieval = retrieve_evidence(document, title, folder)
    timings['retrieval_seconds'] = round(time.monotonic() - started, 3)
    started = time.monotonic()
    assessment = audit_delivery(passages, title, model)
    timings['classification_seconds'] = round(time.monotonic() - started, 3)
    unresolved = set(document.get('unresolved_ocr_pages', []))
    critical = sorted({p['page'] for p in annotate_sections(document) if p['page'] in unresolved and p['section'] in BODY})
    if critical:
        assessment['application_status'] = 'insufficient_evidence'
        assessment['validation_reasons'].append('unreadable_body_pages')
    detail = assessment.get('stage_candidate', assessment['application_status'])
    if critical:
        detail = 'insufficient_evidence'
    coarse = assessment['application_status']
    assessment.update({'application_status': coarse, 'stage_candidate': detail, 'detail_stage_validated': False})
    text_methods = {p['page']: p for p in document['pages']}
    for claim in assessment['claims']:
        if claim['dimension'] == 'application_stage':
            claim['label'] = coarse
        row = text_methods[claim['page']]
        claim['text_method'] = row.get('text_status', 'pdf_text_layer')
        claim['ocr_confidence'] = row.get('ocr_confidence')
    from research_features import academic_dimensions
    mappings = json.loads(Path(__file__).with_name('academic_units.json').read_text(encoding='utf-8'))
    academic = academic_dimensions({'academic_metadata': document.get('academic_metadata', {}),
                                    'academic_source': document.get('academic_source', ''),
                                    'universidad': 'UPT' if '12969/' in record_id else 'UNJBG'}, mappings)
    result = {**assessment, 'schema_version': 2, 'rubric_version': '2.0', 'record_id': record_id, 'academic': academic,
              'pdf_sha256': document['sha256'], 'pdf_pages': document['page_count'], 'model': model,
              'processing_signature': signature, 'analysis_policy': policy or '',
              'source_revision': source_revision or '', 'retrieval': retrieval, 'timings': timings,
              'analysis_status': 'partial_ocr' if unresolved else 'completed',
              'unresolved_ocr_pages': sorted(unresolved), 'critical_ocr_pages': critical,
              'scope': 'full_pdf_text_index_with_semantic_evidence_retrieval',
              'generative_model_reads_every_page': False,
              'analyzed_at': datetime.now(timezone.utc).isoformat()}
    write_json(result_path, result)
    return complete_categorization(result,document,folder,result_path,model,signature,policy,passages)
