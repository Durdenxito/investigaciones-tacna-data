"""Genera Word con sus portadas originales y PDF con XeLaTeX."""
import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from PIL import Image

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
META = json.loads((BASE / 'datos_portada.json').read_text(encoding='utf-8'))
if META.get('version') != '3.0' and (ROOT / 'data/manifest.json').exists():
    stamp = json.loads((ROOT / 'data/manifest.json').read_text(encoding='utf-8'))['generated_at']
    META['fecha'] = datetime.fromisoformat(stamp).astimezone(timezone(timedelta(hours=-5))).strftime('%d/%m/%Y')
TITLES = {
    'FD01': 'Informe de Factibilidad',
    'FD02': 'Documento de Visión',
    'FD03': 'Documento de Especificación de Requerimientos de Software',
    'FD04': 'Documento de Arquitectura de Software',
    'FD05': 'Informe Final',
    'FD06': 'Propuesta del Proyecto',
}


def blocks(text):
    lines = text.splitlines()
    result = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith('|'):
            table = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                cells = [c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells):
                    table.append(cells)
                i += 1
            assert len(table) > 1 and all(len(r) == len(table[0]) for r in table), 'Tabla irregular'
            result.append(('table', table))
            continue
        image = re.fullmatch(r'!\[(.*?)\]\((.*?)\)', line)
        if image:
            path = (BASE / 'contenido' / image[2]).resolve()
            assert path.is_relative_to(BASE) and path.exists(), path
            result.append(('image', (image[1], path)))
        elif line.startswith('#'):
            result.append(('heading', (len(line) - len(line.lstrip('#')), line.lstrip('#').strip())))
        elif line.startswith('- '):
            result.append(('bullet', line[2:]))
        else:
            result.append(('text', line))
        i += 1
    return result


def tex(value):
    escaped = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#', '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    parts = re.split(r'(https?://\S+)', value)
    return ''.join(r'\url{' + p + '}' if p.startswith(('http://', 'https://')) else ''.join(escaped.get(c, c) for c in p) for p in parts)


def tex_table(rows):
    count = len(rows[0])
    widths = [0.18, 0.55, 0.27] if count == 3 else [0.08, 0.24, 0.14, 0.14, 0.14, 0.26] if count == 6 else [1 / count] * count
    spec = '|' + '|'.join(r'>{\raggedright\arraybackslash}p{' + f'{(15 - .43 * count - .04) * width:.2f}' + 'cm}' for width in widths) + '|'
    output = [r'\begingroup' + (r'\scriptsize' if count == 6 else r'\small') + r'\setlength{\tabcolsep}{6pt}', r'\begin{longtable}{' + spec + '}', r'\hline']
    output.append(' & '.join(r'\textbf{' + tex(c) + '}' for c in rows[0]) + r' \\ \hline\endhead')
    for row in rows[1:]:
        output.append(' & '.join(tex(c) for c in row) + r' \\ \hline')
    output += [r'\end{longtable}', r'\endgroup']
    return '\n'.join(output)


def write_latex(code, title, content):
    reasons = {'FD01': 'Factibilidad actualizada', 'FD02': 'Visión actualizada', 'FD03': 'Requisitos y comportamiento',
               'FD04': 'Arquitectura implementada', 'FD05': 'Informe y evidencias', 'FD06': 'Propuesta actualizada'}
    reason = reasons.get(code, title)
    version = [['Versión', 'Hecha por', 'Revisada por', 'Aprobada por', 'Fecha', 'Motivo'], [META.get('version', '1.0'), 'E. Laqui / R. Podesta', 'Pendiente', 'Pendiente', META['fecha'], reason]]
    cover = r'''\documentclass[12pt,a4paper]{article}
\usepackage{fontspec}
\IfFontExistsTF{Arial}{\setmainfont{Arial}}{\setmainfont{Liberation Sans}}
\usepackage[spanish,es-noquoting]{babel}
\usepackage[left=3cm,right=3cm,top=2.5cm,bottom=2.5cm,headheight=16pt]{geometry}
\usepackage{graphicx,array,longtable,setspace,fancyhdr,titlesec,xurl,float}
\usepackage[hidelinks,unicode]{hyperref}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\setstretch{1.12}
\setlength{\emergencystretch}{3em}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small Universidad Privada de Tacna}
\fancyhead[R]{\small CODE}
\fancyfoot[C]{\small\thepage}
\titleformat{\section}{\large\bfseries}{}{0pt}{}
\titleformat{\subsection}{\normalsize\bfseries}{}{0pt}{}
\titleformat{\subsubsection}{\normalsize\bfseries}{}{0pt}{}
\hypersetup{pdftitle={PROJECT — TITLE},pdfauthor={AUTHORS}}
\begin{document}
\begin{titlepage}\centering
\includegraphics[width=2.76cm,height=3.72cm,keepaspectratio]{imagenes/logo-upt.png}\par
\vspace{0.5cm}
{\fontsize{18}{22}\selectfont\bfseries UNIVERSIDAD PRIVADA DE TACNA\par}
\vspace{0.35cm}
{\fontsize{16}{20}\selectfont\bfseries FACULTAD DE INGENIERIA\par}
\vspace{0.35cm}
{\fontsize{16}{20}\selectfont\bfseries Escuela Profesional de Ingeniería de Sistemas\par}
\vspace{1.1cm}
{\fontsize{18}{22}\selectfont\bfseries Proyecto\\ PROJECT\par}
\vspace{0.8cm}
{\fontsize{16}{20}\selectfont Curso: COURSE\par}
\vspace{0.65cm}
{\fontsize{16}{20}\selectfont Docente: TEACHER\par}
\vspace{0.65cm}
{\fontsize{16}{20}\selectfont Integrantes:\par}
\vspace{0.25cm}
{\fontsize{14}{18}\selectfont STUDENT\par}
\vfill
{\fontsize{16}{20}\selectfont\bfseries Tacna — Perú\par YEAR\par}
\end{titlepage}
\setcounter{page}{1}
{\Large\bfseries PROJECT\par}
\vspace{0.6cm}
{\Large\bfseries TITLE\par}
\vspace{0.5cm}
Versión DOCVERSION\par
\vspace{1cm}
\textbf{CONTROL DE VERSIONES}
VERSIONTABLE
\vspace{0.4cm}
Documento académico basado en la versión implementada al DATE. La revisión y aprobación corresponde al docente del curso.
\clearpage
\renewcommand{\contentsname}{ÍNDICE GENERAL}
\setcounter{tocdepth}{2}
\makeatletter
\renewcommand*\l@section{\@dottedtocline{1}{0em}{0em}}
\renewcommand*\l@subsection{\@dottedtocline{2}{1em}{0em}}
\makeatother
{\small\setlength{\parskip}{0pt}\tableofcontents}
\clearpage
'''
    values = {'CODE': code, 'PROJECT': tex(META['proyecto']), 'TITLE': tex(title), 'COURSE': tex(META['curso']), 'TEACHER': tex(META['docente']), 'STUDENT': r'\par '.join(tex(name) for name in META['integrante'].splitlines()), 'AUTHORS': tex('; '.join(META.get('integrantes', [META['integrante']]))), 'YEAR': META['anio'], 'VERSIONTABLE': tex_table(version), 'DATE': META['fecha']}
    values['DOCVERSION'] = tex(META.get('version', '1.0'))
    for key, value in values.items():
        cover = cover.replace(key, value)
    output = [cover]
    for kind, value in content:
        if kind == 'heading':
            level, text = value
            command = ['section', 'subsection', 'subsubsection'][min(level, 3) - 1]
            output.append('\\' + command + '*{' + tex(text) + '}\n' + r'\addcontentsline{toc}{' + command + '}{' + tex(text) + '}')
        elif kind == 'table':
            output.append(tex_table(value))
        elif kind == 'image':
            caption, path = value
            output.append(r'\begin{figure}[H]\centering' + '\n' + r'\includegraphics[width=0.98\linewidth,height=0.55\textheight,keepaspectratio]{imagenes/' + path.name + '}\n' + r'\caption{' + tex(caption) + r'}\end{figure}')
        elif kind == 'bullet':
            output.append(r'\noindent\textbullet\enspace ' + tex(value) + r'\par')
        else:
            output.append(tex(value) + r'\par')
    output.append(r'\end{document}')
    (BASE / 'latex' / f'{code}.tex').write_text('\n\n'.join(output), encoding='utf-8')


def field(paragraph, instruction):
    node = OxmlElement('w:fldSimple')
    node.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}instr', instruction)
    paragraph._p.append(node)


def write_word(path, title, content):
    original = BASE / 'plantillas' / path.name
    original.parent.mkdir(exist_ok=True)
    if not original.exists():
        shutil.copy2(path, original)
    doc = Document(original)
    for name in ['Heading 1', 'Heading 2', 'Heading 3', 'Caption']:
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH).base_style = doc.styles['Normal']
    year = next(p for p in doc.paragraphs if '{Año}' in p.text)
    body = doc._element.body
    for node in list(body)[list(body).index(year._p) + 1:]:
        if not node.tag.endswith('sectPr'):
            body.remove(node)
    replacements = {'{Nombre de Proyecto}': META['proyecto'], '{Nombre de Asignatura}': META['curso'], '{Nombre de Docente}': META['docente'], '{Año}': META['anio']}
    for p in doc.paragraphs:
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        text = p.text
        if '{Apellidos' in text:
            text = META['integrante']
        for old, new in replacements.items():
            text = text.replace(old, new)
        if text != p.text:
            p.runs[0].text = text
            for run in p.runs[1:]:
                run.text = ''
    normal = doc.styles['Normal']
    normal.font.name = 'Arial'; normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12
    for level in range(1, 4):
        style = doc.styles[f'Heading {level}']
        style.font.name = 'Arial'; style.font.size = Pt(14 if level == 1 else 12)
        style.font.bold = True
    for section in doc.sections:
        section.header.paragraphs[0].text = 'Universidad Privada de Tacna\t' + path.name[:4]
        for run in section.header.paragraphs[0].runs:
            run.font.name = 'Arial'; run.font.size = Pt(9)
        footer = section.footer.paragraphs[0]; footer.text = ''; footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        field(footer, 'PAGE')
    doc.add_page_break()
    doc.add_paragraph(META['proyecto'], 'Title')
    doc.add_paragraph(title, 'Title')
    doc.add_paragraph('Versión ' + META.get('version', '1.0'))
    doc.add_paragraph('CONTROL DE VERSIONES')
    version = [['Versión', 'Hecha por', 'Revisada por', 'Aprobada por', 'Fecha', 'Motivo'], [META.get('version', '1.0'), 'E. L. Laqui Luyo', 'Pendiente', 'Pendiente', META['fecha'], 'Modelo compartido web y Power BI']]
    add_word_table(doc, version)
    doc.add_paragraph('Documento académico basado en la versión implementada. La revisión y aprobación corresponde al docente del curso.')
    doc.add_page_break()
    doc.add_paragraph('ÍNDICE GENERAL', 'Title')
    # Índice visible sin depender de que Word actualice campos al abrir el archivo.
    for kind, value in content:
        if kind == 'heading' and value[0] <= 2:
            p = doc.add_paragraph(value[1]); p.paragraph_format.left_indent = Cm(0.5 * (value[0] - 1)); p.paragraph_format.space_after = Pt(2)
    doc.add_page_break()
    for kind, value in content:
        if kind == 'heading':
            doc.add_paragraph(value[1], f'Heading {min(value[0], 3)}')
        elif kind == 'table':
            add_word_table(doc, value)
        elif kind == 'image':
            caption, image = value
            with Image.open(image) as picture:
                width = min(14, 13.5 * picture.width / picture.height)
            doc.add_picture(str(image), width=Cm(width))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            doc.add_paragraph(caption, 'Caption')
        else:
            doc.add_paragraph('• ' + value if kind == 'bullet' else value, 'Normal')
    doc.core_properties.title = META['proyecto'] + ' — ' + title
    doc.core_properties.author = 'Enzo Leonel Laqui Luyo'
    doc.save(path)
    assert '{Nombre de' not in '\n'.join(p.text for p in Document(path).paragraphs)


def add_word_table(doc, rows):
    table = doc.add_table(rows=0, cols=len(rows[0]))
    borders = OxmlElement('w:tblBorders')
    for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        border = OxmlElement('w:' + edge)
        border.set(qn('w:val'), 'single'); border.set(qn('w:sz'), '4')
        borders.append(border)
    table._tbl.tblPr.append(borders)
    for index, values in enumerate(rows):
        cells = table.add_row().cells
        for cell, value in zip(cells, values):
            cell.text = value
            for p in cell.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(10); run.bold = index == 0
        if index == 0:
            table.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))


def main():
    assert tex('A&B_1 50%') == r'A\&B\_1 50\%'
    assert blocks('# Título\nTexto\n- punto')[0] == ('heading', (1, 'Título'))
    (BASE / 'pdf').mkdir(exist_ok=True)
    for code, title in TITLES.items():
        source_name = {'FD01': 'Factibilidad', 'FD02': 'Vision', 'FD03': 'SRS', 'FD04': 'SAD',
                       'FD05': 'Informe_proyecto', 'FD06': 'Propuesta'}.get(code, code)
        source = (BASE / 'contenido' / f'{source_name}.md').read_text(encoding='utf-8')
        source = source.replace('{{MODELO_DATOS}}', (BASE / 'contenido/modelo_datos.md').read_text(encoding='utf-8'))
        source = source.replace('{{MODELO_RESUMEN}}', (BASE / 'contenido/resumen_modelo.md').read_text(encoding='utf-8'))
        if '{{REPORTES_WEB}}' in source:
            source = source.replace('{{REPORTES_WEB}}', (BASE / 'contenido/reportes_web.md').read_text(encoding='utf-8'))
        for marker, name in (('{{CORTE_ENTREGA}}', 'corte_entrega'), ('{{VERIFICACION_ENTREGA}}', 'verificacion_entrega')):
            if marker in source:
                source = source.replace(marker, (BASE / 'contenido' / (name + '.md')).read_text(encoding='utf-8'))
        content = blocks(source)
        saved_meta = dict(META)
        META.update(version='3.0', fecha=datetime.now().strftime('%d/%m/%Y'))
        write_latex(code, title, content)
        from generar_srs_sad import write_word as write_template_word
        write_template_word(next(ROOT.glob(f'{code}*.docx')), title, content)
        META.clear()
        META.update(saved_meta)
        for _ in range(2):
            run = subprocess.run(['xelatex'] + (['--disable-installer'] if os.name == 'nt' else []) + ['-interaction=nonstopmode', '-halt-on-error', '-output-directory=../pdf', f'{code}.tex'], cwd=BASE / 'latex', capture_output=True)
            if run.returncode:
                raise RuntimeError(run.stdout.decode('utf-8', errors='replace')[-3500:])
        print(f'{code}: Word, LaTeX y PDF generados.', flush=True)


if __name__ == '__main__':
    main()
