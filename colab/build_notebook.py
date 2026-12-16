"""Generate a plain-Python Colab notebook; this script never starts a model."""
import json
from pathlib import Path
import textwrap

cells = []


def md(value):
    cells.append({'cell_type': 'markdown', 'id': f'tacna-{len(cells)}', 'metadata': {}, 'source': textwrap.dedent(value).strip().splitlines(True)})


def code(value):
    cells.append({'cell_type': 'code', 'id': f'tacna-{len(cells)}', 'execution_count': None, 'outputs': [], 'metadata': {},
                  'source': textwrap.dedent(value).strip().splitlines(True)})


md('''
# Dashboard de investigación — procesamiento en GPU
Para analizar tesis, ejecuta las secciones en orden. Para usar solo el chat, ejecuta el montaje de Drive,
las secciones 1 y 2, y después la sección 6. Primero: **Entorno de ejecución → Cambiar tipo de entorno → GPU**.
Este notebook ejecuta Qwen2.5 7B en Colab, sin activar el modelo de tu PC.
El paquete se descarga automáticamente del repositorio público.
Drive guarda resultados reanudables; las sesiones y la disponibilidad de GPU son limitadas.
No utiliza túneles, servidores públicos ni técnicas para evitar las desconexiones de Colab.
''')
code('''
import os, sys, json, subprocess, shutil, time, zipfile
from pathlib import Path
if not Path('/content').is_dir():
    raise RuntimeError('Ejecuta este notebook en Google Colab, no en tu PC.')
subprocess.run(['nvidia-smi'], check=True)
from google.colab import drive, files
drive.mount('/content/drive')
PERSISTENT = Path('/content/drive/MyDrive/investigaciones_tacna_gpu')
PERSISTENT.mkdir(parents=True, exist_ok=True)
PROJECT = Path('/content/tacna_project')
PROJECT.mkdir(exist_ok=True)
''')
md('## 1. Preparar y actualizar el paquete del proyecto')
code('''
import hashlib
import urllib.request
bundle = PERSISTENT / 'tacna_colab_bundle.zip'
UPDATE_BUNDLE = False  # True permite subir manualmente un paquete corregido.
public_base = 'https://raw.githubusercontent.com/Durdenxito/investigaciones-tacna-data/main/'
package = None
if not UPDATE_BUNDLE:
    try:
        with urllib.request.urlopen(public_base + 'colab/bundle_manifest.json?t=' + str(int(time.time())), timeout=30) as response:
            package_manifest = json.load(response)
        if not bundle.exists() or hashlib.sha256(bundle.read_bytes()).hexdigest() != package_manifest['sha256']:
            with urllib.request.urlopen(public_base + 'colab/tacna_colab_bundle.zip?v=' + package_manifest['sha256'], timeout=90) as response:
                package = response.read(20 * 1024 * 1024 + 1)
            if len(package) > 20 * 1024 * 1024 or hashlib.sha256(package).hexdigest() != package_manifest['sha256']:
                raise ValueError('El paquete descargado no coincide con su huella.')
    except Exception as error:
        print('No se pudo comprobar el paquete remoto:', type(error).__name__)
        if not bundle.exists(): UPDATE_BUNDLE = True
if UPDATE_BUNDLE:
    print('Selecciona tacna_colab_bundle.zip de la carpeta colab del proyecto.')
    uploaded = files.upload()
    package = uploaded['tacna_colab_bundle.zip']
    del uploaded
if package is not None:
    if bundle.exists():
        shutil.copyfile(bundle, PERSISTENT / 'previous_bundle.zip')
        if (PERSISTENT / 'quality_gate.json').exists():
            shutil.copyfile(PERSISTENT / 'quality_gate.json', PERSISTENT / 'previous_quality_gate.json')
    temporary = bundle.with_suffix('.tmp.zip'); temporary.write_bytes(package); temporary.replace(bundle)
with zipfile.ZipFile(bundle) as archive:
    for name in archive.namelist():
        destination = (PROJECT / name).resolve()
        if not destination.is_relative_to(PROJECT.resolve()):
            raise ValueError('Ruta no permitida en el ZIP')
    archive.extractall(PROJECT)
# Reload project imports when reusing a Python session after updating the bundle.
for module_name, module in list(sys.modules.items()):
    module_path = getattr(module, '__file__', None)
    if module_path and Path(module_path).resolve().is_relative_to(PROJECT.resolve()):
        sys.modules.pop(module_name, None)
os.chdir(PROJECT)
for name in ('modelo_web.json', 'research_features.csv'):
    try:
        with urllib.request.urlopen(public_base + 'data/' + name + '?t=' + str(int(time.time())), timeout=60) as response:
            content = response.read(64 * 1024 * 1024 + 1)
        if len(content) > 64 * 1024 * 1024: raise ValueError('Archivo de datos demasiado grande')
        if name.endswith('.json'):
            if json.loads(content)['schema_version'] != 1: raise ValueError('Esquema no compatible')
        else:
            import csv, io
            if 'record_id' not in next(csv.reader(io.StringIO(content.decode('utf-8')))):
                raise ValueError('CSV sin identificador de investigación')
        (PROJECT / 'data' / name).write_bytes(content)
    except Exception as error:
        print('Se conserva la captura del paquete para', name, type(error).__name__)
os.environ.update(THESIS_STORE='/content/tacna_cache', THESIS_NUM_GPU='999',
                  THESIS_NUM_THREADS='2', THESIS_OCR_DATA='/content/ocr/tessdata',
                  OLLAMA_MODELS='/content/ollama_models', OLLAMA_NO_CLOUD='1',
                  OLLAMA_HOST='127.0.0.1:11434')
Path(os.environ['THESIS_STORE']).mkdir(exist_ok=True)
sys.path.insert(0, str(PROJECT / 'etl'))
sys.path.insert(0, str(PROJECT / 'colab'))
''')
md('## 2. Instalar dependencias y descargar los mismos modelos en Colab')
code('''
import os
if 'PROJECT' not in globals() or not os.environ.get('THESIS_OCR_DATA'):
    raise RuntimeError('Ejecuta primero la sección 1 completa para configurar las rutas del proyecto y OCR.')
subprocess.run(['apt-get', 'update', '-qq'], check=True)
subprocess.run(['apt-get', 'install', '-y', '-qq', 'tesseract-ocr', 'tesseract-ocr-spa',
                'libtesseract-dev', 'libleptonica-dev', 'pkg-config', 'zstd'], check=True)
subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'requests', 'numpy',
                'pypdf==6.11.0', 'PyMuPDF==1.27.2.3', 'Pillow==12.2.0', 'tesserocr==2.13.0'], check=True)
import urllib.request
ocr = Path(os.environ['THESIS_OCR_DATA']); ocr.mkdir(parents=True, exist_ok=True)
for language in ('spa', 'eng'):
    target = ocr / (language + '.traineddata')
    if not target.exists():
        urllib.request.urlretrieve('https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/' + language + '.traineddata', target)
if not shutil.which('ollama'):
    installer = Path('/content/install_ollama.sh')
    urllib.request.urlretrieve('https://ollama.com/install.sh', installer)
    subprocess.run(['sh', str(installer)], check=True)
import requests
try:
    requests.get('http://127.0.0.1:11434/api/version', timeout=3).raise_for_status()
except requests.RequestException:
    ollama_log = open('/content/ollama.log', 'a')
    server = subprocess.Popen(['ollama', 'serve'], stdout=ollama_log, stderr=subprocess.STDOUT,
                              start_new_session=True)
for attempt in range(60):
    try:
        version = requests.get('http://127.0.0.1:11434/api/version', timeout=2)
        version.raise_for_status()
        break
    except requests.RequestException:
        time.sleep(1)
else:
    raise RuntimeError('Ollama no arrancó. Revisa /content/ollama.log')
expected = json.loads((PROJECT / 'colab/expected_models.json').read_text())
for model in expected:
    subprocess.run(['ollama', 'pull', model], check=True)
from model_verification import verify_model_files
for model, specification in expected.items():
    print('Comprobando los archivos reales de', model, flush=True)
    metadata = requests.post('http://127.0.0.1:11434/api/show', json={'model': model}, timeout=30)
    metadata.raise_for_status()
    print(verify_model_files(model, specification, metadata.json(), os.environ['OLLAMA_MODELS']))
gpu = subprocess.check_output(['nvidia-smi', '--query-gpu=name', '--format=csv,noheader'], text=True).strip()
os.environ['THESIS_RUNTIME_ID'] = gpu + '|ollama=' + version.json()['version']
print('GPU:', gpu, '| modelos y versiones verificados')
response = requests.post('http://127.0.0.1:11434/api/generate', json={
    'model': 'qwen2.5:7b-instruct', 'stream': False, 'prompt': '',
    'options': {'num_gpu': 999, 'num_thread': 2, 'num_ctx': 8192}}, timeout=300)
response.raise_for_status()
loaded = requests.get('http://127.0.0.1:11434/api/ps', timeout=10).json()['models']
qwen = next(m for m in loaded if m['name'] == 'qwen2.5:7b-instruct')
if qwen.get('size_vram', 0) < 0.9 * qwen['size']:
    raise RuntimeError('El modelo no cabe mayoritariamente en GPU. Revisa el entorno asignado antes de continuar.')
subprocess.run(['ollama', 'ps'], check=True)
''')
md('''
## 3. Validar el clasificador en esta GPU
Se repiten las diez referencias como prueba de regresión del cambio de hardware, no como una nueva muestra independiente.
El catálogo queda bloqueado si no supera los umbrales. La velocidad real se mide aquí.
''')
code('''
from thesis_processing import processing_signature
from quality_gate import require_gate
from thesis_catalog import build_queue
signature = processing_signature()
gate_path = PROJECT / 'evaluation/quality_gate.json'
saved_gate = PERSISTENT / 'quality_gate.json'
if saved_gate.exists():
    shutil.copyfile(saved_gate, gate_path)
try:
    require_gate(gate_path)
    print('Validación vigente recuperada de Drive.')
except (FileNotFoundError, ValueError):
    started = time.monotonic()
    subprocess.run([sys.executable, '-u', 'etl/thesis_evaluation.py', '--references',
                    'evaluation/third_review_cases.json', '--version', 'colab-' + signature[:12],
                    '--split', 'holdout', '--scope', 'full', '--write-gate'], check=True)
    print('Tiempo de validación (segundos):', round(time.monotonic() - started))
    report = PROJECT / ('evaluation/results/colab-' + signature[:12] + '/holdout/full/metrics.json')
    shutil.copyfile(report, PERSISTENT / 'gpu_validation_metrics.json')
    require_gate(gate_path)
    shutil.copyfile(gate_path, saved_gate)
from thesis_processing import analysis_policy_signature
from checkpoint_compatibility import migrate_legacy
gate = require_gate(gate_path)
policy = analysis_policy_signature()
print('Checkpoints antiguos compatibles recuperados:', migrate_legacy(PROJECT, PERSISTENT, gate, policy))
build_queue(PROJECT / 'data/modelo_web.json', PROJECT / 'data/catalog_queue.json')
subprocess.run(['ollama', 'ps'], check=True)
print('Comprueba arriba que Qwen está usando GPU. Revisa las métricas guardadas en Drive.')
''')
md('''
## 4. Procesar y publicar el catálogo
En el panel de la llave de Colab, añade el secreto `GITHUB_TOKEN` y permite acceso a este cuaderno.
Usa un token de GitHub limitado al repositorio `Durdenxito/investigaciones-tacna-data`, con Contents: Read and write.
El token se lee en memoria y no se guarda en archivos ni se imprime. No lo pegues en una celda.
Ejecuta esta celda para sesiones de hasta cuatro horas. Al terminar puedes ejecutarla otra vez.
Cada resultado terminado se guarda en Drive; una desconexión puede obligar a repetir el documento en curso.
Los PDF y vectores temporales se eliminan de la VM después de guardar su clasificación y citas.
''')
code('''
from session_runner import run_session
from github_publisher import GitHubPublisher
from google.colab import userdata
publisher = None
try:
    publication_token = userdata.get('GITHUB_TOKEN')
    publisher = GitHubPublisher(publication_token)
    del publication_token
    print('Publicación automática activada para Durdenxito/investigaciones-tacna-data.')
except Exception:
    print('Falta el secreto GITHUB_TOKEN: se guardará en Drive, sin publicar en el dashboard.')
run_session(PROJECT, PERSISTENT, hours=4, publisher=publisher, priority_from=2021, priority_university='')
''')
md('## 5. Descargar los CSV para el proyecto local o Power BI')
code('''
for name in ('research_features.csv', 'research_evidence.csv', 'analysis_features.csv'):
    path = PERSISTENT / name
    if path.exists():
        files.download(str(path))
    else:
        print('Todavía no se generó:', name)
''')
md('''
## 6. Chat con las investigaciones procesadas
Detén o espera a que termine la celda 4 antes de conversar, para no compartir la GPU con el análisis.
En un entorno nuevo basta ejecutar el montaje de Drive, preparación e instalación (secciones 1 y 2).
El chat no requiere ejecutar el catálogo ni publicar resultados. No cambia clasificaciones ni checkpoints.
Descarga una captura pública consistente e incorpora resultados compatibles de tu Drive, aunque aún no se hayan publicado.
Las preguntas se responden con cálculos del catálogo y citas guardadas, no con el texto completo de cada PDF.
''')
code('''
from research_data_store import ResearchDataStore
from research_chat_service import ResearchChatService
if 'chat_store' in globals():
    chat_store.close()
chat_store = ResearchDataStore.from_project(PROJECT, PERSISTENT, refresh_public=True)
research_chat = ResearchChatService(chat_store)
print('Investigaciones cargadas:', len(chat_store.rows))
print('Tesis con análisis disponible:', sum(row['processing_status'] == 'completed' for row in chat_store.rows.values()))
print('Resultados compatibles recuperados de Drive:', getattr(chat_store, 'drive_results', 0))
print('Chat listo. Esta preparación solo carga datos; el modelo se consulta al enviar una pregunta.')
''')
md('''
Prueba: «Compara la aplicación real documentada entre UPT y UNJBG» o
«Muéstrame investigaciones implementadas de ingeniería publicadas desde 2020».
Puedes continuar con «¿Y solo en UPT?» o pedir las evidencias de las tesis mostradas.
Escribe `/reiniciar` para limpiar la conversación y `/salir` para terminar.
Para incorporar nuevos análisis, vuelve a ejecutar primero la celda de carga del chat.
''')
code('''
from IPython.display import display, Markdown
while True:
    question = input('Tú (/salir para terminar): ').strip()
    if question.lower() == '/salir':
        break
    if question.lower() == '/reiniciar':
        research_chat.reset()
        print('Conversación reiniciada.')
        continue
    if not question:
        continue
    try:
        answer = research_chat.ask(question)
        display(Markdown(answer['markdown']))
    except Exception as error:
        print('No se pudo responder:', str(error))
''')
md('''
No se ha ejecutado ni medido este notebook en una GPU de Colab desde el entorno local.
El tamaño y tipo de GPU y la duración de las sesiones dependen de disponibilidad y de tu plan.
Fuente: https://research.google.com/colaboratory/faq.html
''')

if __name__ == '__main__':
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {
        'colab': {'name': 'Investigaciones_Tacna_GPU.ipynb'}, 'accelerator': 'GPU',
        'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}}, 'cells': cells}
    path = Path(__file__).with_name('Investigaciones_Tacna_GPU.ipynb')
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=2), encoding='utf-8')
    print(path)
