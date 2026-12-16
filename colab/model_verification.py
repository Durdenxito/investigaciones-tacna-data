"""Verify the actual GGUF referenced by Ollama, independently of manifest packaging."""
import hashlib
from pathlib import Path
import shlex


def verify_model_files(model, expected, shown, models_root):
    if not isinstance(expected, dict) or 'weights' not in expected:
        raise ValueError('Paquete antiguo: vuelve a subir el ZIP corregido con UPDATE_BUNDLE=True.')
    weights = expected['weights']
    if len(weights) != 1:
        raise ValueError('Solo se admite un archivo GGUF por modelo en este verificador.')
    sources = [shlex.split(line) for line in shown.get('modelfile', '').splitlines()
               if line.strip().upper().startswith('FROM ')]
    if len(sources) != 1 or len(sources[0]) != 2:
        raise ValueError(f'Ollama no identifica el archivo GGUF utilizado por {model}.')
    source = Path(sources[0][1]).resolve()
    root = (Path(models_root) / 'blobs').resolve()
    weight = weights[0]
    if not source.is_relative_to(root) or source.name != weight['digest'].replace(':', '-'):
        raise ValueError(f'{model}: el GGUF utilizado es distinto del modelo original; no se omite la comprobación.')
    if not source.is_file() or source.stat().st_size != weight['size']:
        raise ValueError(f'{model}: archivo de pesos ausente o incompleto.')
    digest = hashlib.sha256()
    with source.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    if 'sha256:' + digest.hexdigest() != weight['digest']:
        raise ValueError(f'{model}: el contenido de los pesos no coincide con su huella.')
    if expected.get('template_sha256'):
        template = hashlib.sha256(shown.get('template', '').encode('utf-8')).hexdigest()
        if 'sha256:' + template != expected['template_sha256']:
            raise ValueError(f'{model}: la plantilla de conversación cambió; requiere revisión.')
    return {'model': model, 'weights_sha256': weight['digest'], 'weights_verified': True}
