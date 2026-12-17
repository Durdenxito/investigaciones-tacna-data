import importlib.util
import json
from pathlib import Path
import sys
import threading
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import requests

BASE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('azure_adapter', BASE.parent/'azure_chat_server.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class BoundaryTest(unittest.TestCase):
    def setUp(self):
        self.runtime = SimpleNamespace(worker=ThreadPoolExecutor(max_workers=1), busy=threading.BoundedSemaphore(1),
            ask=lambda q,s: {'session_id':s,'answer':q}, progress=lambda p:None, status={'available':True})
        self.server = module.AzureServer(self.runtime, 'a'*64, port=0)
        self.thread = threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.url='http://127.0.0.1:'+str(self.server.server_port)
        self.headers={'Authorization':'Bearer '+'a'*64}
    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(); self.runtime.worker.shutdown()
    def test_auth_and_private_files(self):
        self.assertEqual(requests.get(self.url+'/api/chat/status').status_code,401)
        self.assertEqual(requests.get(self.url+'/../azure_chat_server.py',headers=self.headers).status_code,404)
        self.assertEqual(requests.get(self.url+'/healthz').status_code,200)
    def test_async_query_and_validation(self):
        bad=requests.post(self.url+'/api/chat',headers=self.headers,json={'question':'x','command':'exec'})
        self.assertEqual(bad.status_code,400)
        result=requests.post(self.url+'/api/chat',headers=self.headers,json={'question':'Compara las universidades'})
        self.assertEqual(result.status_code,202)
        result=requests.get(self.url+'/api/chat/result',headers=self.headers,params={'id':result.json()['task_id']})
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.json()['answer'],'Compara las universidades')
    def test_busy_limit(self):
        self.runtime.busy.acquire()
        result=requests.post(self.url+'/api/chat',headers=self.headers,json={'question':'Compara las universidades'})
        self.assertEqual(result.status_code,429)
        self.runtime.busy.release()

if __name__=='__main__': unittest.main()
