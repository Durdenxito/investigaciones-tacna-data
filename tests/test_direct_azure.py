import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from test_research_chat import fixture
from test_azure_adapter import module
from research_chat_server import ChatRuntime
from research_data_store import ResearchDataStore
import requests, threading, unittest
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

def store_factory(_):
    model,snapshot,proofs=fixture()
    return ResearchDataStore(model,snapshot,proofs=proofs)

class DirectBoundaryTest(unittest.TestCase):
    def setUp(self):
        self.fast=ChatRuntime('.',refresh=False,store_factory=store_factory)
        self.model=SimpleNamespace(worker=ThreadPoolExecutor(max_workers=1),busy=threading.BoundedSemaphore(1),
            status={'available':True},progress=lambda p:None,ask=lambda *args:(_ for _ in ()).throw(AssertionError('Model must not run')))
        self.server=module.AzureServer(self.model,'b'*64,port=0,direct_runtime=self.fast)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url='http://127.0.0.1:'+str(self.server.server_port)+'/api/chat'
        self.headers={'Authorization':'Bearer '+'b'*64}
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.fast.close();self.model.worker.shutdown()
    def post(self,question,session=None):
        r=requests.post(self.url,headers=self.headers,json={'question':question,'session_id':session},timeout=5)
        self.assertEqual(r.status_code,200,r.text)
        return r.json()
    def test_statistics_bypass_busy_model_and_return_verified_counts(self):
        self.model.busy.acquire()
        try:
            a=self.post('Cuántas investigaciones hay en todo el catálogo')
            self.assertEqual(a['execution'],'direct')
            self.assertEqual(a['report']['selected_count'],5)
        finally:self.model.busy.release()
    def test_clarification_keeps_session_and_selected_university(self):
        a=self.post('Cuántas tesis aplicadas de UPT')
        self.assertEqual(a['kind'],'clarification')
        b=self.post(a['choices'][0]['question'],a['session_id'])
        self.assertEqual(a['session_id'],b['session_id'])
        self.assertEqual(b['report']['selected_count'],1)
        c=self.post('ahora solo UNJBG',b['session_id'])
        self.assertEqual(c['report']['selected_count'],0)
        self.assertEqual(c['report']['plan']['filters']['application_status'],['real_application_documented'])

if __name__=='__main__':unittest.main()
