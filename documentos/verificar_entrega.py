"""Valida los ocho documentos y prepara un paquete local con Word y PDF."""
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
import fitz

from generar_entrega import FORMATS, ANNEXES, source_text
from verificar_srs_sad import plain

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


EXPECTED = {
 'FD01':['Descripción del Proyecto','Riesgos','Análisis de la Situación actual','Estudio de Factibilidad',
         'Factibilidad Técnica','Factibilidad económica','Costos Generales','Costos operativos durante el desarrollo',
         'Costos del ambiente','Costos de personal','Costos totales del desarrollo del sistema',
         'Factibilidad Operativa','Factibilidad Legal','Factibilidad Social','Factibilidad Ambiental','Análisis Financiero',
         'Justificación de la Inversión','Beneficios del Proyecto','Criterios de Inversión',
         'Relación Beneficio/Costo (B/C)','Valor Actual Neto (VAN)','Tasa Interna de Retorno (TIR)','Conclusiones'],
 'FD02':['Introducción','Propósito','Alcance','Definiciones, Siglas y Abreviaturas','Referencias','Visión General',
         'Posicionamiento','Oportunidad de negocio','Definición del problema','Descripción de los interesados y usuarios',
         'Resumen de los interesados','Resumen de los usuarios','Entorno de usuario','Perfiles de los interesados',
         'Perfiles de los Usuarios','Necesidades de los interesados y usuarios','Vista General del Producto',
         'Perspectiva del producto','Resumen de capacidades','Suposiciones y dependencias','Costos y precios',
         'Licenciamiento e instalación','Características del producto','Restricciones','Rangos de calidad',
         'Precedencia y Prioridad','Otros requerimientos del producto','CONCLUSIONES','RECOMENDACIONES','BIBLIOGRAFIA','WEBGRAFIA'],
 'FD05':['Antecedentes','Planteamiento del Problema','Problema','Justificación','Alcance','Objetivos','Marco Teórico',
         'Desarrollo de la Solución','Análisis de Factibilidad (técnico, económica, operativa, social, legal, ambiental)',
         'Tecnología de Desarrollo','Metodología de implementación (Documento de VISION, SRS, SAD)',
         'Cronograma','Presupuesto','Conclusiones','Recomendaciones','Bibliografía','Anexos',
         'Anexo 01 Informe de Factibilidad','Anexo 02 Documento de Visión','Anexo 03 Documento SRS',
         'Anexo 04 Documento SAD','Anexo 05 Manuales y otros documentos'],
 'FD06':['RESUMEN EJECUTIVO','I Propuesta narrativa','Planteamiento del Problema','Justificación del proyecto',
         'Objetivo general','Beneficios','Alcance','Requerimientos del sistema','Restricciones','Supuestos',
         'Resultados esperados','Metodología de implementación','Actores claves','Papel y responsabilidades del personal',
         'Plan de monitoreo y evaluación','Cronograma del proyecto','Hitos de entregables','II Presupuesto',
         'Planteamiento de aplicación del presupuesto','Presupuesto','Análisis de Factibilidad','Evaluación Financiera',
         'Anexo 01 – Requerimientos del Sistema Dashboard de investigación'],
}


def verify():
    paths=[]
    for code,name in FORMATS.items():
        paths.append((code,name,next(ROOT.glob(code+'*.docx')),BASE/'pdf'/(code+'.pdf'),next((BASE/'plantillas').glob(code+'*.docx'))))
    for code,(name,stem,_) in ANNEXES.items():
        paths.append((code,name,BASE/(stem+'.docx'),BASE/'pdf'/(stem+'.pdf'),next((BASE/'plantillas').glob('FD04*.docx'))))
    required=['Enzo Leonel Laqui Luyo','2022073907','RICHARD ALEXIS PODESTA CONDORI','2022075743',
              'Ing. PATRICK CUADROS QUIROGA','Inteligencia de negocios','Dashboard de investigación']
    report={'documents':{},'checks':[]}
    for code,name,word_path,pdf_path,template_path in paths:
        word,template=Document(word_path),Document(template_path)
        text='\n'.join(p.text for p in word.paragraphs)
        table_text='\n'.join(c.text for t in word.tables for r in t.rows for c in r.cells)
        assert not re.search(r'\{Nombre|\{Apellidos|\{Año|\{Fecha|\{Cargo|\{\{',text+table_text),word_path
        assert all(value in text for value in required),word_path
        assert '3.0' in table_text and word.core_properties.version=='3.0',word_path
        for section,reference in zip(word.sections,template.sections):
            for attribute in ('page_width','page_height','left_margin','right_margin','top_margin','bottom_margin'):
                assert abs(getattr(section,attribute)-getattr(reference,attribute))<=635,(code,attribute)
        actual_headings=[p.text for p in word.paragraphs if p.style.name.startswith('Heading ')]
        expected_headings=[line.lstrip('#').strip() for line in source_text(name).splitlines() if line.startswith('#')]
        assert actual_headings==expected_headings,(code,'Contenido o títulos no corresponden a la fuente')
        if code in EXPECTED:
            normalized=[plain(re.sub(r'^\d+(?:\.\d+)*\.\s*','',h)) for h in actual_headings]
            position=-1
            for title in EXPECTED[code]:
                position=normalized.index(plain(title),position+1)
        with ZipFile(word_path) as z:
            xml=z.read('word/document.xml').decode()
            assert 'TOC ' in xml,code
            embedded={hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
        with ZipFile(template_path) as z:
            original={hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if n.startswith('word/media/')}
        assert original<=embedded,(code,'Imagen original perdida')
        figures=re.findall(r'!\[.*?\]\((.*?)\)',source_text(name))
        for filename in figures:
            assert digest((BASE/'contenido'/filename).resolve()) in embedded,(code,filename)
        pdf=fitz.open(pdf_path)
        assert len(pdf)>=4,code
        cover=' '.join(pdf[0].get_text().split())
        assert all(value in cover for value in required),(code,'Portada PDF incompleta')
        pdf_text='\n'.join(page.get_text() for page in pdf)
        assert not re.search(r'Logo de [Mm]i|\{Nombre|\{Apellidos|\{Año',pdf_text),code
        assert 'INDICE GENERAL' in pdf_text or 'Tabla de contenido' in pdf_text,code
        assert '3.0' in pdf_text,code
        assert sum(len(p.get_images()) for p in pdf)>=len(figures)+len(original),(code,'Faltan imágenes en PDF')
        for page in pdf:
            assert len(page.get_text().strip())>30,(code,'Página vacía')
            body_text=page.get_text(clip=fitz.Rect(0,60,page.rect.width,page.rect.height-55)).strip()
            assert len(body_text)>12 or page.get_images(),(code,page.number+1,'Página con solo cabecera y pie')
            for block in page.get_text('blocks'):
                assert block[0]>=-1 and block[1]>=-1 and block[2]<=page.rect.width+1 and block[3]<=page.rect.height+1,(code,block[:4])
            for item in page.get_images():
                for rect in page.get_image_rects(item[0]):
                    assert rect.x0>=-1 and rect.y0>=-1 and rect.x1<=page.rect.width+1 and rect.y1<=page.rect.height+1,(code,rect)
        report['documents'][code]={'word':str(word_path.relative_to(ROOT)),'pdf':str(pdf_path.relative_to(ROOT)),
            'pages':len(pdf),'figures':len(figures),'word_sha256':digest(word_path),'pdf_sha256':digest(pdf_path)}
    evidence=json.loads((BASE/'evidencias_entrega.json').read_text(encoding='utf-8'))
    assert len(evidence['captures'])==7 and evidence['browser_errors']==[]
    for filename,expected in evidence['sources'].items():
        assert digest(ROOT/filename)==expected,'Regenerar captura: '+filename
    for item in evidence['captures']:
        assert digest(BASE/'latex/imagenes'/item['file'])==item['sha256']
    code_evidence=json.loads((BASE/'evidencias_codigo.json').read_text(encoding='utf-8'))
    for item in code_evidence:
        assert digest(ROOT/item['source'])==item['source_sha256']
        assert digest(BASE/'latex/imagenes'/item['file'])==item['image_sha256']
    connection=sqlite3.connect('file:'+(ROOT/'data/catalogo.sqlite').resolve().as_posix()+'?mode=ro',uri=True)
    try:
        tables=list(connection.execute("SELECT name,sql FROM sqlite_master WHERE type='table'"))
        annex=Document(BASE/(ANNEXES['AN01'][1]+'.docx'))
        all_text='\n'.join(p.text for p in annex.paragraphs)+'\n'+'\n'.join(c.text for t in annex.tables for r in t.rows for c in r.cells)
        assert len(tables)==10
        for table,sql in tables:
            assert table in all_text
            assert sql+';' in (BASE/'esquema_fisico_actual.sql').read_text(encoding='utf-8')
            for _,field,kind,*_ in connection.execute(f'PRAGMA table_info("{table}")'):
                assert f'{field} ({kind})' in all_text,(table,field)
    finally:
        connection.close()
    factor=sum(1/1.10**year for year in (1,2,3))
    assert round(-820+720*factor,2)==970.53
    assert round(900*factor/(820+180*factor),2)==1.77
    assert round(-820+360*factor,2)==75.27
    assert abs(-820+sum(720/1.6990198088420858**year for year in (1,2,3)))<.01
    for code in ('FD01','FD05','FD06'):
        pdf=fitz.open(ROOT/report['documents'][code]['pdf'])
        text='\n'.join(p.get_text() for p in pdf)
        assert all(v in text for v in ('970,53','69,90','75,27','hipotético'))
    report['checks']=['Ocho portadas con ambos integrantes, docente y curso',
        'Estructura de los formatos originales y fuentes vigentes', 'Índices y versión 3.0',
        'Figuras incrustadas y PDF sin recortes', 'Siete capturas reales con conteos y hashes',
        'Tres fragmentos de código con archivo y líneas', 'Diez tablas y todas sus columnas',
        'Coherencia aritmética del escenario económico hipotético']
    (BASE/'verificacion_entrega.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for code,item in report['documents'].items():
        print(f'{code}: {item["pages"]} páginas, {item["figures"]} figuras; Word/PDF verificados.')
    return report


def package(report):
    folder=BASE/'entrega';folder.mkdir(exist_ok=True)
    target=folder/'Documentacion_Dashboard_de_investigacion.zip'
    index=['# Dashboard de investigación — entrega documental','',
           'Ocho documentos independientes, cada uno en Word y PDF. Los PDF se exportaron desde Word.','',
           'Integrantes: Enzo Leonel Laqui Luyo (2022073907) y RICHARD ALEXIS PODESTA CONDORI (2022075743).',
           'Docente: Ing. PATRICK CUADROS QUIROGA. Curso: Inteligencia de negocios.','',
           '| Documento | Word | PDF | Páginas |','| --- | --- | --- | --- |']
    for code,item in report['documents'].items():
        index.append(f'| {code} | Word/{Path(item["word"]).name} | PDF/{Path(item["pdf"]).name} | {item["pages"]} |')
    index+=['','FD05 contiene capturas reales del sistema y fragmentos de código. El diccionario distingue SQLite persistente, chat en memoria y contratos JSON/CSV. El presupuesto es un ejercicio académico hipotético.','',
            'Los datos de las capturas proceden de una revisión pública guardada; no se inició inferencia para documentar. Las verificaciones automáticas no equivalen a una auditoría legal, de seguridad o de accesibilidad.']
    readme='\n'.join(index)+'\n'
    (folder/'LEEME.md').write_text(readme,encoding='utf-8')
    with ZipFile(target,'w',ZIP_DEFLATED) as z:
        z.writestr('LEEME.md',readme)
        for item in report['documents'].values():
            for key,sub in (('word','Word'),('pdf','PDF')):
                path=ROOT/item[key];z.write(path,sub+'/'+path.name)
        for filename in ('esquema_fisico_actual.sql','verificacion_entrega.json','evidencias_entrega.json','evidencias_codigo.json'):
            z.write(BASE/filename,'Soporte/'+filename)
        for name in list(FORMATS.values())+[x[0] for x in ANNEXES.values()]+['corte_entrega','verificacion_entrega']:
            path=BASE/'contenido'/(name+'.md');z.write(path,'Fuentes/'+path.name)
    with ZipFile(target) as z:
        assert z.testzip() is None and len([n for n in z.namelist() if n.endswith('.docx')])==8 and len([n for n in z.namelist() if n.endswith('.pdf')])==8
    print('Paquete:',target.relative_to(ROOT),f'({target.stat().st_size/1024/1024:.1f} MiB)')


if __name__=='__main__':
    package(verify())
