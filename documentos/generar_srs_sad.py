"""Regenera FD03/FD04 sobre sus Word originales; exporta el mismo documento a PDF."""
import argparse
from copy import deepcopy
from datetime import datetime
from pathlib import Path
import subprocess

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

import generar
from diagramas_srs_sad import write_sources

BASE = Path(__file__).resolve().parent
SOURCES = {'FD03': 'SRS', 'FD04': 'SAD'}


def replace_text(paragraph, replacements):
    text = paragraph.text
    for old, new in replacements.items():
        text = text.replace(old, new)
    if '{Apellidos' in text:
        text = generar.META['integrante']
    if text != paragraph.text:
        assert paragraph.runs
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ''


def write_word(path, title, content, template_path=None, document_code=None):
    """Mantiene portada, secciones, márgenes, cabeceras y cuadros de la plantilla."""
    original = template_path or BASE / 'plantillas' / path.name
    code = document_code or path.name[:4]
    document = Document(original)
    for level in range(1, 4):
        name = f'Heading {level}'
        if name not in document.styles:
            style = document.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            style.base_style = document.styles['Normal']
            style.font.name = 'Arial'
            style.font.size = Pt(12)
            style.font.bold = True
            outline = OxmlElement('w:outlineLvl')
            outline.set(qn('w:val'), str(level - 1))
            style.element.get_or_add_pPr().append(outline)
    if 'Caption' not in document.styles:
        style = document.styles.add_style('Caption', WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = document.styles['Normal']
        style.font.size = Pt(10)
        style.font.italic = True
    for name in ('toc 1', 'toc 2', 'toc 3'):
        if name in document.styles:
            style = document.styles[name]
            style.font.size = Pt(9)
            style.paragraph_format.space_before = Pt(0)
            style.paragraph_format.space_after = Pt(0)
            style.paragraph_format.line_spacing = 1
    body = document.element.body
    index = next((p for p in document.paragraphs if p.text.strip() in ('INDICE GENERAL', 'Tabla de contenido')), None)
    if index is None:
        anchor = next(node for node in body if 'Tabla de contenido' in ''.join(t.text or '' for t in node.iter(qn('w:t'))))
        index = document.add_paragraph('Tabla de contenido')
        anchor.addprevious(index._p)
    after = list(body).index(index._p) + 1
    for node in list(body)[after:]:
        if node.tag != qn('w:sectPr'):
            body.remove(node)
    retained_tables = len(document.tables)
    date = datetime.now().strftime('%d/%m/%Y')
    replacements = {
        '{Nombre de Proyecto}': generar.META['proyecto'],
        '{Nombre del Sistema}': generar.META['proyecto'],
        '{Nombre de Asignatura}': generar.META['curso'],
        '{Nombre de Docente}': generar.META['docente'],
        '{Año}': generar.META['anio'], '{1.0}': '3.0',
        '{Nombre del Proyecto, lugar, año}': generar.META['proyecto'] + ', Tacna, ' + generar.META['anio'],
        '{Nombre de autor(es)}': generar.META['integrante'],
        '{Cargo que ocupa en la organización}': 'Integrantes del proyecto académico',
        '{Fecha}': date,
    }
    for paragraph in list(document.paragraphs):
        student_placeholder = '{Apellidos' in paragraph.text
        replace_text(paragraph, replacements)
        if student_placeholder and '\n' in paragraph.text:
            names = paragraph.text.splitlines()
            paragraph.runs[0].text = names[0]
            for run in paragraph.runs[1:]:
                run.text = ''
            previous = paragraph._p
            for name in names[1:]:
                node = deepcopy(paragraph._p)
                for text_node in node.iter(qn('w:t')):
                    text_node.text = ''
                node.find('.//' + qn('w:t')).text = name
                previous.addnext(node)
                previous = node
        if template_path and paragraph.text == 'Documento de Arquitectura de Software':
            replace_text(paragraph, {'Documento de Arquitectura de Software': title})
    if code == 'FD05':
        # La segunda línea de integrantes puede desplazar el salto original a una página vacía.
        year = next(p for p in document.paragraphs if p.text.strip() == generar.META['anio'])
        node = year._p.getnext()
        while node is not None and node.tag == qn('w:p'):
            following = node.getnext()
            if ''.join(t.text or '' for t in node.iter(qn('w:t'))).strip():
                break
            if list(node.iter(qn('w:br'))):
                from docx.text.paragraph import Paragraph
                paragraph = Paragraph(node, document)
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = Pt(1)
                for run in paragraph.runs:
                    run.font.size = Pt(1)
                break
            body.remove(node)
            node = following
    for section in document.sections:
        for header in (section.header, section.first_page_header, section.even_page_header):
            paragraphs = list(header.paragraphs)
            paragraphs.extend(p for table in header.tables for row in table.rows for cell in row.cells for p in cell.paragraphs)
            for paragraph in paragraphs:
                replace_text(paragraph, {'Logo de Mi Empresa': generar.META['proyecto'],
                                         'Logo de mi Cliente': SOURCES.get(code, code)})
    for table in document.tables:
        if len(table.rows) == 3 and len(table.columns) == 6:
            reasons = {'FD01': 'Factibilidad actualizada', 'FD02': 'Visión actualizada', 'FD03': 'SRS de dominio',
                       'FD04': 'Arquitectura implementada', 'FD05': 'Informe y evidencias', 'FD06': 'Propuesta actualizada'}
            values = ['3.0', 'E. Laqui / R. Podesta', 'Pendiente', 'Pendiente', date,
                      reasons.get(code, title)]
            for cell, value in zip(table.rows[2].cells, values):
                paragraph = cell.paragraphs[0]
                if paragraph.runs:
                    paragraph.runs[0].text = value
                    for run in paragraph.runs[1:]:
                        run.text = ''
                else:
                    paragraph.add_run(value)
    # El índice original es un campo con texto de ejemplo: se sustituye por uno actualizable.
    toc = document.add_paragraph()
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), 'TOC \\o "1-3" \\h \\z \\u')
    toc._p.append(field)
    update = OxmlElement('w:updateFields')
    update.set(qn('w:val'), 'true')
    document.settings.element.append(update)
    document.add_page_break()
    for kind, value in content:
        if kind == 'heading':
            level, text = value
            paragraph = document.add_paragraph(text, f'Heading {min(level, 3)}')
            paragraph.paragraph_format.keep_with_next = True
        elif kind == 'table':
            generar.add_word_table(document, value)
            table = document.tables[-1]
            if code == 'AN01' and value[0][0].startswith('Campo'):
                widths = [4.5, 3, 7.5] if len(value[0]) == 3 else [6, 9]
                table.autofit = False
                for column, width in zip(table.columns, widths):
                    column.width = Cm(width)
                for row in table.rows:
                    for cell, width in zip(row.cells, widths):
                        cell.width = Cm(width)
            for row in table.rows:
                # Evitar que una misma fila termine cortada entre páginas.
                row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        elif kind == 'image':
            caption, image = value
            with Image.open(image) as picture:
                width = min(15.0, 17.5 * picture.width / picture.height)
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.keep_with_next = True
            paragraph.add_run().add_picture(str(image), width=Cm(width))
            caption_paragraph = document.add_paragraph(caption, 'Caption')
            caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        else:
            document.add_paragraph(('• ' if kind == 'bullet' else '') + value)
    document.core_properties.title = generar.META['proyecto'] + ' — ' + title
    document.core_properties.author = '; '.join(generar.META['integrantes'])
    document.core_properties.version = '3.0'
    document.core_properties.comments = 'Estructura de la plantilla original; ampliación lógica/física solicitada.'
    document.save(path)
    check = Document(path)
    assert len(check.sections) == len(Document(original).sections)
    assert len(check.tables) >= retained_tables
    assert len(check.inline_shapes) == len(Document(original).inline_shapes) + sum(k == 'image' for k, _ in content)


def export_pdf_with_word(paths):
    import win32com.client
    word = win32com.client.DispatchEx('Word.Application')
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        for path in paths:
            doc = word.Documents.Open(str(path.resolve()), ReadOnly=False, AddToRecentFiles=False)
            try:
                doc.Fields.Update()
                for index in range(1, doc.TablesOfContents.Count + 1):
                    doc.TablesOfContents(index).Update()
                doc.Repaginate()
                doc.Save()
                stem = path.name[:4] if path.name.startswith('FD') else path.stem
                target = BASE / 'pdf' / (stem + '.pdf')
                temporary = target.with_name(stem + '-exportando.pdf')
                if temporary.exists():
                    temporary.unlink()
                doc.ExportAsFixedFormat(str(temporary.resolve()), 17)
                assert temporary.exists() and temporary.stat().st_size > 1000, 'Word no produjo el PDF: ' + stem
                temporary.replace(target)
                print(stem + ': Word e índice actualizados; PDF exportado desde Word.', flush=True)
            finally:
                doc.Close(False)
    finally:
        word.Quit()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plantuml-jar', type=Path, default=Path('C:/tools/plantuml/plantuml-1.2026.2.jar'))
    parser.add_argument('--skip-render', action='store_true')
    parser.add_argument('--latex-pdf', action='store_true', help='Alternativa sin Word; la paginación puede diferir.')
    args = parser.parse_args()
    names = write_sources()
    if not args.skip_render:
        assert args.plantuml_jar.is_file(), 'Indicar --plantuml-jar con un JAR local.'
        subprocess.run(['java', '-Djava.awt.headless=true', '-jar', str(args.plantuml_jar),
                        '-charset', 'UTF-8', '-tpng', '-o', '../latex/imagenes',
                        *[str(BASE / 'diagramas' / (name + '.puml')) for name in names]], check=True)
    targets = []
    saved_meta = deepcopy(generar.META)
    generar.META.update(fecha=datetime.now().strftime('%d/%m/%Y'), version='3.0')
    try:
        for code, source in SOURCES.items():
            content = generar.blocks((BASE / 'contenido' / (source + '.md')).read_text(encoding='utf-8'))
            path = next(BASE.parent.glob(code + '*.docx'))
            write_word(path, generar.TITLES[code], content)
            generar.write_latex(code, generar.TITLES[code], content)
            targets.append(path)
            if args.latex_pdf:
                for _ in range(2):
                    result = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error',
                                             '-output-directory=../pdf', code + '.tex'], cwd=BASE / 'latex',
                                            capture_output=True)
                    if result.returncode:
                        raise RuntimeError(result.stdout.decode('utf-8', errors='replace')[-2500:])
        if not args.latex_pdf:
            export_pdf_with_word(targets)
    finally:
        generar.META.clear()
        generar.META.update(saved_meta)


if __name__ == '__main__':
    main()
