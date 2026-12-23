"""Serve the dashboard and a local chat API. Loading the server never starts a model."""
import argparse
from collections import OrderedDict, deque
from concurrent.futures import ThreadPoolExecutor
import gzip
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
import threading
import time
from urllib.parse import urlsplit
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'etl'))
from research_chat_service import ResearchChatService
from research_data_store import ResearchDataStore

ASSETS = {'index.html', 'styles.css', 'core.js', 'analysis.js', 'categories.js', 'charts.js', 'app.js', 'chat.js'}
DATA_FILES = {'modelo_web.json', 'academic_dimensions.json', 'analysis_manifest.json', 'analysis_snapshot.json'}


class ChatRuntime:
    def __init__(self, project, refresh=True, store_factory=None, chat_factory=ResearchChatService):
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix='research-chat')
        self.busy = threading.BoundedSemaphore(1)
        self.chat_factory = chat_factory
        self.sessions = OrderedDict()
        try:
            self.worker.submit(self._load, Path(project), refresh, store_factory).result()
        except Exception:
            self.worker.shutdown(wait=True)
            raise

    def _load(self, project, refresh, factory):
        # SQLite is created and queried on this same worker, even with concurrent HTTP requests.
        self.store = factory(project) if factory else ResearchDataStore.from_project(project, refresh_public=refresh)
        self.status = {'available': True, 'total': len(self.store.rows),
                       'analyzed': sum(row['processing_status'] == 'completed' for row in self.store.rows.values()),
                       'updated_at': self.store.updated_at, 'model': 'qwen2.5:7b-instruct', 'phase': 'idle'}
        self.status.update(configured_device='cpu_ram' if os.environ.get('THESIS_NUM_GPU', '0') == '0' else 'gpu',
                           context_size=int(os.environ.get('THESIS_CHAT_CONTEXT_SIZE', '8192')))

    def progress(self, phase):
        self.status['phase'] = phase

    def ask(self, question, session_id=None, direct_only=False):
        now = time.monotonic()
        for key in list(self.sessions):
            if now - self.sessions[key]['used'] > 1800:
                del self.sessions[key]
        session_id = session_id or str(uuid.uuid4())
        if session_id not in self.sessions:
            if len(self.sessions) >= 20:
                self.sessions.popitem(last=False)
            self.sessions[session_id] = {'chat': self.chat_factory(self.store), 'used': now}
        session = self.sessions[session_id]
        session['chat'].on_progress = self.progress
        session['used'] = now
        self.sessions.move_to_end(session_id)
        answer = session['chat'].try_direct(question) if direct_only else session['chat'].ask(question)
        if answer is None:
            # Preserve confirmed criteria when a model request returns to guided discovery.
            return None
        return {'session_id': session_id, **answer}

    def shard(self, key):
        return self.store.proof_loader(key)

    def close(self):
        self.worker.submit(self.store.close).result()
        self.worker.shutdown(wait=True)


class ResearchChatServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, project, runtime, port=8765):
        self.project = Path(project)
        self.runtime = runtime
        self.request_times = deque()
        self.rate_lock = threading.Lock()
        self.requests_per_minute = 30
        super().__init__(('127.0.0.1', port), ChatHandler)

    def allow_chat_request(self):
        now = time.monotonic()
        with self.rate_lock:
            while self.request_times and self.request_times[0] <= now - 60:
                self.request_times.popleft()
            if len(self.request_times) >= self.requests_per_minute:
                return False
            self.request_times.append(now)
            return True


class ChatHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def send_content(self, status, content, content_type):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(content)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if status == 429:
            self.send_header('Retry-After', '60')
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, status, payload):
        self.send_content(status, json.dumps(payload, ensure_ascii=False).encode('utf-8'), 'application/json; charset=utf-8')

    def local_request(self):
        hosts = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
        if self.headers.get('Host') not in hosts or self.headers.get('Origin') not in (
                None, *(f'http://{host}' for host in hosts)):
            self.send_json(403, {'error': 'Este servidor solo admite consultas desde el dashboard local.'})
            return False
        return True

    def do_GET(self):
        if not self.local_request():
            return
        path = urlsplit(self.path).path
        if path == '/api/chat/status':
            self.send_json(200, self.server.runtime.status)
            return
        asset = 'index.html' if path == '/' else path.removeprefix('/')
        if asset in ASSETS:
            file = self.server.project / 'web' / asset
            if not file.is_file():
                self.send_json(404, {'error': 'Recurso no disponible.'})
                return
            content = file.read_bytes()
            if asset == 'index.html':
                content = content.replace(b'<html lang="es">', b'<html lang="es" data-local-chat="true">', 1)
            self.send_content(200, content, 'text/javascript; charset=utf-8' if asset.endswith('.js')
                              else (mimetypes.guess_type(asset)[0] or 'application/octet-stream') + '; charset=utf-8')
            return
        name = path.removeprefix('/data/')
        compressed = name.endswith('.gz')
        plain = name.removesuffix('.gz') if compressed else name
        if path.startswith('/data/') and plain in DATA_FILES:
            file = self.server.runtime.store.data_directory / plain
            content = file.read_bytes()
            self.send_content(200, gzip.compress(content, compresslevel=3) if compressed else content,
                              'application/gzip' if compressed else 'application/json; charset=utf-8')
            return
        match = re.fullmatch(r'/data/analysis/records/([a-f0-9]{2})\.json', path)
        if match:
            if not self.server.runtime.busy.acquire(blocking=False):
                self.send_json(429, {'error': 'El asistente está respondiendo. Vuelve a abrir la evidencia al terminar.'})
                return
            try:
                self.send_json(200, self.server.runtime.worker.submit(self.server.runtime.shard, match[1]).result())
            except Exception:
                self.send_json(503, {'error': 'No se pudo recuperar la evidencia.'})
            finally:
                self.server.runtime.busy.release()
            return
        self.send_json(404, {'error': 'Ruta no disponible.'})

    def do_POST(self):
        if not self.local_request():
            return
        if urlsplit(self.path).path != '/api/chat':
            self.send_json(404, {'error': 'Ruta no disponible.'})
            return
        if not self.server.allow_chat_request():
            self.send_json(429, {'error': 'Se alcanzó el límite de consultas. Espera un minuto antes de continuar.'})
            return
        try:
            if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length', [])) != 1:
                raise ValueError('Formato de solicitud no permitido.')
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 16384 or self.headers.get_content_type() != 'application/json':
                raise ValueError('Envía una pregunta como JSON.')
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict) or not set(payload) <= {'question', 'session_id'}:
                raise ValueError('Solicitud no válida.')
            question, session_id = payload.get('question'), payload.get('session_id')
            if not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000:
                raise ValueError('Escribe una pregunta de entre 1 y 2000 caracteres.')
            if any(ord(c) < 32 and c not in '\n\r\t' for c in question):
                raise ValueError('La pregunta contiene caracteres de control no permitidos.')
            if session_id is not None and (not isinstance(session_id, str) or str(uuid.UUID(session_id)) != session_id):
                raise ValueError('Identificador de conversación no válido.')
        except (ValueError, TypeError, UnicodeDecodeError) as error:
            self.send_json(400, {'error': str(error)})
            return
        except TimeoutError:
            self.send_json(408, {'error': 'La solicitud tardó demasiado en llegar.'})
            return
        quick_answer = ResearchChatService.quick_answer(question.strip())
        if quick_answer is not None:
            self.send_json(200, {'session_id': session_id or str(uuid.uuid4()), **quick_answer})
            return
        if not self.server.runtime.busy.acquire(blocking=False):
            self.send_json(429, {'error': 'Hay una consulta en curso. Espera a que termine.'})
            return
        try:
            answer = self.server.runtime.worker.submit(self.server.runtime.ask, question.strip(), session_id).result()
            self.send_json(200, answer)
        except ValueError as error:
            self.send_json(422, {'error': str(error)})
        except RuntimeError as error:
            self.send_json(503, {'error': str(error)})
        except Exception:
            self.send_json(503, {'error': 'No se pudo consultar el modelo local. Revisa que Ollama tenga qwen2.5:7b-instruct disponible.'})
        finally:
            self.server.runtime.progress('idle')
            self.server.runtime.busy.release()


def main():
    parser = argparse.ArgumentParser(description='Dashboard con chat local sobre resultados ya procesados.')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--project', type=Path, default=ROOT)
    parser.add_argument('--offline', action='store_true', help='Usar los datos de data/ sin descargar una captura nueva.')
    parser.add_argument('--ram', action='store_true', help='CPU y RAM, sin VRAM; contexto de 4096 y modelo residente durante 15 minutos.')
    args = parser.parse_args()
    if args.ram:
        os.environ.update(THESIS_NUM_GPU='0', THESIS_CHAT_CONTEXT_SIZE='4096', THESIS_CHAT_KEEP_ALIVE='15m')
        print('Modo CPU/RAM: sin GPU; los pesos existentes permanecen en D:.', flush=True)
    print('Cargando resultados guardados; el modelo todavía no se consulta.', flush=True)
    runtime = ChatRuntime(args.project, refresh=not args.offline)
    try:
        with ResearchChatServer(args.project, runtime, args.port) as server:
            print(f"Datos: {runtime.status['analyzed']} tesis analizadas de {runtime.status['total']} investigaciones.", flush=True)
            print(f'Abre http://127.0.0.1:{server.server_port}/ y pulsa Asistente.', flush=True)
            print('El modelo se consulta al enviar una pregunta. Ctrl+C detiene este servidor.', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    finally:
        runtime.close()


if __name__ == '__main__':
    main()
