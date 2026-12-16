# 1. Propósito y alcance

Este diccionario describe los datos tal como están codificados. Distingue el catálogo persistente data/catalogo.sqlite, sus CSV y JSON publicados, la tabla research del chat en memoria y los archivos de procedencia, categorías y evidencia. No propone tablas nuevas ni presenta entidades conceptuales como tablas inexistentes.

# 2. Fuentes y corte del esquema

El esquema se obtiene mediante sqlite_master y PRAGMA table_info/foreign_key_list, en modo de solo lectura. Las reglas se contrastan con research_model.py, research_features.py, progressive_analysis.py y research_data_store.py. El archivo esquema_fisico_actual.sql conserva las sentencias existentes. Las cantidades siguientes corresponden al catálogo local, distinto de la revisión pública empleada para las capturas del informe final.

| Tabla SQLite | Archivo CSV de data/estrella/ | Filas en el archivo local |
| --- | --- | --- |
| anios | dim_anio.csv | 24 |
| autores | dim_autor.csv | 10.100 |
| hechos | fact_registro.csv | 9.312 |
| madurez | dim_madurez.csv | 4 |
| materias | dim_materia.csv | 15.504 |
| registro_autor | puente_registro_autor.csv | 10.100 |
| registro_materia | puente_registro_materia.csv | 44.485 |
| registros | dim_registro.csv | 9.312 |
| repositorios | repositorio.csv | 2 |
| universidades | dim_universidad.csv | 2 |

La tabla hechos tiene una fila por investigación. El catálogo local conserva 9.312 registros; la proyección local con mención de Tacna conserva 7.683. Estas cifras describen ese archivo, no una cantidad contractual ni la cobertura completa actual de ambas universidades.

# 3. Convenciones de codificación

Texto y archivos JSON/CSV usan UTF-8; las exportaciones pueden incorporar marca de codificación para herramientas de escritorio. Los identificadores se conservan como texto. SQLite utiliza TEXT e INTEGER y almacena booleanos como 0/1. Las fechas parciales mantienen su precisión; las marcas de procesamiento conservan zona horaria cuando el contrato la exige.

Las tablas generadas no declaran NOT NULL para sus columnas. El código valida integridad y claves antes de publicar; no debe interpretarse una clave textual como una restricción NOT NULL adicional que el DDL no declara. Tampoco hay CHECK para todos los dominios o fechas. Los valores vacíos del catálogo son habitualmente texto vacío y el año desconocido es 0. La proyección del chat convierte valores falsos o vacíos a NULL al insertarlos.

La codificación de nombres conserva campos históricos en español y contratos de análisis en inglés. Se documentan ambos sin renombrarlos: registro_id del catálogo corresponde a record_id en análisis y chat. Un hash de identificación no es cifrado ni una garantía de identidad personal.

# 4. Modelo físico persistente

Los diagramas muestran FK realmente declaradas. registros no declara FK para anio_id ni madurez_id; esas relaciones se declaran en hechos. Las asociaciones de múltiples autores y materias se resuelven mediante puentes y no multiplican el total de investigaciones.

![Catálogo, procedencia, autores y materias](../latex/imagenes/sad_fisico_catalogo.png)

![Hecho y dimensiones existentes](../latex/imagenes/sad_fisico_estrella.png)

# 5. Diccionario de tablas y columnas

## 5.1. anios

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| anio_id (INTEGER) | PK, posición 1 | Año de publicación; 0 identifica ausencia de año conocido. |
| nombre (TEXT) | Sin restricción adicional | Nombre conservado de la entidad de esta tabla. |

## 5.2. autores

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| autor_id (TEXT) | PK, posición 1 | SHA-256 truncado a 24 caracteres del registro y posición del autor. Identifica una mención, no una persona. |
| nombre (TEXT) | Sin restricción adicional | Nombre conservado de la entidad de esta tabla. |
| nombre_normalizado (TEXT) | Sin restricción adicional | Nombre con espacios normalizados, minúsculas y sin marcas diacríticas para comparación. |
| orcid (TEXT) | Sin restricción adicional | Campo reservado en el contrato; el constructor actual lo escribe vacío y no acredita ORCID verificado. |

## 5.3. hechos

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| registro_id (TEXT) | PK, posición 1; FK → registros.registro_id | Identificador hdl:<Handle>; si falta Handle, url:<universidad>:<URL canónica>. Grano de la investigación. |
| universidad_id (TEXT) | FK → universidades.universidad_id | Código de universidad en minúsculas: unjbg o upt. |
| anio_id (INTEGER) | FK → anios.anio_id | Año de publicación; 0 identifica ausencia de año conocido. |
| madurez_id (TEXT) | FK → madurez.madurez_id | Señal heredada: sin_evidencia, piloto, produccion o sin_resumen. No es application_status. |
| menciona_tacna (INTEGER) | Sin restricción adicional | Booleano almacenado como INTEGER 0/1; verdadero si coincide título, resumen o materias. |
| coincide_titulo (INTEGER) | Sin restricción adicional | INTEGER 0/1: mención de Tacna en título con límites de palabra. |
| coincide_resumen (INTEGER) | Sin restricción adicional | INTEGER 0/1: mención de Tacna en resumen. |
| coincide_materias (INTEGER) | Sin restricción adicional | INTEGER 0/1: mención de Tacna en las materias. |

## 5.4. madurez

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| madurez_id (TEXT) | PK, posición 1 | Señal heredada: sin_evidencia, piloto, produccion o sin_resumen. No es application_status. |
| nombre (TEXT) | Sin restricción adicional | Nombre conservado de la entidad de esta tabla. |
| orden (INTEGER) | Sin restricción adicional | Posición o prioridad entera; en registro_autor conserva la aparición del autor. |

## 5.5. materias

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| materia_id (TEXT) | PK, posición 1 | SHA-256 truncado a 24 caracteres del esquema y código o texto de la materia. |
| nombre (TEXT) | Sin restricción adicional | Nombre conservado de la entidad de esta tabla. |
| esquema (TEXT) | Sin restricción adicional | OCDE si se reconoce el identificador de clasificación; en otro caso palabra_clave. |
| codigo (TEXT) | Sin restricción adicional | Código OCDE extraído cuando existe; vacío para una materia textual ordinaria. |

## 5.6. registro_autor

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| registro_id (TEXT) | PK, posición 1; FK → registros.registro_id | Identificador hdl:<Handle>; si falta Handle, url:<universidad>:<URL canónica>. Grano de la investigación. |
| autor_id (TEXT) | PK, posición 2; FK → autores.autor_id | SHA-256 truncado a 24 caracteres del registro y posición del autor. Identifica una mención, no una persona. |
| orden (INTEGER) | Sin restricción adicional | Posición o prioridad entera; en registro_autor conserva la aparición del autor. |

## 5.7. registro_materia

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| registro_id (TEXT) | PK, posición 1; FK → registros.registro_id | Identificador hdl:<Handle>; si falta Handle, url:<universidad>:<URL canónica>. Grano de la investigación. |
| materia_id (TEXT) | PK, posición 2; FK → materias.materia_id | SHA-256 truncado a 24 caracteres del esquema y código o texto de la materia. |

## 5.8. registros

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| registro_id (TEXT) | PK, posición 1 | Identificador hdl:<Handle>; si falta Handle, url:<universidad>:<URL canónica>. Grano de la investigación. |
| handle (TEXT) | Sin restricción adicional | Identificador persistente extraído de la fuente; puede ser texto vacío si se usa una URL. |
| repositorio_id (TEXT) | FK → repositorios.repositorio_id | Código repo_ seguido de la sigla en minúsculas. |
| titulo (TEXT) | Sin restricción adicional | Título normalizado con espacios consecutivos reducidos. No se utiliza como clave. |
| abstract (TEXT) | Sin restricción adicional | Resumen de origen normalizado; puede ser texto vacío. |
| enlace (TEXT) | Sin restricción adicional | URL canónica de la referencia; para Handle utiliza https://hdl.handle.net/<Handle>. |
| fecha_original (TEXT) | Sin restricción adicional | Valor elegido de la fuente antes de normalizar la fecha de publicación. |
| fecha_publicacion (TEXT) | Sin restricción adicional | Fecha conocida: AAAA, AAAA-MM o AAAA-MM-DD. Vacía si es desconocida o inválida. |
| anio_id (INTEGER) | Sin restricción adicional | Año de publicación; 0 identifica ausencia de año conocido. |
| precision_fecha (TEXT) | Sin restricción adicional | anio, mes, dia o desconocida. Conserva la precisión real sin completar componentes. |
| estado_fecha (TEXT) | Sin restricción adicional | valida, normalizada, invalida o ausente; describe el tratamiento de la fecha. |
| fecha_ingreso_repositorio (TEXT) | Sin restricción adicional | Primera fecha de la lista de origen que contiene T; no sustituye la fecha de publicación. |
| fecha_extraccion (TEXT) | Sin restricción adicional | Marca temporal recibida de la captura; texto vacío si el origen guardado no la incluye. |
| metodo (TEXT) | Sin restricción adicional | Procedimiento de origen registrado; el valor de respaldo es snapshot_csv. |
| fuente (TEXT) | Sin restricción adicional | Referencia de extracción conservada; respaldo: enlace canónico. |
| madurez_id (TEXT) | Sin restricción adicional | Señal heredada: sin_evidencia, piloto, produccion o sin_resumen. No es application_status. |
| regla (TEXT) | Sin restricción adicional | Regla de coincidencia de madurez heredada; vacía si no se detectó patrón. |
| evidencia (TEXT) | Sin restricción adicional | Contexto textual de coincidencia en resumen para madurez heredada. No equivale a cita del PDF. |
| version_reglas (TEXT) | Sin restricción adicional | Versión de reglas de madurez heredada, definida por VERSION_REGLAS. |
| fecha_clasificacion (TEXT) | Sin restricción adicional | Fecha de generación del modelo usada por la clasificación heredada. |

## 5.9. repositorios

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| repositorio_id (TEXT) | PK, posición 1 | Código repo_ seguido de la sigla en minúsculas. |
| universidad_id (TEXT) | FK → universidades.universidad_id | Código de universidad en minúsculas: unjbg o upt. |
| url (TEXT) | Sin restricción adicional | Dirección de procedencia del repositorio. |

## 5.10. universidades

| Campo (tipo) | Restricción declarada | Uso y codificación |
| --- | --- | --- |
| universidad_id (TEXT) | PK, posición 1 | Código de universidad en minúsculas: unjbg o upt. |
| sigla (TEXT) | Sin restricción adicional | Denominación abreviada: UNJBG o UPT. |
| nombre (TEXT) | Sin restricción adicional | Nombre conservado de la entidad de esta tabla. |

# 6. Proyección del chatbot en memoria

ResearchDataStore crea SQLite :memory: con la tabla research. No declara PK ni FK en su CREATE TABLE; la colección previa conserva un registro por identificador. Tras insertar, activa PRAGMA query_only=ON. No almacena conversaciones ni modifica el catálogo persistente.

| Campo (tipo) | Origen o significado |
| --- | --- |
| record_id (TEXT) | registro_id del catálogo. |
| title (TEXT) | titulo. |
| abstract (TEXT) | abstract del catálogo. |
| subjects (TEXT) | Materias asociadas reunidas en texto. |
| university (TEXT) | Sigla de universidad. |
| publication_year (INTEGER) | Año de publicación conocido, o NULL. |
| url (TEXT) | enlace canónico. |
| faculty (TEXT) | Facultad identificada. |
| school (TEXT) | Escuela identificada. |
| program (TEXT) | Programa identificado. |
| degree_level (TEXT) | Nivel académico codificado. |
| purpose (TEXT) | Finalidad sustentada. |
| approach (TEXT) | Enfoque sustentado. |
| contribution (TEXT) | Tipo de aporte sustentado. |
| execution_start_year (INTEGER) | Año inicial de ejecución documentado, o NULL. |
| execution_end_year (INTEGER) | Año final de ejecución documentado, o NULL. |
| application_status (TEXT) | Resultado de revisión documental. |
| processing_status (TEXT) | Estado del procesamiento. |
| categorization_status (TEXT) | Estado separado de metodología. |
| review_status (TEXT) | Situación de revisión humana declarada. |

![Tabla real del chat en memoria](../latex/imagenes/sad_fisico_chat.png)

# 7. Contratos de archivos y mapeo con la base

| Artefacto | Contrato y relación |
| --- | --- |
| modelo_web.json | schema_version, generated_at y colecciones de las diez tablas; proyección de las investigaciones que mencionan Tacna. |
| investigaciones_tacna.csv | Ocho columnas compatibles: titulo, autores, anio, abstract, enlace, materias, universidad y nivel_madurez. No contiene toda la clasificación documental nueva. |
| academic_dimensions.json | records por record_id; cada entrada contiene dimensions y document_types. No es una tabla adicional de SQLite. |
| academic_metadata.json | Campos académicos extraídos de las fichas; academic_units.json conserva correspondencias y fuentes verificadas. |
| analysis_snapshot.json | schema_version y records; resumen para la interfaz, enlazado con registro_id mediante record_id. |
| analysis_manifest.json | schema_version, generated_at, revision, snapshot, record_count y analysis_policy; revision comprueba SHA-256 del snapshot. |
| data/analysis/records/<fragmento>.json | Resultados individuales indexados por record_id. El fragmento usa los dos primeros caracteres del SHA-256 del identificador. |
| assessment.json y checkpoints de Drive | Resultado completo de procesamiento con configuración, huella del PDF y citas; se comprueba compatibilidad antes de reutilizar. |
| research_features.csv, analysis_features.csv, research_evidence.csv | Exportaciones de dimensiones, estados y evidencia. Se reconstruyen sin introducir nuevas tablas persistentes por defecto. |

# 8. Estados y categorías codificadas

| Campo o familia | Valores y significado |
| --- | --- |
| processing_status | pending: pendiente; completed: terminado; error: fallo. No se mezcla error con resultado negativo. |
| application_status | real_application_documented: aplicación documentada; no_real_application_documented: sin aplicación documentada en lo revisado; insufficient_evidence: no permite concluir; not_analyzed: sin análisis vigente. error aparece como etiqueta de interfaz, no como resultado publicable de una revisión concluida. |
| categorization_status | not_attempted, completed, error. Es independiente del resultado sobre aplicación. |
| review_status | El publicador fija pending. No existe por defecto una validación humana ni un editor que permita afirmarla. |
| purpose | basic, applied; not_identified cuando falta sustento y conflicting_evidence si hay etiquetas incompatibles. |
| approach | quantitative, qualitative, mixed; conserva desconocidos o conflicto. |
| contribution | diagnosis, improvement_proposal, software, predictive_model, prototype, intervention_evaluation, other; conserva desconocidos o conflicto. |
| degree_level | undergraduate, masters, doctorate, specialization o not_identified según el mapeo del código. |
| academic_status | explicit_metadata, metadata_and_verified_mapping o not_identified. |
| madurez_id | sin_evidencia, piloto, produccion, sin_resumen. Son señales heredadas del resumen y no equivalen a application_status. |
| Fechas de publicación | precision_fecha usa anio/mes/dia/desconocida; el contrato derivado publication_precision usa year/month/day. No se intercambian sus etiquetas sin conversión. |

# 9. Evidencia, versiones y trazabilidad

Los resultados publicados conservan record_id, pdf_sha256, pdf_pages, model, analyzed_at, processing_signature, analysis_policy y source_revision. catalog_revision enlaza el resumen con la versión bibliográfica. La categorización puede añadir su propia fecha, firma y modelo. Cambios incompatibles invalidan la reutilización; no se corrigen simplemente cambiando la etiqueta de versión.

| Campo de claim | Significado y control |
| --- | --- |
| dimension y label | Dimensión y etiqueta sustentadas; los valores deben pertenecer al contrato de esa dimensión. |
| page | Número de página física del PDF, entero desde 1 hasta pdf_pages; no necesariamente coincide con la numeración impresa de la tesis. |
| quote | Pasaje guardado, no una cita inventada por el chat. El publicador limita longitud y cantidad. |
| section y evidence_role | Sección identificada y papel del pasaje en la auditoría. |
| text_method y ocr_confidence | Procedimiento de extracción y confianza OCR cuando están disponibles; no son una probabilidad de aplicación real. |

public_result admite hasta 16 claims y exige huella PDF de 64 caracteres hexadecimales, fecha con zona horaria y páginas dentro del documento. La evidencia heredada de registros.evidencia es un contexto del resumen; no debe presentarse como claim paginado del PDF.

# 10. Reglas de consulta y calidad

La tasa documental usa positivos/(positivos + negativos concluyentes). La cobertura usa terminados/total seleccionado. Insuficientes, pendientes y errores no entran en el denominador de la tasa. Sin concluyentes se presenta ausencia de tasa, no cero inventado.

El año desconocido del catálogo no se convierte en enero ni día 1. Una selección por ejecución exige años documentados. Actualmente research_features.filter_features y la interfaz contemplan solapamiento de periodos, mientras los filtros del servicio conversacional usan límites sobre inicio y fin. Debe revisarse esa semántica por consumidor antes de comparar selecciones de ejecución; el diccionario no afirma que ambas implementaciones sean idénticas.

Las FK y puentes deben contrastarse con las validaciones de research_model. Los valores ausentes no autorizan deducir una facultad a partir del tema ni una aplicación a partir de la finalidad. Las cifras de un corte no se usan como constantes de aceptación para actualizaciones futuras.

# 11. Fuentes de implementación

etl/research_model.py; etl/research_features.py; etl/research_dimensions.py; etl/progressive_analysis.py; etl/research_data_store.py; etl/research_query_service.py; web/core.js; web/categories.js; web/analysis.js. El esquema adjunto procede de data/catalogo.sqlite y se entrega con el documento.
