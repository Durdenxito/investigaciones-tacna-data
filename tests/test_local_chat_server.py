"""HTTP integration tests with a fake chat; Ollama inference is never called."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from research_chat_server import ChatHandler, ChatRuntime, ResearchChatServer
from research_chat_service import ResearchChatService


class FakeStore:
    def __init__(self, project):
        self.owner = threading.get_ident()
        self.rows = {'one': {'processing_status': 'completed'}}
        self.updated_at = '2026-12-15T00:00:00+00:00'
        self.data_directory = project / 'data'
        self.proof_loader = lambda key: {'key': key}

    def close(self):
        assert threading.get_ident() == self.owner


class FakeChat:
    def __init__(self, store):
        self.store = store
        self.questions = []

    def ask(self, question):
        assert threading.get_ident() == self.store.owner
        self.questions.append(question)
        if question == 'offline':
            raise RuntimeError('Ollama no está disponible.')
        return {'statements': [{'text': question, 'source_ids': ['S0']}],
                'sources': {'S0': {'kind': 'statistics', 'total_catalog': 1}},
                'report': {'statistics': {'analyzed': 1, 'real_application': 0}, 'warnings': []},
                'history_length': len(self.questions)}


class LocalChatServerTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / 'web').mkdir(); (self.root / 'data').mkdir()
        (self.root / 'web/index.html').write_text('<html lang="es"><body>Dashboard</body></html>', encoding='utf-8')
        (self.root / 'web/chat.js').write_text('// chat', encoding='utf-8')
        for name in ('modelo_web.json', 'academic_dimensions.json', 'analysis_manifest.json', 'analysis_snapshot.json'):
            (self.root / 'data' / name).write_text('{"saved":true}', encoding='utf-8')
        self.log = patch.object(ChatHandler, 'log_message'); self.log.start()
        self.runtime = ChatRuntime(self.root, store_factory=FakeStore, chat_factory=FakeChat)
        self.server = ResearchChatServer(self.root, self.runtime, port=0)
        self.thread = threading.Thread(target=lambda: self.server.serve_forever(poll_interval=.01), daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join()
        self.runtime.close(); self.log.stop(); self.temporary.cleanup()

    def test_dashboard_is_locally_enabled_without_starting_a_model(self):
        with patch('requests.sessions.Session.post') as inference:
            response = requests.get(self.base, timeout=5)
            self.assertEqual(response.status_code, 200)
            self.assertIn('data-local-chat="true"', response.text)
            self.assertEqual(response.headers['Cache-Control'], 'no-store')
            inference.assert_not_called()

    def test_status_exposes_saved_counts_without_creating_a_conversation(self):
        response = requests.get(self.base + '/api/chat/status', timeout=5)
        self.assertEqual(response.json()['analyzed'], 1)
        self.assertEqual(self.runtime.sessions, {})

    def test_security_headers_prevent_embedding_and_external_script_connections(self):
        response = requests.get(self.base, timeout=5)
        self.assertEqual(response.headers['X-Frame-Options'], 'DENY')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
        self.assertIn("script-src 'self'", response.headers['Content-Security-Policy'])
        self.assertIn("connect-src 'self'", response.headers['Content-Security-Policy'])
        self.assertEqual(response.headers['Referrer-Policy'], 'no-referrer')

    def test_rate_limit_includes_fast_answers_and_returns_retry_after(self):
        self.server.requests_per_minute = 2
        for _ in range(2):
            self.assertEqual(requests.post(self.base + '/api/chat', json={'question': 'hola'}, timeout=5).status_code, 200)
        response = requests.post(self.base + '/api/chat', json={'question': 'hola'}, timeout=5)
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers['Retry-After'], '60')

    def test_control_characters_and_oversized_bodies_are_rejected(self):
        self.assertEqual(requests.post(self.base + '/api/chat', json={'question': 'hola\x00'}, timeout=5).status_code, 400)
        self.assertEqual(requests.post(self.base + '/api/chat', json={'question': 'a' * 17000}, timeout=5).status_code, 400)

    def test_real_greeting_route_returns_without_model_inference_or_database_query(self):
        self.runtime.chat_factory = ResearchChatService
        with patch.object(ResearchChatService, '_generate') as inference:
            response = requests.post(self.base + '/api/chat', json={'question': 'hola'}, timeout=5)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['kind'], 'conversation')
            self.assertIn('Hola', response.json()['statements'][0]['text'])
            inference.assert_not_called()

    def test_model_history_is_isolated_per_session_and_uses_the_sqlite_owner_thread(self):
        first = requests.post(self.base + '/api/chat', json={'question': 'Compara'}, timeout=5).json()
        second = requests.post(self.base + '/api/chat', json={'question': 'Solo UPT', 'session_id': first['session_id']}, timeout=5).json()
        other = requests.post(self.base + '/api/chat', json={'question': 'Otra conversación'}, timeout=5).json()
        self.assertEqual(first['history_length'], 1)
        self.assertEqual(second['history_length'], 2)
        self.assertEqual(other['history_length'], 1)
        self.assertNotEqual(first['session_id'], other['session_id'])

    def test_invalid_question_and_unknown_request_fields_never_reach_the_model(self):
        for body in ({'question': ''}, {'question': 'x' * 2001}, {'question': 'Hola', 'sql': 'DELETE'},
                     {'question': 'Hola', 'session_id': 'invalid'}):
            with self.subTest(body=str(body)[:70]):
                self.assertEqual(requests.post(self.base + '/api/chat', json=body, timeout=5).status_code, 400)
        self.assertEqual(self.runtime.sessions, {})

    def test_cross_origin_requests_and_foreign_host_headers_are_rejected(self):
        for headers in ({'Origin': 'https://attacker.example'}, {'Host': 'attacker.example'}):
            response = requests.post(self.base + '/api/chat', json={'question': 'Hola'}, headers=headers, timeout=5)
            self.assertEqual(response.status_code, 403)
        self.assertEqual(self.runtime.sessions, {})

    def test_busy_model_returns_429_instead_of_queuing_unbounded_requests(self):
        self.runtime.busy.acquire()
        try:
            response = requests.post(self.base + '/api/chat', json={'question': 'Compara universidades'}, timeout=5)
            self.assertEqual(response.status_code, 429)
        finally:
            self.runtime.busy.release()
        self.assertEqual(self.runtime.sessions, {})

    def test_greeting_is_immediate_even_when_a_research_query_is_running(self):
        self.runtime.busy.acquire()
        try:
            response = requests.post(self.base + '/api/chat', json={'question': 'hola'}, timeout=2)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()['kind'], 'conversation')
        finally:
            self.runtime.busy.release()

    def test_offline_model_returns_an_actionable_error_and_releases_the_lock(self):
        response = requests.post(self.base + '/api/chat', json={'question': 'offline'}, timeout=5)
        self.assertEqual(response.status_code, 503)
        self.assertIn('Ollama', response.json()['error'])
        self.assertTrue(self.runtime.busy.acquire(blocking=False))
        self.runtime.busy.release()

    def test_dashboard_uses_the_same_saved_capture_as_the_chat(self):
        response = requests.get(self.base + '/data/modelo_web.json.gz', timeout=5)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(gzip.decompress(response.content)), {'saved': True})
        self.assertEqual(requests.get(self.base + '/data/analysis/records/aa.json', timeout=5).json(), {'key': 'aa'})

    def test_private_documents_credentials_and_arbitrary_paths_are_not_served(self):
        (self.root / '.env').write_text('private', encoding='utf-8')
        for path in ('/.env', '/ProyectitoIN.pbix', '/data/origen.json', '/etl/local_model.json', '/data/analysis/records/../../.env'):
            with self.subTest(path=path):
                self.assertEqual(requests.get(self.base + path, timeout=5).status_code, 404)


if __name__ == '__main__':
    unittest.main()
