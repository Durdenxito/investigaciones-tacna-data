"""Comprueba metadatos, esquema de documentos y límites de página del PDF."""
from pathlib import Path
import hashlib
import json
import re
import fitz
from docx import Document

base = Path(__file__).resolve().parent
capture = json.loads((base / 'reportes_web.json').read_text(encoding='utf-8'))
allowed_sources = {'data/modelo_web.json', 'web/index.html', 'web/styles.css', 'web/core.js', 'web/app.js', 'documentos/capturar_reportes.cjs'}
assert set(capture['sources']) == allowed_sources, 'Fuentes de captura inesperadas.'
for name, expected in capture['sources'].items():
    content = (base.parent / name).read_text(encoding='utf-8-sig').replace('\r\n', '\n').encode('utf-8')
    assert hashlib.sha256(content).hexdigest() == expected, 'Regenerar capturas: ' + name
assert {r['report'] for r in capture['captures']} >= {'panorama', 'tiempo', 'universidades', 'madurez', 'temas', 'explorar'}
for item in capture['captures']:
    path = (base / 'latex/imagenes' / item['file']).resolve()
    assert path.parent == (base / 'latex/imagenes').resolve()
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], 'Captura modificada: ' + item['file']
# Comprueba el escenario económico hipotético de FD01 con flujos sin redondear.
factor = sum(1 / 1.10 ** year for year in range(1, 4))
assert round(-820 + 720 * factor, 2) == 970.53
assert round(900 * factor / (820 + 180 * factor), 2) == 1.77
assert abs(-820 + sum(720 / 1.6990198088420858 ** year for year in range(1, 4))) < 0.01
assert round(-820 + 360 * factor, 2) == 75.27
assert round(-820 + 180 * factor, 2) == -372.37
assert round((820 / factor + 180) / (12 * 15), 2) == 2.83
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
    assert '2.0' in text, path
    if path.stem == 'FD04':
        assert all(value in text for value in ['FactRegistro', 'registro_id', 'DimUniversidad', 'Modelo de datos implementado']), path
        assert all(value in text for value in ['Clases de diseño', 'MencionAutor', 'DashboardWeb']), path
        assert sum(len(page.get_images()) for page in pdf) >= 5, 'FD04 debe incluir ambos diagramas de clases.'
        assert all(value in text for value in ['Data Lake', 'Infraestructura y conexiones', 'Carga periódica automatizada']), path
        assert sum(len(page.get_images()) for page in pdf) >= 8, 'FD04 debe incluir los tres diagramas Azure.'
    if path.stem == 'FD05':
        assert set(re.findall(r'Reporte ([1-6]):', text)) == set('123456'), 'Faltan reportes en FD05.'
        assert sum(len(page.get_images()) for page in pdf) >= 9, 'FD05 debe incluir las seis capturas.'
    if path.stem in {'FD01', 'FD05', 'FD06'}:
        assert all(value in text for value in ['970,53', '69,90', '75,27']), path
    for page in pdf:
        for block in page.get_text('blocks'):
            assert block[0] >= 0 and block[2] <= page.rect.width + 1 and block[3] <= page.rect.height + 1, (path, block[:4])
        for image in page.get_images():
            for rect in page.get_image_rects(image[0]):
                assert rect.x0 >= -1 and rect.y0 >= -1 and rect.x1 <= page.rect.width + 1 and rect.y1 <= page.rect.height + 1, (path, rect)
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
