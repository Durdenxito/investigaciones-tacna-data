"""Genera seis formatos y dos anexos con portadas originales y PDF exportados de Word."""
from datetime import datetime
from pathlib import Path

import generar
from generar_srs_sad import write_word, export_pdf_with_word
from preparar_entrega import dictionary, code_captures, report_fragments

BASE = Path(__file__).resolve().parent
FORMATS = {'FD01':'Factibilidad', 'FD02':'Vision', 'FD03':'SRS', 'FD04':'SAD',
           'FD05':'Informe_proyecto', 'FD06':'Propuesta'}
ANNEXES = {'AN01':('Anexo_01','Anexo 01 - Diccionario de Datos','Anexo 01: Diccionario de Datos'),
           'AN02':('Anexo_02','Anexo 02 - Estandar de Programacion','Anexo 02: Estándar de Programación')}


def source_text(name):
    text=(BASE/'contenido'/(name+'.md')).read_text(encoding='utf-8')
    for marker, filename in (('{{CORTE_ENTREGA}}','corte_entrega'),('{{VERIFICACION_ENTREGA}}','verificacion_entrega')):
        if marker in text:
            text=text.replace(marker,(BASE/'contenido'/(filename+'.md')).read_text(encoding='utf-8'))
    assert '{{' not in text, 'Contenido sin resolver: '+name
    return text


def main():
    dictionary();code_captures();report_fragments()
    generar.META.update(version='3.0',fecha=datetime.now().strftime('%d/%m/%Y'))
    paths=[]
    for code, name in FORMATS.items():
        path=next(BASE.parent.glob(code+'*.docx'))
        content=generar.blocks(source_text(name))
        write_word(path,generar.TITLES[code],content)
        generar.write_latex(code,generar.TITLES[code],content)
        paths.append(path)
    template=next((BASE/'plantillas').glob('FD04*.docx'))
    for code,(name,stem,title) in ANNEXES.items():
        path=BASE/(stem+'.docx')
        content=generar.blocks(source_text(name))
        write_word(path,title,content,template_path=template,document_code=code)
        generar.write_latex(code,title,content)
        paths.append(path)
    export_pdf_with_word(paths)


if __name__=='__main__':
    main()
