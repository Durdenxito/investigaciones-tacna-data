"""Build an allowlisted Colab upload package without documents, PBIX, tokens or models."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def build():
    paths = list((ROOT / 'etl').glob('*.py')) + [ROOT / 'etl' / name for name in ('local_model.json', 'academic_units.json')]
    paths += [ROOT / p for p in ('data/modelo_web.json', 'data/research_features.csv',
                                 'evaluation/third_review_cases.json', 'colab/session_runner.py',
                                 'colab/model_verification.py', 'colab/github_publisher.py', 'colab/checkpoint_compatibility.py')]
    expected = {}
    for name, tag in [('qwen2.5', '7b-instruct'), ('embeddinggemma', 'latest')]:
        path = Path('D:/Ollama/models/manifests/registry.ollama.ai/library') / name / tag
        if not path.is_file():
            raise FileNotFoundError(f'Cannot pin the existing model weights: {path}')
        manifest = json.loads(path.read_text(encoding='utf-8'))
        weights = [dict(digest=layer['digest'], size=layer['size']) for layer in manifest['layers']
                   if layer['mediaType'] == 'application/vnd.ollama.image.model']
        if len(weights) != 1:
            raise ValueError(f'Expected one GGUF for {name}:{tag}')
        templates = [layer['digest'] for layer in manifest['layers']
                     if layer['mediaType'] == 'application/vnd.ollama.image.template']
        expected[name + ':' + tag] = {'weights': weights, 'template_sha256': templates[0] if templates else None,
                                     'manifest_sha256': 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()}
    destination = ROOT / 'colab/tacna_colab_bundle.zip'
    with zipfile.ZipFile(destination, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            archive.write(path, path.relative_to(ROOT).as_posix())
        archive.writestr('colab/expected_models.json', json.dumps(expected, indent=2))
    manifest = {'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'size': destination.stat().st_size}
    (ROOT / 'colab/bundle_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(destination, destination.stat().st_size, 'bytes')
    return destination


if __name__ == '__main__':
    build()
