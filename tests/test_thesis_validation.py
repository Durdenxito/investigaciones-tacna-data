import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from application_assessment import audit_delivery, verify_end_use, validate_assessment, validate_delivery, EVIDENCE_ROLES
from thesis_evaluation import metrics
from quality_gate import build_gate, require_gate
from thesis_sections import annotate_sections
from thesis_analysis import evidence_passages
from thesis_catalog import acquire, record_key
from thesis_retrieval import embed


def decision(stage='observational_study', setting='none', executed=False):
    return {'stage': stage, 'setting': setting, 'target_matches_primary': True,
            'intervention_executed': executed, 'routine_use_documented': False,
            'evidence': {key: ('m' if key == 'method' else 'r' if key in ('execution', 'context', 'outcome') else None) for key in EVIDENCE_ROLES}}


SOURCES = {'m': {'page': 1, 'section': 'methodology', 'text': 'Se aplico el programa a veinte participantes de la organizacion.'},
           'r': {'page': 2, 'section': 'results', 'text': 'Se registraron los resultados posteriores a las sesiones del programa.'}}


class ThesisValidationTest(unittest.TestCase):
    def test_positive_audit_requires_end_use_countercheck(self):
        raw = {'assessment': 'It physically works.', 'delivery': 'real_world',
               'execution': 's1', 'context': 's1', 'outcome': 's2', 'limitation': None}
        response = Mock()
        response.json.return_value = {'message': {'content': json.dumps(raw)}, 'done_reason': 'stop'}
        pages = list(SOURCES.values())
        reviewed = {'application_status': 'no_real_application_documented', 'decision': {'delivery': 'laboratory_or_simulation'}}
        with patch('application_assessment.requests.post', return_value=response), \
             patch('application_assessment.verify_end_use', return_value=reviewed) as verify:
            result = audit_delivery(pages, 'A laboratory trainer')
        verify.assert_called_once()
        self.assertEqual(result['application_status'], 'no_real_application_documented')
        self.assertEqual(result['initial_audit']['application_status'], 'real_application_documented')

    def test_countercheck_cannot_invent_an_evidence_reference(self):
        raw = {'explanation': 'A delivered program.', 'verdict': 'end_use_documented',
               'execution': 'invented', 'context': 'm', 'outcome': 'r', 'limitation': None}
        response = Mock()
        response.json.return_value = {'message': {'content': json.dumps(raw)}, 'done_reason': 'stop'}
        with patch('application_assessment.requests.post', return_value=response), self.assertRaisesRegex(ValueError, 'Unknown delivery'):
            verify_end_use(SOURCES, 'A program', 'local')

    def test_processing_preserves_insufficient_status_over_detail_candidate(self):
        from thesis_processing import process_document
        document = {'pages': [], 'sha256': 'pdf', 'page_count': 0, 'text_quality_version': 2}
        assessment = {'application_status': 'insufficient_evidence', 'stage_candidate': 'lab_or_simulation',
                      'claims': [], 'validation_reasons': []}
        with tempfile.TemporaryDirectory() as folder, patch('thesis_processing.acquire', return_value=document), \
             patch('thesis_processing.retrieve_evidence', return_value=([], {})), \
             patch('thesis_processing.audit_delivery', return_value=assessment):
            result = process_document('test', 'Title', store=folder, signature='validated')
        self.assertEqual(result['application_status'], 'insufficient_evidence')

    def test_delivery_requires_distinct_own_study_evidence(self):
        value = {'assessment': 'Actual program delivery with outcomes.', 'delivery': 'real_world',
                 'execution': 'm', 'context': 'm', 'outcome': 'r', 'limitation': None}
        self.assertEqual(validate_delivery(value, SOURCES)['application_status'], 'real_application_documented')
        value['outcome'] = 'm'
        self.assertEqual(validate_delivery(value, SOURCES)['application_status'], 'insufficient_evidence')
        value['outcome'] = 'r'
        background = copy.deepcopy(SOURCES)
        background['r']['section'] = 'background'
        self.assertEqual(validate_delivery(value, background)['application_status'], 'insufficient_evidence')

    def test_missing_lab_evidence_cannot_be_published_as_a_negative(self):
        value = {'assessment': 'No supporting passage.', 'delivery': 'laboratory_or_simulation',
                 'execution': None, 'context': None, 'outcome': None, 'limitation': None}
        result = validate_delivery(value, SOURCES)
        self.assertEqual(result['application_status'], 'insufficient_evidence')
        self.assertEqual(result['stage_candidate'], 'insufficient_evidence')
        value['execution'] = 'invented'
        with self.assertRaisesRegex(ValueError, 'Unknown delivery'):
            validate_delivery(value, SOURCES)

    def test_numbered_chapter_prefix_maps_actual_methodology(self):
        document = {'pages': [{'page': 1, 'text': '3. CAPITULO III: MARCO METODOLOGICO\nEste es el metodo real.'}]}
        self.assertEqual(annotate_sections(document)[0]['section'], 'methodology')
        document['pages'][0]['text'] = 'IL MATERIALES Y METODOS\nMetodo del estudio.'
        self.assertEqual(annotate_sections(document)[0]['section'], 'methodology')

    def test_observation_of_real_people_does_not_become_an_intervention(self):
        value = decision(setting='real_world', executed=False)
        self.assertEqual(validate_assessment(value, SOURCES)['application_status'], 'observational_study')

    def test_retrospective_design_does_not_cancel_documented_delivery(self):
        value = decision(setting='real_world', executed=True)
        result = validate_assessment(value, SOURCES)
        self.assertEqual(result['application_status'], 'real_application_documented')
        self.assertTrue(result['stage_reconciled_from_execution_facts'])

    def test_laboratory_test_is_not_operational_deployment(self):
        value = decision('development_documented', 'laboratory', True)
        self.assertEqual(validate_assessment(value, SOURCES)['application_status'], 'lab_or_simulation')

    def test_contradictory_proposal_is_not_automatically_promoted(self):
        value = decision('proposal_only', 'real_world', True)
        self.assertEqual(validate_assessment(value, SOURCES)['application_status'], 'insufficient_evidence')

    def test_operation_without_continuity_is_only_broad_application(self):
        value = decision('operational_use_documented', 'real_world', True)
        self.assertEqual(validate_assessment(value, SOURCES)['application_status'], 'real_application_documented')

    def test_background_sources_cannot_confirm_application(self):
        sources = copy.deepcopy(SOURCES)
        sources['r']['section'] = 'background'
        result = validate_assessment(decision('real_world_pilot', 'real_world', True), sources)
        self.assertEqual(result['application_status'], 'insufficient_evidence')
        self.assertIn('missing_body_outcome', result['validation_reasons'])

    def test_fabricated_evidence_is_rejected(self):
        value = decision('real_world_pilot', 'real_world', True)
        value['evidence']['execution'] = 'invented'
        with self.assertRaisesRegex(ValueError, 'Unknown evidence'):
            validate_assessment(value, SOURCES)

    def test_abstention_does_not_inflate_true_negatives_or_recall(self):
        refs = [{'record_id': 'yes', 'expected_real_context': True, 'acceptable_stages': ['real_world_pilot']},
                {'record_id': 'no', 'expected_real_context': False, 'acceptable_stages': ['observational_study']}]
        predictions = {r['record_id']: {'application_status': 'insufficient_evidence'} for r in refs}
        result = metrics(refs, predictions)
        self.assertEqual(result['tn'], 0)
        self.assertEqual(result['recall_real'], 0)
        self.assertEqual(result['coverage'], 0)
        self.assertIsNone(result['precision_real'])

    def test_gate_requires_full_finished_holdout_and_both_classes(self):
        refs = [{'expected_real_context': i < 5, 'university': 'UPT' if i % 2 else 'UNJBG'} for i in range(10)]
        report = {'scope': 'full_document_pipeline', 'completed_cases': 10,
                  'precision_real': 1, 'recall_real': 1, 'coverage': .9, 'binary_accuracy': .9,
                  'citation_validation_rate': 1.0, 'published_labels_are_coarse': True}
        self.assertTrue(build_gate(report, refs, 'local', 'sig')['passed'])
        for update in [{'scope': 'packet'}, {'completed_cases': 8}, {'precision_real': .8},
                       {'recall_real': .2}, {'citation_validation_rate': .9}, {'published_labels_are_coarse': False}]:
            with self.subTest(update=update):
                self.assertFalse(build_gate(report | update, refs, 'local', 'sig')['passed'])
        one_repository = [r | {'university': 'UPT'} for r in refs]
        self.assertFalse(build_gate(report, one_repository, 'local', 'sig')['passed'])

    def test_changed_code_or_model_invalidates_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'gate.json'
            path.write_text(json.dumps({'passed': True, 'model': 'model', 'processing_signature': 'old'}))
            with patch('quality_gate.processing_signature', return_value='new'), self.assertRaisesRegex(ValueError, 'changed'):
                require_gate(path)

    def test_contents_and_annexes_do_not_become_study_results(self):
        doc = {'pages': [{'page': 1, 'text': '3.1. Tipo de investigacion          40\n3.2. Poblacion       42\n3.3. Resultados       44\nCONCLUSIONES\n'},
                         {'page': 2, 'text': 'INTRODUCCION\nPresentacion del estudio.\n'},
                         {'page': 3, 'text': 'MATERIAL Y METODO\nProcedimiento propio.\n'},
                         {'page': 4, 'text': 'ANEXOS\nMETODOLOGIA\nFormulario de ejemplo.\nCONCLUSIONES\nEjemplo ajeno.\n'}]}
        parts = annotate_sections(doc)
        self.assertEqual([p['section'] for p in parts if p['page'] == 1], ['contents'])
        self.assertIn('introduction', [p['section'] for p in parts if p['page'] == 2])
        self.assertIn('methodology', [p['section'] for p in parts if p['page'] == 3])
        self.assertEqual({p['section'] for p in parts if p['page'] == 4}, {'annexes'})

    def test_same_pdf_page_can_have_multiple_unique_evidence_fragments(self):
        sources = evidence_passages([{'page': 1, 'section': 'methodology', 'text': 'Texto de metodologia suficientemente largo para ser citado.'},
                                     {'page': 1, 'section': 'results', 'text': 'Texto de resultados suficientemente largo para ser citado.'}])
        self.assertEqual(len(sources), 2)
        self.assertEqual({r['section'] for r in sources.values()}, {'methodology', 'results'})

    def test_partial_download_is_not_reused_as_valid_pdf(self):
        with tempfile.TemporaryDirectory() as folder:
            rid = 'hdl:20.500.12969/1'
            cache = Path(folder) / record_key(rid)
            cache.mkdir()
            (cache / 'document.pdf').write_bytes(b'%PDF-incomplete')
            (cache / 'source.json').write_text('{"url":"https://repositorio.upt.edu.pe/old.pdf"}')
            parsed = {'pages': [], 'sha256': 'new', 'page_count': 0, 'needs_ocr': False}
            with patch('thesis_catalog.extract_pdf', side_effect=[ValueError('partial'), parsed]), \
                 patch('thesis_catalog.resolve_thesis_pdf', return_value='https://repositorio.upt.edu.pe/new.pdf') as resolve, \
                 patch('thesis_catalog.download_public_file', return_value=(b'%PDF-new', 'https://repositorio.upt.edu.pe/new.pdf')):
                result = acquire(rid, folder, Mock())
            self.assertEqual(result['sha256'], 'new')
            self.assertEqual((cache / 'document.pdf').read_bytes(), b'%PDF-new')
            resolve.assert_called_once()

    def test_embedding_truncation_is_disabled_and_bad_vectors_rejected(self):
        response = Mock()
        response.json.return_value = {'embeddings': [[0, 0]]}
        with patch('thesis_retrieval.requests.post', return_value=response) as post, self.assertRaisesRegex(ValueError, 'Zero-length'):
            embed(['El estudio no implemento la propuesta.'])
        self.assertFalse(post.call_args.kwargs['json']['truncate'])

    @unittest.skipUnless(importlib.util.find_spec('fitz'), 'Optional local OCR rendering dependency')
    def test_blank_pdf_page_does_not_require_ocr(self):
        from pypdf import PdfWriter
        from thesis_document import extract_pdf
        from thesis_ocr import recover_document_text
        writer = PdfWriter()
        writer.add_blank_page(width=300, height=300)
        stream = io.BytesIO(); writer.write(stream)
        doc = extract_pdf(stream.getvalue())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'blank.pdf';path.write_bytes(stream.getvalue())
            recovered = recover_document_text(doc, path, enable_ocr=False)
        self.assertFalse(recovered['needs_ocr'])
        self.assertEqual(recovered['blank_or_nontext_pages'], [1])

    @unittest.skipUnless(importlib.util.find_spec('fitz'), 'Optional local OCR rendering dependency')
    def test_ocr_timeout_is_preserved_as_unreadable_evidence(self):
        import fitz
        from PIL import Image
        from thesis_document import extract_pdf
        from thesis_ocr import recover_document_text
        picture = io.BytesIO()
        Image.new('RGB', (100, 100), 'white').save(picture, format='PNG')
        pdf = fitz.open()
        page = pdf.new_page(width=100, height=100)
        page.insert_image(page.rect, stream=picture.getvalue())
        content = pdf.tobytes(); pdf.close()
        api = Mock()
        api.Recognize.return_value = False
        tesserocr = Mock()
        tesserocr.PyTessBaseAPI.return_value = api
        with tempfile.TemporaryDirectory() as folder, patch.dict(sys.modules, {'tesserocr': tesserocr}):
            path = Path(folder) / 'scanned.pdf'; path.write_bytes(content)
            result = recover_document_text(extract_pdf(content), path)
        self.assertTrue(result['needs_ocr'])
        self.assertEqual(result['pages'][0]['text_status'], 'ocr_timeout')
        api.Recognize.assert_called_once_with(timeout=15000)
        api.GetUTF8Text.assert_not_called()
        api.End.assert_called_once()


if __name__ == '__main__':
    unittest.main()
