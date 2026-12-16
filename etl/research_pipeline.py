"""Recolecta ambas universidades y publica el modelo web y Power BI."""
import argparse
import json
import re
import requests
from pathlib import Path
from repository_metadata import collect_repository_records, RepositoryClient
from research_model import build_research_model, publish_research_model
from research_features import load_analyses
from repository_metadata import enrich_academic_metadata


def validate_capture_path(path, root):
    resolved = path.resolve()
    if not resolved.is_relative_to((root / 'data').resolve()):
        raise ValueError('La captura debe estar dentro de data/ del proyecto.')
    return resolved


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--desde-json', type=Path, help='Reprocesar captura sin red')
    parser.add_argument('--from-json', dest='desde_json', type=Path, help='Replay a saved capture')
    parser.add_argument('--analysis-dir', type=Path, help='Directory of page-validated *.analysis.json files')
    parser.add_argument('--enrich-limit', type=int, default=0, help='Fetch explicit academic metadata for up to N records')
    parser.add_argument('--enrich-university', choices=['UPT', 'UNJBG'], help='Limit academic enrichment to one university')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    config = json.loads((root / 'etl/config.json').read_text(encoding='utf-8'))
    if args.desde_json:
        saved = json.loads(validate_capture_path(args.desde_json, root).read_text(encoding='utf-8'))
        raw, coverage = saved['registros'], saved['cobertura']
    else:
        raw, coverage = collect_repository_records(config)
    if args.enrich_limit < 0:
        parser.error('--enrich-limit must be nonnegative')
    cache_path = root / 'data/academic_metadata.json'
    academic_cache = json.loads(cache_path.read_text(encoding='utf-8'))['records'] if cache_path.exists() else {}
    enriched, attempts = [], 0
    metadata_client = RepositoryClient()
    for row in raw:
        handle = row.get('handle') or next(iter(re.findall(r'20\.500\.\d+/\d+', row.get('enlace',''))), '')
        cached = academic_cache.get('hdl:' + handle)
        if cached and not row.get('academic_metadata'):
            row = {**row, **{key:cached[key] for key in ('academic_metadata','academic_source','document_types')}}
        if attempts < args.enrich_limit and (not args.enrich_university or row['universidad'] == args.enrich_university):
            attempts += 1
            try:
                row = enrich_academic_metadata(row, client=metadata_client)
            except (ValueError, RuntimeError, requests.RequestException) as error:
                row = {**row, 'academic_enrichment_error': str(error)}
        enriched.append(row)
    raw = enriched
    model = build_research_model(raw, coverage)
    if config['oaipmh_output_dir'] != 'data':
        raise ValueError('La publicacion compartida debe usar data/.')
    mappings = json.loads((root / 'etl/academic_units.json').read_text(encoding='utf-8'))
    analyses = load_analyses(args.analysis_dir)
    result = publish_research_model(model, root / 'data', raw=raw, academic_mappings=mappings, analyses=analyses)
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
