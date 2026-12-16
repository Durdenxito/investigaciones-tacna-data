"""Restaura solo los cuatro JSON públicos fijados para reproducir la documentación."""
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent


def main():
    evidence = json.loads((BASE / 'evidencias_entrega.json').read_text(encoding='utf-8'))
    expected = {name: digest for name, digest in evidence['sources'].items() if name.startswith('chat_cache/')}
    assert len(expected) == 4
    archive = BASE / 'evidencias/datos_captura.zip'
    allowed = {'modelo_web.json', 'academic_dimensions.json', 'analysis_manifest.json', 'analysis_snapshot.json'}
    with ZipFile(archive) as bundle:
        assert set(bundle.namelist()) == allowed
        for name, digest in expected.items():
            assert re.fullmatch(r'chat_cache/[a-f0-9]{40}/[a-z_]+\.json', name)
            destination = (ROOT / name).resolve()
            assert destination.is_relative_to((ROOT / 'chat_cache').resolve())
            content = bundle.read(Path(name).name)
            assert len(content) < 64 * 1024**2
            assert hashlib.sha256(content).hexdigest() == digest
            if destination.exists() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            temporary = destination.with_suffix('.restoring.tmp')
            temporary.write_bytes(content)
            temporary.replace(destination)
    print('Captura documental restaurada y verificada; no se inició ningún modelo.')


if __name__ == '__main__':
    main()
