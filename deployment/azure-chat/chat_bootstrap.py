import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile

query = urllib.parse.urlencode({'resource':'https://storage.azure.com/', 'api-version':'2019-08-01'})
request = urllib.request.Request(os.environ['IDENTITY_ENDPOINT']+'?'+query,
                                 headers={'X-IDENTITY-HEADER':os.environ['IDENTITY_HEADER']})
with urllib.request.urlopen(request, timeout=60) as response:
    token = json.load(response)['access_token']
request = urllib.request.Request('https://sttacnademo64c56dff.blob.core.windows.net/capturas/'+os.environ['CHAT_PAYLOAD'],
                                 headers={'Authorization':'Bearer '+token, 'x-ms-version':'2023-11-03'})
with urllib.request.urlopen(request, timeout=180) as response:
    payload = response.read()
if hashlib.sha256(payload).hexdigest() != os.environ['CHAT_PAYLOAD_SHA256']:
    raise ValueError('Chat release checksum mismatch')
project = Path('/tmp/tacna-chat')
project.mkdir(exist_ok=True)
with zipfile.ZipFile(io.BytesIO(payload)) as package:
    for item in package.infolist():
        if not (project/item.filename).resolve().is_relative_to(project.resolve()):
            raise ValueError('Invalid release path')
    package.extractall(project)
os.environ.update(OLLAMA_HOST='127.0.0.1:11434', OLLAMA_MODELS='/content/models/weights',
                  OLLAMA_NO_CLOUD='1', THESIS_NUM_GPU='0', THESIS_NUM_THREADS='4',
                  THESIS_CHAT_CONTEXT_SIZE='4096', THESIS_CHAT_KEEP_ALIVE='5m')
server = subprocess.Popen(['ollama','serve'])
try:
    for attempt in range(90):
        try:
            with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=2) as response:
                tags = json.load(response)
            break
        except Exception:
            time.sleep(1)
    else:
        raise RuntimeError('Ollama did not start')
    if not any(m['name']=='qwen2.5:7b-instruct' for m in tags['models']):
        subprocess.run(['ollama','pull','qwen2.5:7b-instruct'],check=True)
    subprocess.run([sys.executable,'-u',str(project/'azure_chat_server.py')],check=True)
finally:
    server.terminate()
