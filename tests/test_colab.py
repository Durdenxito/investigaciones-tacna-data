import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import types
import runpy
import zipfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'etl'))
sys.path.insert(0, str(ROOT / 'colab'))
from session_runner import save_checkpoint, restore_checkpoints
from thesis_catalog import record_key
from thesis_processing import processing_signature
from application_assessment import audit_delivery
from model_verification import verify_model_files


class ColabTest(unittest.TestCase):
    def test_live_pdf_fix_preserves_bundle_contents_and_checkpoints(self):
        source = b'# Corrected PDF reader\n'
        google = types.ModuleType('google'); colab = types.ModuleType('google.colab')
        colab.files = Mock(); colab.files.upload.return_value = {'thesis_document.py': source}
        catalog, document = Mock(), Mock()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); project = root / 'project'; persistent = root / 'drive'
            (project / 'etl').mkdir(parents=True); persistent.mkdir()
            checkpoint = persistent / 'checkpoint.json'; checkpoint.write_text('saved result')
            bundle = persistent / 'tacna_colab_bundle.zip'
            with zipfile.ZipFile(bundle, 'w') as archive:
                archive.writestr('etl/thesis_document.py', 'old reader')
                archive.writestr('colab/expected_models.json', 'preserve model pins')
            modules = {'google': google, 'google.colab': colab,
                       'thesis_document': document, 'thesis_catalog': catalog}
            with patch.dict(sys.modules, modules), patch('importlib.reload', return_value=document):
                runpy.run_path(str(ROOT / 'colab/apply_pdf_fix.py'), init_globals={'PROJECT': project, 'PERSISTENT': persistent})
            with zipfile.ZipFile(bundle) as archive:
                self.assertEqual(archive.read('etl/thesis_document.py'), source)
                self.assertEqual(archive.read('colab/expected_models.json'), b'preserve model pins')
                self.assertEqual(archive.namelist().count('etl/thesis_document.py'), 1)
            self.assertEqual(checkpoint.read_text(), 'saved result')
            self.assertEqual((project / 'etl/thesis_document.py').read_bytes(), source)
            self.assertIs(catalog.extract_pdf, document.extract_pdf)

    def test_model_verification_uses_actual_weights_not_manifest_digest(self):
        content = b'GGUF-test-weights'
        digest = 'sha256:' + hashlib.sha256(content).hexdigest()
        template = 'Original template'
        expected = {'weights': [{'digest': digest, 'size': len(content)}],
                    'template_sha256': 'sha256:' + hashlib.sha256(template.encode()).hexdigest(),
                    'manifest_sha256': 'different-metadata-is-allowed'}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / 'blobs').mkdir()
            blob = root / 'blobs' / digest.replace(':', '-')
            blob.write_bytes(content)
            shown = {'modelfile': 'FROM "' + blob.as_posix() + '"', 'template': template}
            self.assertTrue(verify_model_files('test', expected, shown, root)['weights_verified'])
            with self.assertRaisesRegex(ValueError, 'plantilla'):
                verify_model_files('test', expected, shown | {'template': 'changed'}, root)
            blob.write_bytes(b'X' * len(content))
            with self.assertRaisesRegex(ValueError, 'contenido'):
                verify_model_files('test', expected, shown, root)

    def test_cached_original_weights_do_not_mask_a_different_active_model(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / 'blobs').mkdir()
            old = root / 'blobs' / 'sha256-original'; old.write_bytes(b'old')
            new = root / 'blobs' / 'sha256-new'; new.write_bytes(b'new')
            specification = {'weights': [{'digest': 'sha256:original', 'size': 3}]}
            shown = {'modelfile': 'FROM "' + new.as_posix() + '"'}
            with self.assertRaisesRegex(ValueError, 'GGUF utilizado es distinto'):
                verify_model_files('test', specification, shown, root)

    def test_old_bundle_metadata_has_clear_update_instruction(self):
        with self.assertRaisesRegex(ValueError, 'UPDATE_BUNDLE=True'):
            verify_model_files('test', 'old-manifest-hash', {}, '.')

    def test_gpu_options_are_sent_without_starting_a_real_model(self):
        response = Mock()
        response.json.return_value = {'done_reason': 'stop', 'message': {'content': json.dumps({
            'assessment': 'Survey only.', 'delivery': 'not_documented', 'execution': 's1',
            'context': None, 'outcome': None, 'limitation': None})}}
        with patch.dict(os.environ, {'THESIS_NUM_GPU': '999', 'THESIS_NUM_THREADS': '2'}), \
             patch('application_assessment.requests.post', return_value=response) as post:
            audit_delivery([{'page': 1, 'section': 'methodology', 'text': 'Survey data only.'}], 'Study', 'qwen2.5:7b-instruct')
        self.assertEqual(post.call_args.kwargs['json']['options']['num_gpu'], 999)
        self.assertEqual(post.call_args.kwargs['json']['options']['num_thread'], 2)

    def test_cpu_gate_cannot_be_reused_for_gpu(self):
        response = Mock()
        response.json.return_value = {'models': [{'name': 'qwen2.5:7b-instruct', 'digest': 'q'},
                                                {'name': 'embeddinggemma:latest', 'digest': 'e'}]}
        with patch('thesis_processing.requests.get', return_value=response):
            with patch.dict(os.environ, {'THESIS_NUM_GPU': '0'}):
                cpu = processing_signature()
            with patch.dict(os.environ, {'THESIS_NUM_GPU': '999'}):
                gpu = processing_signature()
        self.assertNotEqual(cpu, gpu)

    def test_drive_resume_rejects_foreign_signatures_and_misnamed_records(self):
        rid = 'hdl:test/1'; key = record_key(rid)
        result = {'record_id': rid, 'processing_signature': 'gpu', 'analysis_status': 'completed'}
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder); checkpoint = base / 'drive' / key[:2] / (key + '.json')
            save_checkpoint(checkpoint, result)
            self.assertEqual(restore_checkpoints(base / 'drive', base / 'cache', 'cpu'), 0)
            self.assertEqual(restore_checkpoints(base / 'drive', base / 'cache', 'gpu'), 1)
            self.assertEqual(json.loads((base / 'cache' / key / 'assessment.json').read_text())['record_id'], rid)
            save_checkpoint(checkpoint, result | {'record_id': 'wrong'})
            with self.assertRaisesRegex(ValueError, 'identifier'):
                restore_checkpoints(base / 'drive', base / 'cache', 'gpu')

    def test_notebook_cells_compile_without_running_colab_or_models(self):
        book = json.loads((ROOT / 'colab/Investigaciones_Tacna_GPU.ipynb').read_text(encoding='utf-8'))
        for number, cell in enumerate(book['cells']):
            if cell['cell_type'] == 'code':
                ast.parse(''.join(cell['source']), filename=f'cell_{number}')

    def test_ollama_server_is_detached_from_interrupting_the_processing_cell(self):
        book = json.loads((ROOT / 'colab/Investigaciones_Tacna_GPU.ipynb').read_text(encoding='utf-8'))
        starts = []
        for cell in book['cells']:
            if cell['cell_type'] != 'code':
                continue
            for node in ast.walk(ast.parse(''.join(cell['source']))):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'Popen':
                    starts.append(node)
        self.assertEqual(len(starts), 1)
        options = {keyword.arg: keyword.value for keyword in starts[0].keywords}
        self.assertTrue(ast.literal_eval(options['start_new_session']))


if __name__ == '__main__':
    unittest.main()
