"""Measured acceptance criteria; abstaining on every thesis cannot pass this gate."""
from datetime import datetime, timezone
import json
from pathlib import Path

from thesis_processing import processing_signature

THRESHOLDS = {'precision_real': 0.90, 'recall_real': 0.75, 'coverage': 0.80, 'binary_accuracy': 0.85}


def build_gate(report, references, model, signature):
    scored = [r for r in references if r['expected_real_context'] is not None]
    reasons = []
    if report.get('scope') != 'full_document_pipeline':
        reasons.append('full_document_pipeline_not_evaluated')
    if report.get('completed_cases') != len(references):
        reasons.append('validation_not_finished')
    if len(scored) < 8 or sum(r['expected_real_context'] for r in scored) < 4 or sum(not r['expected_real_context'] for r in scored) < 3:
        reasons.append('insufficient_positive_or_negative_reference_cases')
    if any(sum(r.get('university') == university for r in scored) < 2 for university in ('UPT', 'UNJBG')):
        reasons.append('both_repositories_must_have_reference_cases')
    for metric, threshold in THRESHOLDS.items():
        if report.get(metric) is None or report[metric] < threshold:
            reasons.append(metric + '_below_threshold')
    if report.get('citation_validation_rate') != 1.0:
        reasons.append('unvalidated_citations')
    if not report.get('published_labels_are_coarse'):
        reasons.append('detailed_stage_labels_have_not_been_validated')
    return {'passed': not reasons, 'reasons': reasons, 'thresholds': THRESHOLDS,
            'processing_signature': signature, 'model': model,
            'validated_at': datetime.now(timezone.utc).isoformat(), 'sample_size': len(scored),
            'reference_review': 'assistant_document_review_no_independent_human_reviewer',
            'metrics': {k: report.get(k) for k in THRESHOLDS},
            'validated_scope': 'documented_real_application_binary_only', 'detail_stage_validated': False,
            'limitation': 'Preliminary convenience sample; not a guarantee of catalog-wide accuracy.'}


def require_gate(path, model=None):
    gate = json.loads(Path(path).read_text(encoding='utf-8'))
    if not gate.get('passed'):
        raise ValueError('Catalog analysis is blocked: measured quality thresholds have not passed')
    if model and gate['model'] != model:
        raise ValueError('The requested model differs from the validated model')
    if gate['processing_signature'] != processing_signature(gate['model']):
        raise ValueError('Analysis code or model changed after validation; evaluate again')
    return gate
