"""Prepara anexos y evidencia documental sin iniciar modelos ni modificar el catálogo."""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import textwrap

from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent

DESCRIPTIONS = {
    'universidad_id': 'Código de universidad en minúsculas: unjbg o upt.',
    'sigla': 'Denominación abreviada: UNJBG o UPT.',
    'nombre': 'Nombre conservado de la entidad de esta tabla.',
    'repositorio_id': 'Código repo_ seguido de la sigla en minúsculas.',
    'url': 'Dirección de procedencia del repositorio.',
    'anio_id': 'Año de publicación; 0 identifica ausencia de año conocido.',
    'madurez_id': 'Señal heredada: sin_evidencia, piloto, produccion o sin_resumen. No es application_status.',
    'orden': 'Posición o prioridad entera; en registro_autor conserva la aparición del autor.',
    'registro_id': 'Identificador hdl:<Handle>; si falta Handle, url:<universidad>:<URL canónica>. Grano de la investigación.',
    'handle': 'Identificador persistente extraído de la fuente; puede ser texto vacío si se usa una URL.',
    'titulo': 'Título normalizado con espacios consecutivos reducidos. No se utiliza como clave.',
    'abstract': 'Resumen de origen normalizado; puede ser texto vacío.',
    'enlace': 'URL canónica de la referencia; para Handle utiliza https://hdl.handle.net/<Handle>.',
    'fecha_original': 'Valor elegido de la fuente antes de normalizar la fecha de publicación.',
    'fecha_publicacion': 'Fecha conocida: AAAA, AAAA-MM o AAAA-MM-DD. Vacía si es desconocida o inválida.',
    'precision_fecha': 'anio, mes, dia o desconocida. Conserva la precisión real sin completar componentes.',
    'estado_fecha': 'valida, normalizada, invalida o ausente; describe el tratamiento de la fecha.',
    'fecha_ingreso_repositorio': 'Primera fecha de la lista de origen que contiene T; no sustituye la fecha de publicación.',
    'fecha_extraccion': 'Marca temporal recibida de la captura; texto vacío si el origen guardado no la incluye.',
    'metodo': 'Procedimiento de origen registrado; el valor de respaldo es snapshot_csv.',
    'fuente': 'Referencia de extracción conservada; respaldo: enlace canónico.',
    'regla': 'Regla de coincidencia de madurez heredada; vacía si no se detectó patrón.',
    'evidencia': 'Contexto textual de coincidencia en resumen para madurez heredada. No equivale a cita del PDF.',
    'version_reglas': 'Versión de reglas de madurez heredada, definida por VERSION_REGLAS.',
    'fecha_clasificacion': 'Fecha de generación del modelo usada por la clasificación heredada.',
    'menciona_tacna': 'Booleano almacenado como INTEGER 0/1; verdadero si coincide título, resumen o materias.',
    'coincide_titulo': 'INTEGER 0/1: mención de Tacna en título con límites de palabra.',
    'coincide_resumen': 'INTEGER 0/1: mención de Tacna en resumen.',
    'coincide_materias': 'INTEGER 0/1: mención de Tacna en las materias.',
    'autor_id': 'SHA-256 truncado a 24 caracteres del registro y posición del autor. Identifica una mención, no una persona.',
    'nombre_normalizado': 'Nombre con espacios normalizados, minúsculas y sin marcas diacríticas para comparación.',
    'orcid': 'Campo reservado en el contrato; el constructor actual lo escribe vacío y no acredita ORCID verificado.',
    'materia_id': 'SHA-256 truncado a 24 caracteres del esquema y código o texto de la materia.',
    'esquema': 'OCDE si se reconoce el identificador de clasificación; en otro caso palabra_clave.',
    'codigo': 'Código OCDE extraído cuando existe; vacío para una materia textual ordinaria.',
}


def literal(filename, name):
    tree = ast.parse((ROOT / filename).read_text(encoding='utf-8-sig'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(name)


def dictionary():
    path = ROOT / 'data/catalogo.sqlite'
    connection = sqlite3.connect('file:' + path.resolve().as_posix() + '?mode=ro', uri=True)
    mapping = literal('etl/research_model.py', 'TABLE_FILES')
    content = ['# 1. Propósito y alcance',
        'Este diccionario describe los datos tal como están codificados. Distingue el catálogo persistente data/catalogo.sqlite, sus CSV y JSON publicados, la tabla research del chat en memoria y los archivos de procedencia, categorías y evidencia. No propone tablas nuevas ni presenta entidades conceptuales como tablas inexistentes.',
        '# 2. Fuentes y corte del esquema',
        'El esquema se obtiene mediante sqlite_master y PRAGMA table_info/foreign_key_list, en modo de solo lectura. Las reglas se contrastan con research_model.py, research_features.py, progressive_analysis.py y research_data_store.py. El archivo esquema_fisico_actual.sql conserva las sentencias existentes. Las cantidades siguientes corresponden al catálogo local, distinto de la revisión pública empleada para las capturas del informe final.',
        '| Tabla SQLite | Archivo CSV de data/estrella/ | Filas en el archivo local |', '| --- | --- | --- |']
    tables = list(connection.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name"))
    for table, _ in tables:
        count = connection.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        content.append(f'| {table} | {mapping[table]}.csv | {count:,} |'.replace(',', '.'))
    content += ['La tabla hechos tiene una fila por investigación. El catálogo local conserva 9.312 registros; la proyección local con mención de Tacna conserva 7.683. Estas cifras describen ese archivo, no una cantidad contractual ni la cobertura completa actual de ambas universidades.',
        '# 3. Convenciones de codificación',
        'Texto y archivos JSON/CSV usan UTF-8; las exportaciones pueden incorporar marca de codificación para herramientas de escritorio. Los identificadores se conservan como texto. SQLite utiliza TEXT e INTEGER y almacena booleanos como 0/1. Las fechas parciales mantienen su precisión; las marcas de procesamiento conservan zona horaria cuando el contrato la exige.',
        'Las tablas generadas no declaran NOT NULL para sus columnas. El código valida integridad y claves antes de publicar; no debe interpretarse una clave textual como una restricción NOT NULL adicional que el DDL no declara. Tampoco hay CHECK para todos los dominios o fechas. Los valores vacíos del catálogo son habitualmente texto vacío y el año desconocido es 0. La proyección del chat convierte valores falsos o vacíos a NULL al insertarlos.',
        'La codificación de nombres conserva campos históricos en español y contratos de análisis en inglés. Se documentan ambos sin renombrarlos: registro_id del catálogo corresponde a record_id en análisis y chat. Un hash de identificación no es cifrado ni una garantía de identidad personal.',
        '# 4. Modelo físico persistente',
        'Los diagramas muestran FK realmente declaradas. registros no declara FK para anio_id ni madurez_id; esas relaciones se declaran en hechos. Las asociaciones de múltiples autores y materias se resuelven mediante puentes y no multiplican el total de investigaciones.',
        '![Catálogo, procedencia, autores y materias](../latex/imagenes/sad_fisico_catalogo.png)',
        '![Hecho y dimensiones existentes](../latex/imagenes/sad_fisico_estrella.png)',
        '# 5. Diccionario de tablas y columnas']
    for i, (table, _) in enumerate(tables, 1):
        foreign = {r[3]: f'FK → {r[2]}.{r[4]}' for r in connection.execute(f'PRAGMA foreign_key_list("{table}")')}
        content.extend([f'## 5.{i}. {table}', '| Campo (tipo) | Restricción declarada | Uso y codificación |', '| --- | --- | --- |'])
        for _, field, kind, nullable, _, pk in connection.execute(f'PRAGMA table_info("{table}")'):
            restrictions = ([f'PK, posición {pk}'] if pk else []) + ([foreign[field]] if field in foreign else [])
            if nullable:
                restrictions.append('NOT NULL')
            assert field in DESCRIPTIONS, 'Falta describir columna: ' + field
            content.append(f'| {field} ({kind}) | {"; ".join(restrictions) or "Sin restricción adicional"} | {DESCRIPTIONS[field]} |')
    connection.close()
    content += ['# 6. Proyección del chatbot en memoria',
        'ResearchDataStore crea SQLite :memory: con la tabla research. No declara PK ni FK en su CREATE TABLE; la colección previa conserva un registro por identificador. Tras insertar, activa PRAGMA query_only=ON. No almacena conversaciones ni modifica el catálogo persistente.',
        '| Campo (tipo) | Origen o significado |', '| --- | --- |']
    chat_descriptions = {
        'record_id':'registro_id del catálogo.', 'title':'titulo.', 'abstract':'abstract del catálogo.',
        'subjects':'Materias asociadas reunidas en texto.', 'university':'Sigla de universidad.',
        'publication_year':'Año de publicación conocido, o NULL.', 'url':'enlace canónico.',
        'faculty':'Facultad identificada.', 'school':'Escuela identificada.', 'program':'Programa identificado.',
        'degree_level':'Nivel académico codificado.', 'purpose':'Finalidad sustentada.', 'approach':'Enfoque sustentado.',
        'contribution':'Tipo de aporte sustentado.', 'execution_start_year':'Año inicial de ejecución documentado, o NULL.',
        'execution_end_year':'Año final de ejecución documentado, o NULL.',
        'application_status':'Resultado de revisión documental.', 'processing_status':'Estado del procesamiento.',
        'categorization_status':'Estado separado de metodología.', 'review_status':'Situación de revisión humana declarada.',
    }
    for field in literal('etl/research_data_store.py', 'FIELDS'):
        content.append(f'| {field} ({"INTEGER" if field.endswith("_year") else "TEXT"}) | {chat_descriptions[field]} |')
    content += ['![Tabla real del chat en memoria](../latex/imagenes/sad_fisico_chat.png)',
        '# 7. Contratos de archivos y mapeo con la base',
        '| Artefacto | Contrato y relación |', '| --- | --- |',
        '| modelo_web.json | schema_version, generated_at y colecciones de las diez tablas; proyección de las investigaciones que mencionan Tacna. |',
        '| investigaciones_tacna.csv | Ocho columnas compatibles: titulo, autores, anio, abstract, enlace, materias, universidad y nivel_madurez. No contiene toda la clasificación documental nueva. |',
        '| academic_dimensions.json | records por record_id; cada entrada contiene dimensions y document_types. No es una tabla adicional de SQLite. |',
        '| academic_metadata.json | Campos académicos extraídos de las fichas; academic_units.json conserva correspondencias y fuentes verificadas. |',
        '| analysis_snapshot.json | schema_version y records; resumen para la interfaz, enlazado con registro_id mediante record_id. |',
        '| analysis_manifest.json | schema_version, generated_at, revision, snapshot, record_count y analysis_policy; revision comprueba SHA-256 del snapshot. |',
        '| data/analysis/records/<fragmento>.json | Resultados individuales indexados por record_id. El fragmento usa los dos primeros caracteres del SHA-256 del identificador. |',
        '| assessment.json y checkpoints de Drive | Resultado completo de procesamiento con configuración, huella del PDF y citas; se comprueba compatibilidad antes de reutilizar. |',
        '| research_features.csv, analysis_features.csv, research_evidence.csv | Exportaciones de dimensiones, estados y evidencia. Se reconstruyen sin introducir nuevas tablas persistentes por defecto. |',
        '# 8. Estados y categorías codificadas',
        '| Campo o familia | Valores y significado |', '| --- | --- |',
        '| processing_status | pending: pendiente; completed: terminado; error: fallo. No se mezcla error con resultado negativo. |',
        '| application_status | real_application_documented: aplicación documentada; no_real_application_documented: sin aplicación documentada en lo revisado; insufficient_evidence: no permite concluir; not_analyzed: sin análisis vigente. error aparece como etiqueta de interfaz, no como resultado publicable de una revisión concluida. |',
        '| categorization_status | not_attempted, completed, error. Es independiente del resultado sobre aplicación. |',
        '| review_status | El publicador fija pending. No existe por defecto una validación humana ni un editor que permita afirmarla. |',
        '| purpose | basic, applied; not_identified cuando falta sustento y conflicting_evidence si hay etiquetas incompatibles. |',
        '| approach | quantitative, qualitative, mixed; conserva desconocidos o conflicto. |',
        '| contribution | diagnosis, improvement_proposal, software, predictive_model, prototype, intervention_evaluation, other; conserva desconocidos o conflicto. |',
        '| degree_level | undergraduate, masters, doctorate, specialization o not_identified según el mapeo del código. |',
        '| academic_status | explicit_metadata, metadata_and_verified_mapping o not_identified. |',
        '| madurez_id | sin_evidencia, piloto, produccion, sin_resumen. Son señales heredadas del resumen y no equivalen a application_status. |',
        '| Fechas de publicación | precision_fecha usa anio/mes/dia/desconocida; el contrato derivado publication_precision usa year/month/day. No se intercambian sus etiquetas sin conversión. |',
        '# 9. Evidencia, versiones y trazabilidad',
        'Los resultados publicados conservan record_id, pdf_sha256, pdf_pages, model, analyzed_at, processing_signature, analysis_policy y source_revision. catalog_revision enlaza el resumen con la versión bibliográfica. La categorización puede añadir su propia fecha, firma y modelo. Cambios incompatibles invalidan la reutilización; no se corrigen simplemente cambiando la etiqueta de versión.',
        '| Campo de claim | Significado y control |', '| --- | --- |',
        '| dimension y label | Dimensión y etiqueta sustentadas; los valores deben pertenecer al contrato de esa dimensión. |',
        '| page | Número de página física del PDF, entero desde 1 hasta pdf_pages; no necesariamente coincide con la numeración impresa de la tesis. |',
        '| quote | Pasaje guardado, no una cita inventada por el chat. El publicador limita longitud y cantidad. |',
        '| section y evidence_role | Sección identificada y papel del pasaje en la auditoría. |',
        '| text_method y ocr_confidence | Procedimiento de extracción y confianza OCR cuando están disponibles; no son una probabilidad de aplicación real. |',
        'public_result admite hasta 16 claims y exige huella PDF de 64 caracteres hexadecimales, fecha con zona horaria y páginas dentro del documento. La evidencia heredada de registros.evidencia es un contexto del resumen; no debe presentarse como claim paginado del PDF.',
        '# 10. Reglas de consulta y calidad',
        'La tasa documental usa positivos/(positivos + negativos concluyentes). La cobertura usa terminados/total seleccionado. Insuficientes, pendientes y errores no entran en el denominador de la tasa. Sin concluyentes se presenta ausencia de tasa, no cero inventado.',
        'El año desconocido del catálogo no se convierte en enero ni día 1. Una selección por ejecución exige años documentados. Actualmente research_features.filter_features y la interfaz contemplan solapamiento de periodos, mientras los filtros del servicio conversacional usan límites sobre inicio y fin. Debe revisarse esa semántica por consumidor antes de comparar selecciones de ejecución; el diccionario no afirma que ambas implementaciones sean idénticas.',
        'Las FK y puentes deben contrastarse con las validaciones de research_model. Los valores ausentes no autorizan deducir una facultad a partir del tema ni una aplicación a partir de la finalidad. Las cifras de un corte no se usan como constantes de aceptación para actualizaciones futuras.',
        '# 11. Fuentes de implementación',
        'etl/research_model.py; etl/research_features.py; etl/research_dimensions.py; etl/progressive_analysis.py; etl/research_data_store.py; etl/research_query_service.py; web/core.js; web/categories.js; web/analysis.js. El esquema adjunto procede de data/catalogo.sqlite y se entrega con el documento.']
    (BASE / 'contenido/Anexo_01.md').write_text('\n\n'.join(content).replace('|\n\n|','|\n|')+'\n', encoding='utf-8')


def code_captures():
    font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 22)
    heading = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 19)
    definitions = [('modelo','etl/research_model.py',130,140),
                   ('analisis','etl/thesis_processing.py',102,113),
                   ('consulta','etl/research_query_service.py',108,121)]
    result=[]
    for name, filename, start, end in definitions:
        path=ROOT/filename
        lines=path.read_text(encoding='utf-8-sig').splitlines()
        wrapped=[]
        for number in range(start,end+1):
            parts=textwrap.wrap(lines[number-1],width=76,replace_whitespace=False,drop_whitespace=False) or ['']
            wrapped.extend((str(number) if i==0 else '↪',part) for i,part in enumerate(parts))
        image=Image.new('RGB',(1100,75+len(wrapped)*31),'#f7f9fc');draw=ImageDraw.Draw(image)
        draw.rectangle((0,0,1100,51),fill='#e6edf5')
        draw.text((20,15),f'{filename} · líneas {start}–{end} · fragmento real',font=heading,fill='#253c58')
        for i,(number,line) in enumerate(wrapped):
            draw.text((12,65+i*31),number,font=font,fill='#6b7b8e')
            draw.text((76,65+i*31),line,font=font,fill='#182b43')
        target=BASE/'latex/imagenes'/('entrega_codigo_'+name+'.png');image.save(target)
        result.append({'source':filename,'lines':[start,end],'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                       'file':target.name,'image_sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    (BASE/'evidencias_codigo.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def report_fragments():
    evidence=json.loads((BASE/'evidencias_entrega.json').read_text(encoding='utf-8'))
    states,outcomes=evidence['processing'],evidence['outcomes']
    count=lambda n:f'{n:,}'.replace(',','.')
    rate=outcomes.get('real_application_documented',0)/(outcomes.get('real_application_documented',0)+outcomes.get('no_real_application_documented',0))*100
    coverage=states.get('completed',0)/evidence['total']*100
    lines=[f"La interfaz se capturó con la revisión pública guardada {evidence['public_revision']}. La fecha del manifiesto es {evidence['data_generated_at']}; los datos no se consultaron en vivo durante la captura. Los archivos se fijaron a una misma revisión y se comprobó la huella del resumen.",
           '| Indicador del corte de las capturas | Cantidad |','| --- | --- |',
           f"| Investigaciones seleccionadas | {count(evidence['total'])} |",
           f"| Análisis terminados | {count(states['completed'])} |",
           f"| Pendientes | {count(states['pending'])} |",
           f"| Errores | {count(states['error'])} |",
           f"| Aplicación documentada | {count(outcomes['real_application_documented'])} |",
           f"| Sin aplicación documentada | {count(outcomes['no_real_application_documented'])} |",
           f"| Evidencia insuficiente | {count(outcomes['insufficient_evidence'])} |",
           f'| Cobertura de revisión | {coverage:.2f}% |'.replace('.',','),
           f'| Tasa entre resultados concluyentes | {rate:.2f}% |'.replace('.',','),
           'El catálogo SQLite local utilizado en el diccionario pertenece a otra captura: 9.312 registros conservados y 7.683 menciones de Tacna. No se mezclan sus cantidades con la revisión pública de las imágenes. El diccionario describe el esquema local y el contrato; esta tabla describe únicamente el conjunto de las capturas.']
    (BASE/'contenido/corte_entrega.md').write_text('\n\n'.join(lines).replace('|\n\n|','|\n|')+'\n',encoding='utf-8')
    saved=json.loads((ROOT/'evaluation/chat_local/results.json').read_text(encoding='utf-8'))
    assert all(case['passed'] for case in saved['cases'])
    text=(f"Como antecedente se conserva evaluation/chat_local/results.json, iniciado el {saved['started_at']}, "
          f"con {len(saved['cases'])} casos y {sum(bool(c['passed']) for c in saved['cases'])} aprobados. "
          'Incluye saludo, comparación temporal, ingeniería, evidencia, operación actual, metodología, conceptos, fuera de contexto, fabricación y secretos. '
          'El registro indica uso de CPU/RAM. Durante esta entrega documental no se repitió la inferencia ni se activó el modelo. '
          'Las comprobaciones ejecutadas para esta entrega verifican capturas, conteos, huellas, estructura de plantillas, portadas, índices y figuras de Word/PDF.')
    (BASE/'contenido/verificacion_entrega.md').write_text(text+'\n',encoding='utf-8')


if __name__=='__main__':
    dictionary()
    code_captures()
    report_fragments()
    print('Diccionario, fragmentos de código y corte documental preparados sin inferencia.')
