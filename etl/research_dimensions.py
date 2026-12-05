"""Extract research categories from cited body passages, separately from application decisions."""
from research_features import time_dimensions
from thesis_analysis import ollama_claims, validate_claims

DIMENSIONS = ('purpose', 'approach', 'contribution', 'execution_start', 'execution_end')


def classify_dimensions(passages, model):
    claims = validate_claims(ollama_claims(passages, model, dimensions=DIMENSIONS), passages)
    result = {key:'not_identified' for key in DIMENSIONS[:3]}
    for key in DIMENSIONS:
        values = {claim['label'] for claim in claims if claim['dimension'] == key}
        if key.startswith('execution_'):
            value = next(iter(values)) if len(values) == 1 else ''
            result[key + '_year'] = time_dimensions(value)['publication_year']
        elif values:
            result[key] = next(iter(values)) if len(values) == 1 else 'conflicting_evidence'
    start, end = result['execution_start_year'], result['execution_end_year']
    if start and end and start > end:
        raise ValueError('Research execution period is reversed')
    return result, claims
