"""Authenticated Azure adapter around the repository's research chat service."""
import hmac
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit
import uuid

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT / 'scripts'))
from research_chat_server import ChatHandler, ChatRuntime, ResearchChatServer
from research_chat_service import ResearchChatService


class AzureServer(ResearchChatServer):
    def __init__(self, runtime, token, port=8765, direct_runtime=None):
        from collections import deque
        self.runtime = runtime
        self.direct_runtime = direct_runtime
        self.token = token
        self.request_times = deque()
        self.rate_lock = threading.Lock()
        self.requests_per_minute = 15
        self.tasks = {}
        self.tasks_lock = threading.Lock()
        ThreadingHTTPServer.__init__(self, ('0.0.0.0', port), AzureHandler)


class AzureHandler(ChatHandler):
    def authorized(self):
        supplied = self.headers.get('Authorization', '')
        if not hmac.compare_digest(supplied, 'Bearer ' + self.server.token):
            self.send_json(401, {'error': 'Acceso no autorizado.'})
            return False
        return True

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == '/healthz':
            self.send_json(200, {'ready': True})
            return
        if not self.authorized():
            return
        if parsed.path == '/api/chat/status':
            import requests
            status = dict(self.server.runtime.status, release=os.environ.get('CHAT_RELEASE', ''), features=['direct_statistics','clarifications'])
            try:
                models = requests.get('http://127.0.0.1:11434/api/ps', timeout=3).json()['models']
                status['loaded_models'] = [{k:m.get(k) for k in ('name','size','size_vram')} for m in models]
            except Exception:
                status['loaded_models'] = []
            self.send_json(200, status)
        elif parsed.path == '/api/chat/result':
            key = parse_qs(parsed.query).get('id', [''])[0]
            with self.server.tasks_lock:
                task = self.server.tasks.get(key)
            if not task:
                self.send_json(404, {'error': 'La consulta expiró. Vuelve a enviarla.'})
            elif not task['future'].done():
                self.send_json(202, {'pending': True})
            else:
                try:
                    self.send_json(200, task['future'].result())
                except (RuntimeError, ValueError):
                    try:
                        reply=self.server.direct_runtime.worker.submit(
                            self.server.direct_runtime.ask,'Guiar por tema: '+task.get('question',''),task.get('session'),True).result(timeout=1)
                        self.send_json(200,reply)
                    except Exception:
                        from research_chat_policy import text_reply
                        answer=text_reply('', '¿Qué tema o problema quieres investigar? Buscaremos tesis en ambos catálogos y después ajustaremos el año de publicación.', 'clarification')
                        answer['choices']=[{'label':'Definir tema o problema','question':'Quiero buscar por tema'},{'label':'Elegir año de publicación','question':'Quiero filtrar por año'}]
                        self.send_json(200,answer)
                except Exception:
                    self.send_json(503, {'error': 'No se pudo completar la consulta. Inténtalo de nuevo.'})
        else:
            self.send_json(404, {'error': 'Ruta no disponible.'})

    def do_POST(self):
        if not self.authorized():
            return
        if urlsplit(self.path).path != '/api/chat':
            self.send_json(404, {'error': 'Ruta no disponible.'})
            return
        if not self.server.allow_chat_request():
            self.send_json(429, {'error': 'Se alcanzó el límite de consultas. Espera un minuto.'})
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
            question, session = payload.get('question'), payload.get('session_id')
            if not isinstance(question, str) or not 1 <= len(question.strip()) <= 2000:
                raise ValueError('Escribe una pregunta de entre 1 y 2000 caracteres.')
            if any(ord(c) < 32 and c not in '\n\r\t' for c in question):
                raise ValueError('Caracteres de control no permitidos.')
            if session is not None and (not isinstance(session, str) or str(uuid.UUID(session)) != session):
                raise ValueError('Identificador de conversación no válido.')
        except (ValueError, TypeError, UnicodeDecodeError) as error:
            self.send_json(400, {'error': str(error)})
            return
        quick = ResearchChatService.quick_answer(question.strip())
        if quick is not None:
            self.send_json(200, {'session_id': session or str(uuid.uuid4()), **quick})
            return
        if self.server.direct_runtime is not None:
            try:
                direct = self.server.direct_runtime.worker.submit(
                    self.server.direct_runtime.ask, question.strip(), session, True).result(timeout=3)
            except Exception:
                self.send_json(503, {'error':'No se pudo verificar la estadística. Vuelve a intentarlo.'})
                return
            if direct is not None:
                self.send_json(200, direct)
                return
        if not self.server.runtime.busy.acquire(blocking=False):
            self.send_json(429, {'error': 'Hay una consulta en curso. Espera a que termine.'})
            return
        key = str(uuid.uuid4())
        future = self.server.runtime.worker.submit(self.server.runtime.ask, question.strip(), session)

        def finished(_):
            self.server.runtime.progress('idle')
            self.server.runtime.busy.release()

        future.add_done_callback(finished)
        with self.server.tasks_lock:
            now = time.monotonic()
            self.server.tasks = {k:v for k,v in self.server.tasks.items() if now - v['created'] < 900}
            self.server.tasks[key] = {'future': future, 'created': now, 'question':question.strip(), 'session':session}
        self.send_json(202, {'pending': True, 'task_id': key})


if __name__ == '__main__':
    token = os.environ['TACNA_CHAT_TOKEN']
    if len(token) < 32:
        raise ValueError('Missing service authentication token')
    runtime = ChatRuntime(PROJECT, refresh=False)
    print('Chat ready:', json.dumps(runtime.status), flush=True)
    direct_runtime = ChatRuntime(PROJECT, refresh=False)
    with AzureServer(runtime, token, direct_runtime=direct_runtime) as server:
        server.serve_forever()
