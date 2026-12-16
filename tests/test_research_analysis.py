import csv
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from research_features import academic_dimensions, filter_features, load_analyses, time_dimensions
from research_model import build_research_model, publish_research_model
from repository_metadata import parse_full_record, enrich_academic_metadata, resolve_thesis_pdf, RepositoryClient
from thesis_analysis import analyze_document, ollama_claims, page_chunks, validate_claims, LABELS
from thesis_document import download_public_file, extract_pdf

TEXT = ('Resultados: Se utilizo el sistema en el centro de salud de Tacna durante 2023. '
        'Se registraron 60 atenciones y el tiempo promedio disminuyo de 20 a 15 minutos. '
        'La ejecucion comenzo en 2023 y termino en 2024.')


def document(text=TEXT, needs_ocr=False):
    return {'sha256': 'test-fingerprint', 'page_count': 1, 'pages': [{'page': 1, 'text': text, 'needs_ocr': needs_ocr}], 'needs_ocr': needs_ocr}


def claim(dimension, label, quote=TEXT):
    return {'dimension': dimension, 'label': label, 'page': 1, 'quote': quote, 'section': 'results'}


def record():
    return {'titulo': 'Estudio en Tacna', 'universidad': 'UPT', 'enlace': 'https://hdl.handle.net/20.500.12969/1',
            'fecha_publicacion': '2025', 'abstract': 'Implementado en la empresa', 'materias': 'http://purl.org/pe-repo/ocde/ford#2.02.04'}


class ResearchAnalysisTest(unittest.TestCase):
    def test_enrichment_reuses_scraper_session_and_clears_previous_error(self):
        client = Mock()
        response = Mock(status_code=200)
        html = '<table><tr><td>dc.title</td><td>Tacna</td></tr><tr><td>thesis.degree.discipline</td><td>Ingenieria de Sistemas</td></tr></table>'
        response.iter_content.return_value = [html.encode()]
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        client.get.return_value = response
        result = enrich_academic_metadata({**record(), 'academic_enrichment_error': 'old 403'}, client=client)
        self.assertEqual(result['academic_metadata']['thesis.degree.discipline'], ['Ingenieria de Sistemas'])
        self.assertNotIn('academic_enrichment_error', result)
        self.assertEqual(client.get.call_args.kwargs, {'stream': True, 'allow_redirects': False})
        self.assertEqual(RepositoryClient().session.headers['User-Agent'], 'Mozilla/5.0')

    def test_scraper_pdf_discovery_deduplicates_and_rejects_ambiguity(self):
        client = Mock()
        link = '<a href="/bitstream/handle/20.500.12969/1/tesis.pdf?sequence=1">PDF</a>'
        client.get.return_value.text = link + link
        self.assertIn('tesis.pdf', resolve_thesis_pdf('hdl:20.500.12969/1', client))
        client.get.return_value.text = link + link.replace('tesis.pdf?sequence=1', 'restringido.pdf?sequence=2&isAllowed=n')
        self.assertIn('tesis.pdf', resolve_thesis_pdf('hdl:20.500.12969/1', client))
        client.get.return_value.text = link + link.replace('tesis.pdf', 'anexo.pdf')
        with self.assertRaisesRegex(ValueError, '2 PDF'):
            resolve_thesis_pdf('hdl:20.500.12969/1', client)

    def test_academic_provenance_is_not_inferred_from_topic(self):
        row = {**record(), 'materias': 'Ingenieria de sistemas', 'abstract': 'Facultad de Ingenieria'}
        result = academic_dimensions(row)
        self.assertEqual(result['faculty'], '')
        self.assertEqual(result['academic_status'], 'not_identified')
        row['academic_metadata'] = {'thesis.degree.discipline': ['Ingenieria de Sistemas'],
            'thesis.degree.grantor': ['Universidad Privada de Tacna. Facultad de Ingenieria'], 'thesis.degree.level': ['Pregrado']}
        self.assertEqual(academic_dimensions(row)['faculty'], 'Facultad de Ingenieria')
        self.assertEqual(academic_dimensions(row)['degree_level'], 'undergraduate')
        mapping = {'university': 'UPT', 'program': 'Ingenieria de Sistemas', 'school': 'Escuela de Sistemas', 'source_url': 'https://example.test/catalogo'}
        self.assertEqual(academic_dimensions(row, [mapping])['school'], 'Escuela de Sistemas')
        self.assertEqual(academic_dimensions({**row, 'universidad': 'UNJBG'}, [mapping])['school'], '')
        with self.assertRaises(ValueError):
            academic_dimensions(row, [mapping, mapping])

    def test_full_html_keeps_degree_fields(self):
        html = '<table><tr><td>dc.title</td><td>Tacna</td></tr><tr><td>thesis.degree.grantor</td><td>UPT. Facultad de Ingenieria</td></tr></table>'
        result = parse_full_record(html, '20.500.12969/1', 'https://repositorio.upt.edu.pe')
        self.assertIn('thesis.degree.grantor', result['academic_metadata'])

    def test_time_precision_and_distinct_execution_filters(self):
        self.assertEqual(time_dimensions('2025')['publication_month'], '')
        self.assertEqual(time_dimensions('2025-05')['publication_quarter'], 2)
        self.assertEqual(time_dimensions('2025-02-30')['publication_year'], '')
        rows = [{'publication_year': 2025, 'execution_start_year': 2018, 'execution_end_year': 2019},
                {'publication_year': 2024, 'execution_start_year': 2023, 'execution_end_year': 2024},
                {'publication_year': 2026, 'execution_start_year': '', 'execution_end_year': ''}]
        self.assertEqual(filter_features(rows, execution_from=2023), [rows[1]])
        self.assertEqual(filter_features(rows, publication_from=2025), [rows[0], rows[2]])
        with self.assertRaises(ValueError):
            filter_features(rows, publication_from=2025, publication_to=2020)

    def test_invented_quote_page_label_and_abstract_application_are_rejected(self):
        for changes in [{'quote': 'Texto inventado que no aparece en esta tesis.'}, {'page': 9},
                        {'label': 'currently_in_production'}, {'section': 'abstract'}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                validate_claims({'claims': [{**claim('application_stage', 'real_world_pilot'), **changes}]}, document()['pages'])

    def test_real_context_requires_procedure_and_observed_results(self):
        only_stage = analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': [claim('application_stage', 'real_world_pilot')]})
        self.assertEqual(only_stage['application_status'], 'insufficient_evidence')
        claims = [claim('application_stage', 'real_world_pilot'), claim('context', 'context_documented'),
                  claim('procedure', 'procedure_documented'), claim('outcome', 'outcome_documented')]
        result = analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': claims})
        self.assertEqual(result['application_status'], 'real_world_pilot')
        self.assertEqual(result['review_status'], 'pending')

    def test_missing_evidence_is_not_a_proposal_or_theoretical_study(self):
        result = analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': []})
        self.assertEqual(result['application_status'], 'insufficient_evidence')
        self.assertEqual(result['execution_start'], '')

    def test_conflicting_stages_and_incomplete_ocr_remain_unresolved(self):
        claims = [claim('application_stage', 'proposal_only'), claim('application_stage', 'development_documented')]
        self.assertEqual(analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': claims})['application_status'], 'conflicting_evidence')
        report = analyze_document(document(needs_ocr=True), 'hdl:1', 'test', lambda p: {'claims': [claims[1]]})
        self.assertEqual(report['application_status'], 'insufficient_evidence')
        self.assertEqual(report['analysis_status'], 'needs_ocr')

    def test_every_page_is_sent_and_long_pages_are_not_truncated(self):
        doc = {'pages': [{'page': 1, 'text': 'a' * 25001}, {'page': 2, 'text': 'z' * 300}]}
        chunks = list(page_chunks(doc))
        self.assertEqual(sum(len(p['text']) for chunk in chunks for p in chunk), 25301)
        self.assertEqual(chunks[-1][-1]['page'], 2)

    def test_date_requires_explicit_support_and_order(self):
        claims = [claim('execution_start', '2023'), claim('execution_end', '2024')]
        result = analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': claims})
        self.assertEqual(result['execution_start'], '2023')
        with self.assertRaises(ValueError):
            validate_claims({'claims': [claim('execution_start', '2025')]}, document()['pages'])
        with self.assertRaises(ValueError):
            analyze_document(document(), 'hdl:1', 'test', lambda p: {'claims': [claim('execution_start', '2024'), claim('execution_end', '2023')]})
        dated = document('La ejecucion en el centro de salud comenzo el 2023-05-08.')
        dated_claim = claim('execution_start', '2023-05-08', dated['pages'][0]['text'])
        self.assertEqual(validate_claims({'claims': [dated_claim]}, dated['pages'])[0]['label'], '2023-05-08')

    def test_download_blocks_unknown_hosts_and_redirects_to_local_network(self):
        with self.assertRaises(ValueError):
            download_public_file('http://repositorio.upt.edu.pe/file.pdf')
        with self.assertRaises(ValueError):
            download_public_file('https://127.0.0.1/file.pdf')
        response = Mock(status_code=302, headers={'Location': 'https://127.0.0.1/private'})
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        with patch('thesis_document.RepositoryClient') as client, self.assertRaises(ValueError):
            get = client.return_value.get
            get.return_value = response
            download_public_file('https://repositorio.upt.edu.pe/file.pdf')
        self.assertEqual(get.call_count, 1)

    def test_pdf_parser_marks_scanned_document_and_rejects_html(self):
        import io
        from pypdf import PdfWriter
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)
        buffer = io.BytesIO()
        writer.write(buffer)
        self.assertTrue(extract_pdf(buffer.getvalue())['needs_ocr'])
        with self.assertRaises(ValueError):
            extract_pdf(b'<html>Access denied</html>')

    def test_ollama_adapter_uses_schema_and_no_external_service(self):
        response = Mock()
        response.json.return_value = {'message': {'content': json.dumps(dict.fromkeys(LABELS))}}
        with patch('thesis_analysis.requests.post', return_value=response) as post:
            self.assertEqual(ollama_claims(document()['pages'], 'qwen3:1.7b'), {'claims': []})
        self.assertEqual(post.call_args.args[0], 'http://127.0.0.1:11434/api/chat')
        self.assertIn('format', post.call_args.kwargs['json'])
        self.assertFalse(post.call_args.kwargs['json']['think'])
        date_options = post.call_args.kwargs['json']['format']['properties']['execution_start']['anyOf'][1]['properties']['label']['enum']
        self.assertEqual(date_options, ['2023', '2024'])

    def test_execution_without_explicit_dates_is_null_in_the_model_schema(self):
        response = Mock()
        response.json.return_value = {'message': {'content': json.dumps(dict.fromkeys(LABELS))}}
        with patch('thesis_analysis.requests.post', return_value=response) as post:
            ollama_claims(document('Se construyo un sistema para registrar las atenciones del centro.')['pages'], 'local-test')
        self.assertEqual(post.call_args.kwargs['json']['format']['properties']['execution_start'], {'type': 'null'})

    def test_retry_corrects_invalid_model_quote_without_accepting_it(self):
        invalid = {'claims': [claim('purpose', 'applied', 'This quotation was not in the document at all.')]}
        valid = {'claims': [claim('purpose', 'applied')]}
        with patch('thesis_analysis.ollama_claims', side_effect=[invalid, valid]) as model:
            result = analyze_document(document(), 'hdl:1', 'local-test')
        self.assertEqual(len(result['claims']), 1)
        self.assertIn('not present', model.call_args.args[2])

    def test_model_references_recover_original_quotes_instead_of_generating_them(self):
        response = Mock()
        response.json.return_value = {'message': {'content': json.dumps(dict.fromkeys(LABELS) | {
            'purpose': {'label': 'applied', 'source_id': 'p1_1', 'section': 'results'}})}}
        with patch('thesis_analysis.requests.post', return_value=response):
            result = ollama_claims(document()['pages'], 'test')
        self.assertEqual(result['claims'][0]['quote'], TEXT)
        self.assertEqual(result['claims'][0]['page'], 1)
        self.assertEqual(validate_claims(result, document()['pages']), result['claims'])
        response.json.return_value = {'message': {'content': json.dumps(dict.fromkeys(LABELS) | {
            'purpose': {'label': 'applied', 'source_id': 'invented', 'section': 'results'}})}}
        with patch('thesis_analysis.requests.post', return_value=response), self.assertRaisesRegex(ValueError, 'unknown source'):
            ollama_claims(document()['pages'], 'test')

    def test_export_preserves_legacy_label_and_adds_unanalyzed_features(self):
        row = record()
        with tempfile.TemporaryDirectory() as directory:
            publish_research_model(build_research_model([row]), directory, raw=[row])
            with (Path(directory) / 'research_features.csv').open(encoding='utf8') as stream:
                feature = next(csv.DictReader(stream))
            self.assertEqual(feature['application_status'], 'not_analyzed')
            self.assertEqual(feature['publication_year'], '2025')
            with (Path(directory) / 'investigaciones_tacna.csv').open(encoding='utf8') as stream:
                self.assertEqual(next(csv.DictReader(stream))['nivel_madurez'], 'En Produccion')

    def test_refresh_keeps_sourced_academic_metadata_and_prefers_new_explicit_fields(self):
        row=record()
        enriched={**row,'academic_source':'https://repositorio.upt.edu.pe/handle/20.500.12969/1?show=full',
                  'academic_metadata':{'thesis.degree.discipline':['Ingeniería de Sistemas'],
                                       'thesis.degree.level':['Pregrado'],
                                       'thesis.degree.grantor':['Facultad de Ingeniería']}}
        with tempfile.TemporaryDirectory() as directory:
            publish_research_model(build_research_model([enriched]),directory,raw=[enriched])
            publish_research_model(build_research_model([row]),directory,raw=[row])
            def read():
                with (Path(directory)/'research_features.csv').open(encoding='utf-8',newline='') as stream:
                    return next(csv.DictReader(stream))
            cached=read()
            self.assertEqual(cached['faculty'],'Facultad de Ingeniería')
            self.assertEqual(cached['academic_source'],enriched['academic_source'])
            self.assertEqual(cached['academic_status'],'cached_metadata')
            fresh={**enriched,'academic_metadata':{'thesis.degree.discipline':['Administración'], 'thesis.degree.level':['Doctorado']}}
            publish_research_model(build_research_model([fresh]),directory,raw=[fresh])
            self.assertEqual(read()['program'],'Administración')
            self.assertEqual(read()['faculty'],'')

    def test_saved_analysis_is_revalidated_before_join_and_tampering_fails(self):
        doc = document()
        report = analyze_document(doc, 'hdl:1', 'test', lambda p: {'claims': []})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'test.pages.json').write_text(json.dumps(doc), encoding='utf8')
            path = root / 'test.analysis.json'
            path.write_text(json.dumps(report), encoding='utf8')
            self.assertEqual(load_analyses(root)['hdl:1']['application_status'], 'insufficient_evidence')
            report['application_status'] = 'operational_use_documented'
            path.write_text(json.dumps(report), encoding='utf8')
            with self.assertRaises(ValueError):
                load_analyses(root)

    def test_analysis_join_and_evidence_export_keep_auditable_pending_state(self):
        row = record()
        model = build_research_model([row])
        identifier = model['registros'][0]['registro_id']
        claims = [claim('purpose', 'applied'), claim('approach', 'quantitative'),
                  claim('execution_start', '2023'), claim('execution_end', '2024'),
                  claim('topic', 'engineering_and_technology')]
        report = analyze_document(document(), identifier, 'test', lambda p: {'claims': claims})
        with tempfile.TemporaryDirectory() as directory:
            publish_research_model(model, directory, raw=[row], analyses={identifier: report})
            with (Path(directory) / 'research_features.csv').open(encoding='utf8') as stream:
                feature = next(csv.DictReader(stream))
            self.assertEqual(feature['purpose'], 'applied')
            self.assertEqual(feature['execution_start_year'], '2023')
            self.assertEqual(feature['review_status'], 'pending')
            with (Path(directory) / 'research_evidence.csv').open(encoding='utf8') as stream:
                evidence = list(csv.DictReader(stream))
            self.assertEqual(len(evidence), 5)
            self.assertEqual(evidence[0]['quote'], TEXT)
            self.assertEqual(evidence[0]['page'], '1')

    def test_real_pdf_text_retains_physical_page_numbers(self):
        import io
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject
        writer = PdfWriter()
        page = writer.add_blank_page(width=600, height=800)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'), NameObject('/BaseFont'): NameObject('/Helvetica')})
        page[NameObject('/Resources')] = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        stream = DecodedStreamObject()
        stream.set_data(('BT /F1 12 Tf 30 700 Td (' + TEXT + ') Tj ET').encode('ascii'))
        page[NameObject('/Contents')] = stream
        buffer = io.BytesIO()
        writer.write(buffer)
        result = extract_pdf(buffer.getvalue())
        self.assertEqual(result['pages'][0]['page'], 1)
        self.assertIn('60 atenciones', result['pages'][0]['text'])
        self.assertFalse(result['needs_ocr'])


if __name__ == '__main__':
    unittest.main()
