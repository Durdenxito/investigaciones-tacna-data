"""Academic provenance and time dimensions, independent of the legacy maturity label."""
import json
import re
from datetime import date
from pathlib import Path
import unicodedata


def normalize(value):
    text = ''.join(c for c in unicodedata.normalize('NFD', str(value or '').casefold()) if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s*-\s*', '-', re.sub(r'\s+', ' ', text.replace('–','-').replace('—','-'))).strip()


def time_dimensions(value, prefix='publication'):
    text = str(value or '').strip()
    result = {f'{prefix}_{key}': '' for key in ('year', 'decade', 'month', 'quarter', 'date', 'precision')}
    match = re.fullmatch(r'(\d{4})(?:-(\d{1,2})(?:-(\d{1,2}))?)?', text)
    if not match:
        return result
    year, month, day = match.groups()
    try:
        date(int(year), int(month or 1), int(day or 1))
    except ValueError:
        return result
    result.update({f'{prefix}_year': int(year), f'{prefix}_decade': int(year) // 10 * 10,
                   f'{prefix}_date': year + (f'-{int(month):02}' if month else '') + (f'-{int(day):02}' if day else ''),
                   f'{prefix}_precision': 'day' if day else 'month' if month else 'year'})
    if month:
        result.update({f'{prefix}_month': int(month), f'{prefix}_quarter': (int(month) - 1) // 3 + 1})
    return result


def academic_dimensions(row, mappings=()):
    fields = row.get('academic_metadata') or {}
    first = lambda key: next(iter(fields.get(key) or []), '')
    program_raw = first('thesis.degree.discipline')
    program = re.sub(r'^Escuela\s+Profesional\s+de\s+', '', program_raw, flags=re.I).strip()
    grantor = first('thesis.degree.grantor')
    level = first('thesis.degree.level')
    normalized_level = {'pregrado': 'undergraduate', 'bachiller': 'undergraduate', 'titulo profesional': 'undergraduate',
                        'titulo de segunda especialidad': 'specialization', 'segunda especialidad': 'specialization',
                        'maestria': 'masters', 'maestro': 'masters', 'doctorado': 'doctorate', 'doctor': 'doctorate'}.get(normalize(level), 'not_identified')
    if normalized_level == 'not_identified':
        levels = {'bachelorThesis':'undergraduate', 'masterThesis':'masters', 'doctoralThesis':'doctorate'}
        documented = {levels[value.rsplit('/',1)[-1]] for value in row.get('document_types', []) if value.rsplit('/',1)[-1] in levels}
        if len(documented) == 1: normalized_level = documented.pop()
    result = {'faculty': '', 'school': '', 'program': program, 'degree_level': normalized_level, 'degree_level_raw': level,
              'degree_name': first('thesis.degree.name'), 'degree_grantor': grantor,
              'academic_source': row.get('academic_source', ''), 'academic_mapping_source': '',
              'academic_status': 'explicit_metadata' if fields else 'not_identified',
              'academic_enrichment_error': row.get('academic_enrichment_error', '')}
    for key, label in [('faculty', r'Facultad\s+de\s+[^.;]+'), ('school', r'Escuela\s+(?:Profesional\s+de|de\s+Posgrado|de\s+Post\s*Grado)\b[^.;]*')]:
        match = re.search(label, grantor, re.I)
        if match:
            result[key] = match.group().strip()
    if not result['school'] and re.match(r'^Escuela\s+Profesional\s+de\b', program_raw, re.I):
        result['school'] = program_raw
    result['school'] = re.sub(r'\bPost\s*Grado\b', 'Posgrado', result['school'], flags=re.I)
    matches = [m for m in mappings if m.get('university') == row.get('universidad')
               and program and normalize(m.get('program')) == normalize(program)
               and (not m.get('degree_levels') or normalized_level in m['degree_levels'])]
    if not matches and result['school']:
        candidates = [m for m in mappings if m.get('university') == row.get('universidad')
                      and normalize(m.get('school')) == normalize(result['school'])
                      and (not m.get('degree_levels') or normalized_level in m['degree_levels'])]
        if len({(m.get('faculty'),m.get('school')) for m in candidates}) == 1:
            matches = candidates[:1]
    if len(matches) > 1:
        raise ValueError(f'Ambiguous academic mapping: {program}')
    if matches:
        mapping = matches[0]
        if not mapping.get('source_url'):
            raise ValueError('Academic mappings require a verified source_url')
        for key in ('faculty', 'school'):
            if not result[key]:
                result[key] = mapping.get(key, '')
        result['academic_mapping_source'] = mapping['source_url']
        result['academic_status'] = 'metadata_and_verified_mapping'
    return result


def filter_features(rows, publication_from=None, publication_to=None, execution_from=None, execution_to=None):
    """Year filters keep unknown execution dates out; publication never substitutes for execution."""
    for low, high in ((publication_from, publication_to), (execution_from, execution_to)):
        if low is not None and not 1 <= low <= 9999 or high is not None and not 1 <= high <= 9999:
            raise ValueError('Years must be between 1 and 9999')
        if low is not None and high is not None and low > high:
            raise ValueError('Invalid year range')
    result = []
    for row in rows:
        year = int(row.get('publication_year') or 0)
        if publication_from is not None and year < publication_from or publication_to is not None and (not year or year > publication_to):
            continue
        if execution_from is not None or execution_to is not None:
            start, end = int(row.get('execution_start_year') or 0), int(row.get('execution_end_year') or 0)
            if not start or not end:
                continue
            if execution_from is not None and end < execution_from or execution_to is not None and start > execution_to:
                continue
        result.append(row)
    return result


def build_features(row, record, mappings=(), analysis=None):
    result = {'record_id': record['registro_id'], 'university': row['universidad'],
              **academic_dimensions(row, mappings), **time_dimensions(record['fecha_publicacion']),
              'repository_deposit_date': record['fecha_ingreso_repositorio'],
              'extracted_at': record['fecha_extraccion'],
              'purpose': 'not_identified', 'approach': 'not_identified', 'contribution': 'not_identified',
              'application_status': 'not_analyzed', 'analysis_status': 'not_analyzed',
              'review_status': 'not_reviewed', 'analysis_model': '', 'analyzed_at': '',
              **time_dimensions('', 'execution_start'), **time_dimensions('', 'execution_end')}
    if analysis:
        if analysis.get('record_id') != record['registro_id'] or analysis.get('schema_version') != 1:
            raise ValueError('Analysis belongs to another record or schema')
        result.update({k: analysis[k] for k in ('application_status', 'analysis_status', 'review_status', 'analyzed_at')})
        result['analysis_model'] = analysis.get('model', '')
        for dimension in ('purpose', 'approach', 'contribution'):
            labels = sorted({c['label'] for c in analysis.get('claims', []) if c['dimension'] == dimension})
            result[dimension] = labels[0] if len(labels) == 1 else 'conflicting_evidence' if labels else 'not_identified'
        for key in ('execution_start', 'execution_end'):
            result.update(time_dimensions(analysis.get(key, ''), key))
    return result


def load_analyses(directory):
    if directory is None:
        return {}
    if not Path(directory).is_dir():
        raise ValueError('Analysis directory does not exist')
    result = {}
    for path in Path(directory).glob('*.analysis.json'):
        analysis = json.loads(path.read_text(encoding='utf-8'))
        from thesis_analysis import summarize_analysis, validate_claims
        document = json.loads(path.with_name(path.name.replace('.analysis.json', '.pages.json')).read_text(encoding='utf-8'))
        if analysis.get('pdf_sha256') != document['sha256'] or analysis.get('review_status') != 'pending':
            raise ValueError('Invalid document fingerprint or unsupported review state')
        claims = validate_claims({'claims': analysis['claims']}, document['pages'])
        expected = summarize_analysis(document, analysis['record_id'], analysis['model'], claims, analysis['chunks_analyzed'])
        for key in ('application_status', 'analysis_status', 'execution_start', 'execution_end', 'page_count'):
            if analysis.get(key) != expected[key]:
                raise ValueError(f'Inconsistent saved analysis: {key}')
        identifier = analysis['record_id']
        if identifier in result:
            raise ValueError(f'Multiple analyses for {identifier}; select one before publishing')
        result[identifier] = analysis
    return result


def main():
    import argparse
    import csv

    parser = argparse.ArgumentParser(description='Filter research features by publication or documented execution years')
    parser.add_argument('--input', type=Path, default=Path(__file__).resolve().parents[1] / 'data/research_features.csv')
    parser.add_argument('--output', type=Path, required=True)
    for flag in ('publication-from', 'publication-to', 'execution-from', 'execution-to'):
        parser.add_argument('--' + flag, type=int)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve():
        parser.error('Use a different output file to preserve the complete dataset')
    with args.input.open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        columns = reader.fieldnames
        rows = filter_features(list(reader), args.publication_from, args.publication_to, args.execution_from, args.execution_to)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} records: {args.output}')


if __name__ == '__main__':
    main()
