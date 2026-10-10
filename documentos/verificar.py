"""Comprueba metadatos, esquema de documentos y límites de página del PDF."""
from pathlib import Path
import re
import fitz
from docx import Document

base = Path(__file__).resolve().parent
pdfs = sorted((base / 'pdf').glob('FD*.pdf'))
words = sorted(base.parent.glob('FD*.docx'))
assert len(pdfs) == len(words) == 6
for path in pdfs:
    pdf = fitz.open(path)
    text = '\n'.join(page.get_text() for page in pdf)
    assert 'Dashboard de investigación' in text, path
    assert 'Patrick Cuadros Quiroga' in pdf[0].get_text(), path
    assert '2022073907' in pdf[0].get_text(), path
    assert len(pdf) >= 4
    assert len(pdf[2].get_text()) > 300
    for page in pdf:
        for block in page.get_text('blocks'):
            assert block[0] >= 0 and block[2] <= page.rect.width + 1 and block[3] <= page.rect.height + 1, (path, block[:4])
    print(path.name, len(pdf), 'paginas', sum(len(page.get_images()) for page in pdf), 'imagenes')
for path in words:
    doc = Document(path)
    text = '\n'.join(p.text for p in doc.paragraphs) + '\n' + '\n'.join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    assert not re.search(r'\{Nombre|\{Apellidos|\{Año', text), path
    assert 'Dashboard de investigación' in text and 'Patrick Cuadros Quiroga' in text and '2022073907' in text, path
    assert len(doc.inline_shapes) > 0
    assert abs(doc.sections[0].page_width.cm - 21) < 0.01
    assert abs(doc.sections[0].left_margin.cm - 3) < 0.01
print('OK: seis PDF y seis Word con portada, contenido e imagenes.')
