"""Import legacy checkpoints only when their exact validated code/runtime can be proved."""
import hashlib
import json
import os
from pathlib import Path
import zipfile
import requests
from progressive_analysis import POLICY_FILES, source_revision
from session_runner import save_checkpoint


def migrate_legacy(project, persistent, gate, policy):
    project, persistent = Path(project), Path(persistent)
    bundle, prior_gate = persistent / 'previous_bundle.zip', persistent / 'previous_quality_gate.json'
    if not bundle.exists() or not prior_gate.exists(): return 0
    old_gate = json.loads(prior_gate.read_text(encoding='utf-8'))
    if not old_gate.get('passed') or old_gate.get('model') != gate['model']: return 0
    with zipfile.ZipFile(bundle) as archive:
        required = {'etl/' + name for name in (*POLICY_FILES, 'thesis_processing.py')} | {'data/modelo_web.json'}
        if not required <= set(archive.namelist()): return 0
        if any(archive.read('etl/' + name) != (project / 'etl' / name).read_bytes() for name in POLICY_FILES):
            print('Legacy classifier differs: old results remain archived and will be reanalyzed.', flush=True)
            return 0
        digest = hashlib.sha256()
        for name in ('application_assessment.py','thesis_sections.py','thesis_retrieval.py','thesis_ocr.py',
                     'thesis_processing.py','quality_gate.py','local_model.json'):
            digest.update(archive.read('etl/' + name))
        old_model = json.loads(archive.read('data/modelo_web.json'))
    digest.update(json.dumps({'num_gpu':int(os.environ.get('THESIS_NUM_GPU','0')),
                             'num_threads':int(os.environ.get('THESIS_NUM_THREADS','6')),
                             'runtime':os.environ.get('THESIS_RUNTIME_ID','local')},sort_keys=True).encode())
    response = requests.get('http://127.0.0.1:11434/api/tags', timeout=10); response.raise_for_status()
    tags = {r['name']:r['digest'] for r in response.json()['models']}
    digest.update(json.dumps({'model':gate['model'],'digest':tags[gate['model']],
                              'embedding_digest':tags['embeddinggemma:latest']},sort_keys=True).encode())
    legacy_signature = digest.hexdigest()
    if legacy_signature != old_gate.get('processing_signature'):
        print('Legacy runtime cannot be proved identical; checkpoints were preserved but not relabeled.', flush=True)
        return 0
    old_revisions = {r['registro_id']:source_revision(r) for r in old_model['registros']}
    current = json.loads((project / 'data/modelo_web.json').read_text(encoding='utf-8'))
    current_revisions = {r['registro_id']:source_revision(r) for r in current['registros']}
    count = 0
    for path in (persistent / 'checkpoints').glob('*/*.json'):
        row = json.loads(path.read_text(encoding='utf-8')); rid = row['record_id']
        if rid in current_revisions and row.get('processing_signature') == legacy_signature and old_revisions.get(rid) == current_revisions[rid] and not row.get('analysis_policy'):
            row.update(analysis_policy=policy, source_revision=current_revisions[rid], compatibility_validated_by=gate['processing_signature'])
            save_checkpoint(path, row); count += 1
    return count
