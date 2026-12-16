"""Paste this cell into the existing Colab notebook after stopping run_session."""
from google.colab import files
import importlib
import zipfile

uploaded = files.upload()  # Select the corrected thesis_document.py only.
source = uploaded['thesis_document.py']
compile(source, 'thesis_document.py', 'exec')
(PROJECT / 'etl/thesis_document.py').write_bytes(source)

# Keep the correction for later sessions without uploading the whole bundle again.
bundle = PERSISTENT / 'tacna_colab_bundle.zip'
temporary = bundle.with_suffix('.tmp.zip')
with zipfile.ZipFile(bundle) as previous, zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as updated:
    for item in previous.infolist():
        if item.filename != 'etl/thesis_document.py':
            updated.writestr(item, previous.read(item.filename))
    updated.writestr('etl/thesis_document.py', source)
temporary.replace(bundle)

import thesis_document
import thesis_catalog
importlib.invalidate_caches()
importlib.reload(thesis_document)
thesis_catalog.extract_pdf = thesis_document.extract_pdf
print('Lector PDF corregido y guardado. Vuelve a ejecutar la celda 4 para reintentar los fallidos.')
