"""Verifica plantillas, estructura, figuras, esquema físico y separación de niveles."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import unicodedata
from zipfile import ZipFile

from docx import Document
from docx.oxml.ns import qn
import fitz

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent


def plain(value):
    value = ''.join(c for c in unicodedata.normalize('NFD', value.lower()) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]', '', value)


SRS_HEADINGS = '''INTRODUCCION
I. Generalidades de la Empresa
1. Nombre de la Empresa
2. Vision
3. Mision
4. Organigrama
II. Visionamiento de la Empresa
1. Descripcion del Problema
2. Objetivos de Negocios
3. Objetivos de Diseño
4. Alcance del proyecto
5. Viabilidad del Sistema
6. Informacion obtenida del Levantamiento de Informacion
III. Análisis de Procesos
a) Diagrama del Proceso Actual – Diagrama de actividades
b) Diagrama del Proceso Propuesto – Diagrama de actividades Inicial
IV Especificacion de Requerimientos de Software
a) Cuadro de Requerimientos funcionales Inicial
b) Cuadro de Requerimientos No funcionales
c) Cuadro de Requerimientos funcionales Final
d) Reglas de Negocio
V Fase de Desarrollo
1. Perfiles de Usuario
2. Modelo Conceptual
a) Diagrama de Paquetes
b) Diagrama de Casos de Uso
c) Escenarios de Caso de Uso (narrativa)
3. Modelo Logico
a) Analisis de Objetos
b) Diagrama de Actividades con objetos
c) Diagrama de Secuencia
d) Diagrama de Clases
CONCLUSIONES
RECOMENDACIONES
BIBLIOGRAFIA
WEBGRAFIA'''.splitlines()


def verify():
    report = {'documents': {}, 'checks': []}
    sources = {'FD03': 'SRS', 'FD04': 'SAD'}
    for code, source in sources.items():
        path = next(ROOT.glob(code + '*.docx'))
        original = next((BASE / 'plantillas').glob(code + '*.docx'))
        doc, template = Document(path), Document(original)
        text = '\n'.join(p.text for p in doc.paragraphs)
        tables = '\n'.join(cell.text for table in doc.tables for row in table.rows for cell in row.cells)
        assert not re.search(r'\{Nombre|\{Apellidos|\{Año|Logo de [Mm]i', text + tables)
        assert all(value in text for value in ('Dashboard de investigación', 'Ing. PATRICK CUADROS QUIROGA', '2022073907', 'RICHARD ALEXIS PODESTA CONDORI', '2022075743'))
        assert doc.core_properties.version == '3.0'
        assert len(doc.sections) == len(template.sections)
        for section, reference in zip(doc.sections, template.sections):
            for field in ('page_width', 'page_height', 'left_margin', 'right_margin', 'top_margin', 'bottom_margin'):
                assert abs(getattr(section, field) - getattr(reference, field)) <= 635, (code, field)
        for table in doc.tables[:2]:
            assert len(table.rows) == 3 and len(table.columns) == 6
            assert table.rows[0].cells[0].text == 'CONTROL DE VERSIONES'
            assert table.rows[2].cells[0].text == '3.0'
            assert table.rows[2].cells[2].text == table.rows[2].cells[3].text == 'Pendiente'
        with ZipFile(original) as z:
            media = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
        with ZipFile(path) as z:
            embedded = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
            assert media <= embedded, 'Se perdió una imagen de la plantilla'
            xml = z.read('word/document.xml').decode()
            assert 'TOC ' in xml
        expected_images = re.findall(r'!\[.*?\]\((.*?)\)', (BASE / 'contenido' / (source + '.md')).read_text(encoding='utf-8'))
        for relative in expected_images:
            image = (BASE / 'contenido' / relative).resolve()
            assert hashlib.sha256(image.read_bytes()).hexdigest() in embedded, 'Imagen no incrustada: ' + relative
        headings = [p.text for p in doc.paragraphs if p.style.name.startswith('Heading ')]
        if code == 'FD03':
            actual = [plain(h) for h in headings if not h.startswith('e)')]
            assert actual == [plain(h) for h in SRS_HEADINGS], 'Cambió el orden de la plantilla SRS'
            assert any('Diagrama lógico de la información' in h for h in headings)
        else:
            # En SAD los títulos están en el cuerpo de la plantilla, no solo en el índice.
            expected = [p.text for p in template.paragraphs if p.text.strip() and (
                p.style.name in ('Heading 1', 'Heading 3', 'toc 2')
                or p.text.strip() in ('INTRODUCCIÓN', 'Priorización de requerimientos', 'Restricciones'))]
            position = -1
            actual = [plain(re.sub(r'^\d+(?:\.\d+)*\.\s*', '', h)) for h in headings]
            for title in expected:
                position = actual.index(plain(title), position + 1)
            assert any('Diagrama físico' in h for h in headings)
        pdf = fitz.open(BASE / 'pdf' / (code + '.pdf'))
        assert len(pdf) >= 10
        pdf_text = '\n'.join(page.get_text() for page in pdf)
        assert not re.search(r'Logo de [Mm]i|\{Nombre', pdf_text)
        assert all(value in pdf[0].get_text() for value in ('Dashboard de investigación', 'Ing. PATRICK CUADROS QUIROGA', '2022073907', 'RICHARD ALEXIS PODESTA CONDORI', '2022075743'))
        assert 'INDICE GENERAL' in pdf_text or 'ÍNDICE GENERAL' in pdf_text
        assert len([page for page in pdf if len(page.get_text().strip()) < 30]) == 0
        for page in pdf:
            for block in page.get_text('blocks'):
                assert block[0] >= -1 and block[1] >= -1 and block[2] <= page.rect.width + 1 and block[3] <= page.rect.height + 1
            for item in page.get_images():
                for rect in page.get_image_rects(item[0]):
                    assert rect.x0 >= -1 and rect.y0 >= -1 and rect.x1 <= page.rect.width + 1 and rect.y1 <= page.rect.height + 1
        assert sum(len(page.get_images()) for page in pdf) >= len(expected_images) + 1
        report['documents'][source] = {'word': path.name, 'pdf_pages': len(pdf), 'diagrams': len(expected_images),
                                      'word_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                                      'pdf_sha256': hashlib.sha256((BASE / 'pdf' / (code + '.pdf')).read_bytes()).hexdigest()}
    srs = (BASE / 'contenido/SRS.md').read_text(encoding='utf-8')
    for path in (BASE / 'diagramas').glob('srs_*.puml'):
        srs += '\n' + path.read_text(encoding='utf-8')
    srs = re.sub(r'https?://\S+', '', srs)
    assert not re.search(r'\b(?:ETL|SQL|SQLite|JSON|CSV|HTTP|HTTPS|API|Python|JavaScript|Ollama|Qwen|Docker|Azure|GitHub|PK|FK|endpoint|workflow)\b', srs, re.I), 'Terminología de implementación en SRS'
    connection = sqlite3.connect('file:' + (ROOT / 'data/catalogo.sqlite').resolve().as_posix() + '?mode=ro', uri=True)
    try:
        statements = [s + ';' for s, in connection.execute("SELECT sql FROM sqlite_master WHERE type='table' ORDER BY name")]
    finally:
        connection.close()
    assert len(statements) == 10
    schema = (BASE / 'esquema_fisico_actual.sql').read_text(encoding='utf-8')
    assert all(s in schema for s in statements)
    # Verificar los nombres técnicos citados sin cargar ni consultar ningún modelo.
    for filename, names in {
        'etl/research_chat_service.py': ('ResearchChatService',),
        'etl/research_query_service.py': ('ResearchQueryService',),
        'etl/research_data_store.py': ('ResearchDataStore',),
        'scripts/research_chat_server.py': ('ChatRuntime', 'ChatHandler'),
    }.items():
        tree = ast.parse((ROOT / filename).read_text(encoding='utf-8-sig'))
        actual = {n.name for n in tree.body if isinstance(n, ast.ClassDef)}
        assert set(names) <= actual
    report['checks'] = ['Estructura y formato de plantillas', 'Portadas y cuadros de versión',
                        'Figuras incrustadas en Word y PDF', 'PDF sin recortes ni páginas vacías',
                        'SRS sin términos de implementación', 'Diez tablas fieles a SQLite',
                        'Clases documentadas presentes en el código']
    (BASE / 'verificacion_srs_sad.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    verify()
