"""Reproducible reference comparison; packet tests and full-document coverage stay separate."""
import argparse
import importlib.util
import json
from pathlib import Path
import time
import re

from thesis_catalog import STORE, acquire, record_key, write_json

REAL_STAGES = {'real_world_pilot', 'operational_use_documented', 'existing_intervention_evaluated', 'real_application_documented'}
UNKNOWN_STAGES = {'insufficient_evidence', 'conflicting_evidence', 'not_analyzed', 'model_error'}


def metrics(cases, predictions):
    counts = {'tp': 0, 'tn': 0, 'fp': 0, 'fn': 0, 'abstentions': 0, 'abstained_positive': 0, 'abstained_negative': 0,
              'errors': 0, 'scored': 0, 'ambiguous_references': 0}
    exact = 0
    details = []
    for case in cases:
        expected = case['expected_real_context']
        prediction = predictions.get(case['record_id'], {'application_status': 'model_error'})
        stage = prediction['application_status']
        if expected is None:
            counts['ambiguous_references'] += 1
            continue
        counts['scored'] += 1
        if stage == 'model_error':
            counts['errors'] += 1
        unknown = stage in UNKNOWN_STAGES
        if unknown:
            counts['abstentions'] += 1
            counts['abstained_positive' if expected else 'abstained_negative'] += 1
        actual = stage in REAL_STAGES
        key = ('tp' if actual else 'fn') if expected else ('fp' if actual else 'tn')
        if not unknown:
            counts[key] += 1
        correct = not unknown and prediction.get('stage_candidate', stage) in case['acceptable_stages']
        exact += correct
        details.append({'record_id': case['record_id'], 'expected_real': expected, 'predicted_stage': stage,
                        'binary_correct': actual == expected and not unknown, 'stage_correct': correct,
                        'abstained': unknown})
    tp, fp, fn = counts['tp'], counts['fp'], counts['fn']
    ratio = lambda numerator, denominator: numerator / denominator if denominator else None
    return {**counts, 'precision_real': ratio(tp, tp + fp), 'recall_real': ratio(tp, tp + fn + counts['abstained_positive']),
            'binary_accuracy': ratio(counts['tp'] + counts['tn'], counts['scored']),
            'coverage': ratio(counts['scored'] - counts['abstentions'], counts['scored']),
            'stage_accuracy': ratio(exact, counts['scored']), 'cases': details}


def packet_for(case, document):
    from thesis_sections import annotate_sections
    parts = annotate_sections(document)
    pages = {p['page']: p for p in document['pages']}
    result = []
    for n in case['review_pages']:
        if n not in pages:
            continue
        sections = [p for p in parts if p['page'] == n]
        section = max(sections, key=lambda p:len(p['text']))['section'] if sections else 'other'
        result.append({'page': n, 'text': pages[n]['text'][:1250], 'section': section})
    return result


def baseline_prediction(module, pages, model):
    claims = module.validate_claims(module.ollama_claims(pages, model), pages)
    stages = {c['label'] for c in claims if c['dimension'] == 'application_stage'}
    stage = next(iter(stages)) if len(stages) == 1 else 'conflicting_evidence' if stages else 'insufficient_evidence'
    dimensions = {c['dimension'] for c in claims}
    if stage in REAL_STAGES and not {'context', 'procedure', 'outcome'} <= dimensions:
        stage = 'insufficient_evidence'
    return {'application_status': stage, 'claims': claims}


def citation_validation_rate(cases, predictions):
    import re
    from research_features import normalize
    valid, total = 0, 0
    for case in cases:
        result = predictions.get(case['record_id'], {})
        if not result.get('claims'):
            continue
        document = acquire(case['record_id'])
        pages = {p['page']: normalize(re.sub(r'\s+', ' ', p['text'])) for p in document['pages']}
        for claim in result['claims']:
            total += 1
            quote = normalize(re.sub(r'\s+', ' ', claim['quote']))
            valid += bool(quote) and quote in pages.get(claim['page'], '')
    return valid / total if total else None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--references', type=Path, default=Path('evaluation/review_cases.json'))
    parser.add_argument('--split', choices=['calibration', 'holdout'], required=True)
    parser.add_argument('--version', required=True, help='Immutable experiment name, e.g. baseline or candidate-v2b')
    parser.add_argument('--model', help='Override the application-assessment model for this experiment')
    parser.add_argument('--scope', choices=['packet', 'full'], default='packet')
    parser.add_argument('--write-gate', action='store_true')
    args = parser.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', args.version):
        parser.error('Use a simple experiment name without path separators')
    cases = [c for c in json.loads(args.references.read_text(encoding='utf-8')) if c['split'] == args.split]
    directory = Path('evaluation/results') / args.version / args.split
    if args.scope == 'full':
        directory /= 'full'
    if args.version == 'baseline' and args.scope != 'packet':
        parser.error('The frozen baseline is a packet experiment')
    if args.write_gate and (args.scope != 'full' or args.split != 'holdout'):
        parser.error('Only the full holdout evaluation may create a quality gate')
    directory.mkdir(parents=True, exist_ok=True)
    if args.version == 'baseline':
        source = Path('D:/Ollama/evaluation/baseline/thesis_analysis.py')
        spec = importlib.util.spec_from_file_location('frozen_baseline', source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    else:
        import thesis_analysis as module
    predictions = {}
    if args.scope == 'full':
        from thesis_processing import processing_signature, process_document
        model = args.model or module.MODEL_CONFIG.get('application_model', module.MODEL_CONFIG['model'])
        signature = processing_signature(model)
        experiment = {'processing_signature': signature, 'references_sha256': __import__('hashlib').sha256(args.references.read_bytes()).hexdigest(), 'model': model}
        manifest_path = directory / 'experiment.json'
        if manifest_path.exists() and json.loads(manifest_path.read_text(encoding='utf-8')) != experiment:
            raise ValueError('Experiment code/model/references changed; use a new version name')
        write_json(manifest_path, experiment)
    for case in cases:
        path = directory / (record_key(case['record_id']) + '.json')
        if path.exists():
            result = json.loads(path.read_text(encoding='utf-8'))
            if args.scope == 'full' and result.get('application_status') != 'model_error' and result.get('processing_signature') != signature:
                raise ValueError('Cached experiment uses different code/model; use a new version name')
        else:
            started = time.monotonic()
            try:
                document = acquire(case['record_id'])
                pages = packet_for(case, document)
                if args.scope == 'full':
                    result = process_document(case['record_id'], case['title'], model=model, signature=signature)
                elif args.version == 'baseline':
                    result = baseline_prediction(module, pages, module.MODEL_CONFIG['model'])
                else:
                    from application_assessment import assess_application
                    result = assess_application(pages, case['title'], args.model)
                result.update({'pdf_sha256': document['sha256'], 'pdf_pages': document['page_count'],
                               'packet_pages': case['review_pages'], 'extraction_flagged_ocr': document['needs_ocr']})
            except Exception as error:
                result = {'application_status': 'model_error', 'error': f'{type(error).__name__}: {error}'}
            result.update({'record_id': case['record_id'], 'scope': 'full_document_pipeline' if args.scope == 'full' else 'review_packet_not_full_document',
                           'elapsed_seconds': round(time.monotonic() - started, 2)})
            write_json(path, result)
        predictions[case['record_id']] = result
        print(case['record_id'], result['application_status'], result.get('elapsed_seconds'), flush=True)
        write_json(directory / 'metrics.json', metrics(cases, predictions))
    report = metrics(cases, predictions)
    report['scope'] = 'full_document_pipeline' if args.scope == 'full' else 'reference packets from real PDFs; not catalog accuracy'
    report['completed_cases'] = len(predictions)
    report['citation_validation_rate'] = citation_validation_rate(cases, predictions)
    report['published_labels_are_coarse'] = all(r['application_status'] in {
        'real_application_documented', 'no_real_application_documented', 'insufficient_evidence', 'model_error'} for r in predictions.values())
    report['reference_reviewer'] = 'assistant; no independent external reviewer'
    write_json(directory / 'metrics.json', report)
    if args.write_gate:
        from quality_gate import build_gate
        if processing_signature(model) != signature:
            raise ValueError('Code/model changed during evaluation; cannot certify this run')
        gate = build_gate(report, cases, model, signature)
        write_json('evaluation/quality_gate.json', gate)
    print(json.dumps({k:v for k,v in report.items() if k != 'cases'}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
