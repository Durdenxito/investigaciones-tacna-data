"""Structural section boundaries; these rules never classify whether a study was applied."""
import re
from research_features import normalize

HEADINGS = [
    ('references', r'(?:referencias(?: bibliograficas)?|bibliografia)'),
    ('annexes', r'(?:anexos?|apendices?)'),
    ('recommendations', r'recomendaciones'),
    ('conclusions', r'conclusiones(?: y recomendaciones)?'),
    ('results', r'(?:resultados(?: y discusion)?|analisis (?:de |e interpretacion de )?resultados|presentacion de resultados|discusion(?: de resultados)?)'),
    ('methodology', r'(?:marco metodologico|metodologia(?: de (?:la )?investigacion)?|diseno metodologico|material(?:es)? y metodo(?:s)?|metodos y materiales|metodo(?:logia)? y tecnicas)'),
    ('background', r'(?:marco teorico|fundamento teorico|fundamentacion teorica|antecedentes(?: de (?:la )?investigacion)?)'),
    ('introduction', r'(?:introduccion|planteamiento del problema|el problema(?: de investigacion)?)'),
    ('abstract', r'(?:resumen|abstract|summary)'),
]


def annotate_sections(document):
    section = 'other'
    pages = []
    for page in document['pages']:
        lines = page['text'].splitlines()
        is_contents = sum(bool(re.search(r'\.{3}|…', line)) for line in lines) >= 3 or sum(
            bool(re.search(r'^\s*\d+(?:\.\d+)+\.?\s+.+\s\d+\s*$', line)) for line in lines) >= 3
        parts, current = [], []
        for line in page['text'].splitlines(keepends=True):
            clean = normalize(line)
            # A contents entry is not a section transition in the actual thesis.
            if not is_contents and not re.search(r'\.{3}|…|\s\d+\s*$', clean) and len(clean) <= 110:
                for _ in range(2):
                    clean = re.sub(r'^(?:capitulo\s+)?(?:[ivxlcdm]+|\d+(?:\.\d+)*)(?:[.:\-]\s*|\s+)', '', clean)
                found = next((name for name, pattern in HEADINGS if re.fullmatch(pattern, clean)), None)
                if section == 'annexes' and found != 'annexes':
                    found = None
                if found and found != section:
                    if current:
                        parts.append({'page': page['page'], 'section': section, 'text': ''.join(current)})
                    section, current = found, []
            current.append(line)
        if current:
            parts.append({'page': page['page'], 'section': 'contents' if is_contents else section, 'text': ''.join(current)})
        pages.extend(parts)
    return pages


def review_packet(document, limit=20000):
    """A review aid, explicitly not a substitute for full-document analysis."""
    parts = annotate_sections(document)
    chosen = [p for p in parts if p['section'] in ('methodology', 'results', 'conclusions')]
    # Include beginnings and endings, not just the most keyword-rich paragraphs.
    result = []
    for section in ('methodology', 'results', 'conclusions'):
        group = [p for p in chosen if p['section'] == section]
        for part in group[:2] + (group[-2:] if len(group) > 2 else []):
            if part not in result:
                result.append(part)
    text = '\n\n'.join(f'[PDF page {p["page"]}; {p["section"]}]\n{p["text"]}' for p in result)
    return text[:limit]
