# 1. INTRODUCCIÓN
## 1.1. Propósito (Diagrama 4+1)
Documentar el Dashboard de investigación tal como está programado, mediante vistas 4+1 y un modelo específico de plataforma. El sistema integra un ETL bibliográfico, análisis documental con modelos preentrenados, publicación progresiva, un dashboard estático y un chatbot de ejecución local. El SRS describe el problema y el comportamiento; este SAD identifica los módulos, contratos, almacenamiento y procesos que los realizan.
![Vistas de la arquitectura implementada](../latex/imagenes/sad_vistas.png)
## 1.2. Alcance
Se inspeccionaron etl/, web/, scripts/, colab/, data/, tests/, evaluation/ y .github/workflows/. La implementación utiliza Python, JavaScript sin framework de interfaz, archivos JSON y CSV, SQLite y Ollama. El sitio público se sirve mediante GitHub Pages y el chat mediante un servidor local separado. Power BI conserva consultas y medidas como consumidor complementario.
La carpeta contiene diagramas anteriores de una propuesta Azure, pero no contiene Dockerfile, configuración de App Service, infraestructura declarativa ni adaptador Azure de persistencia. Por fidelidad al programa, no se representa Azure Websites como un despliegue implementado ni un contenedor conjunto de aplicación y modelo. Ese objetivo requiere trabajo posterior. Tampoco se incorpora como existente una base relacional para categorías y evidencias que actualmente se publican en archivos.
## 1.3. Definición, siglas y abreviaturas
| Término | Significado en la implementación |
| --- | --- |
| ETL | Extracción, transformación y carga de metadatos y resultados. |
| CIM, PIM, PSM | Descripción del problema, modelo independiente de plataforma y modelo específico de plataforma. El SRS corresponde a los dos primeros niveles; este documento concreta el tercero. |
| Handle | Identificador persistente del documento. El sistema utiliza claves canónicas, normalmente con prefijo hdl:. |
| OAI-PMH | Protocolo de recolección de metadatos de los repositorios universitarios. |
| OCR | Recuperación de texto de páginas insuficientemente legibles mediante extracción nativa. |
| Ollama | Servicio local de inferencia. Ejecuta Qwen2.5:7b-instruct y embeddinggemma; no constituye entrenamiento propio sobre el catálogo. |
| Ledger, snapshot y manifiesto | Análisis individuales con evidencia, resumen compacto y descripción de versiones e integridad de lo publicado. |
| PK y FK | Clave primaria y clave foránea del esquema relacional. |
| Frontera, control, entidad | Acceso externo, coordinación del caso y estructuras de información. Son responsabilidades; no convierten todos los módulos funcionales en clases. |
## 1.4. Organización del documento
Se presentan prioridades y restricciones; escenarios y vistas lógicas; secuencias, objetos, clases y datos; estructura de desarrollo y componentes; procesos y despliegue real; y escenarios de calidad. La vista física distingue la base persistente, la proyección en memoria del chat y los archivos de categorías y evidencia. Los nombres técnicos corresponden a archivos, clases o funciones existentes.
# 2. OBJETIVOS Y RESTRICCIONES ARQUITECTONICAS
## 2.1. Priorización de requerimientos
La prioridad alta corresponde a integridad, trazabilidad y diferenciación entre información pendiente y conclusión sustentada. La recolección bibliográfica y el análisis de tesis son procesos independientes: ejecutar la actualización semanal no ejecuta el modelo sobre todo el catálogo.
### 2.1.1. Requerimientos Funcionales
| ID del SRS | Realización en el programa | Prioridad |
| --- | --- | --- |
| RF01, RF02 | Captura UNJBG/UPT, normalización por identificador y proyección con mención de Tacna. | Alta |
| RF03–RF06, RF10, RF11 | Seis vistas, filtros, gráficos, catálogo y exportación en web/. | Alta |
| RF07–RF09 | Extracción documental, recuperación de pasajes, auditoría de aplicación y clasificación metodológica con evidencia. | Alta |
| RF12, RF13 | Workflows de catálogo, checkpoints reanudables y publicación progresiva. | Alta |
| RF14, RF15 | Chat local con planes restringidos, agregación determinista y citas guardadas. No está publicado como servicio en Pages. | Media |
### 2.1.2. Requerimientos No Funcionales – Atributos de Calidad
| ID del SRS | Decisión implementada | Prioridad |
| --- | --- | --- |
| RNF01, RNF08 | Validación de referencias y grano, publicación de conjuntos válidos y conteos independientes de los puentes. | Alta |
| RNF02, RNF05 | Fuente, páginas, firmas y huella documental; estados de cobertura diferenciados. | Alta |
| RNF03, RNF04 | Navegación compartida y contraíble, diseño adaptable, controles accesibles y texto seguro. | Alta |
| RNF06 | Plan permitido, consultas parametrizadas, modelo sin herramientas de ejecución y acceso local al servidor. | Alta |
| RNF07 | Checkpoint por tesis y comprobaciones de compatibilidad antes de reutilizar. | Alta |
## 2.2. Restricciones
Las fuentes pueden omitir campos, fallar durante la paginación u ofrecer PDF ilegibles. UPT se completa mediante listado y fichas HTML además de OAI-PMH. La escuela y facultad proceden de datos expresos y correspondencias verificadas en academic_units.json, no del tema del trabajo.
El análisis genera un índice de texto del documento y recupera pasajes pertinentes. El modelo generativo no lee necesariamente cada página. Una ausencia de evidencia no demuestra que nunca hubiera aplicación. Los modelos son preentrenados y utilizados mediante inferencia; no se presenta un entrenamiento o ajuste fino propio.
El servidor de chat está limitado a la máquina local y no inicia Ollama al arrancar. El modo --ram configura inferencia en CPU; los pesos existentes están en el disco D del entorno del usuario. El programa no implementa autenticación pública multiusuario ni persistencia de conversaciones. No se infiere un acuerdo de disponibilidad ni un tiempo garantizado de respuesta.
La publicación del catálogo prepara y valida archivos en un directorio temporal y luego reemplaza cada salida. No implementa una transacción única con reversión de todos los archivos ante un fallo de disco a mitad del reemplazo. La publicación Git agrupa los cambios en un commit y la lectura de análisis comprueba el manifiesto, pero no debe confundirse con una transacción relacional global.
# 3. REPRESENTACIÓN DE LA ARQUITECTURA DEL SISTEMA
## 3.1. Vista de Caso de uso
CU01 y CU02 consumen el catálogo y evidencia publicados. CU03 analiza documentos en un entorno con modelos disponibles. CU04 recolecta y publica un catálogo coherente. CU05 consulta resultados existentes; una pregunta no lanza por defecto un nuevo análisis de tesis. Los perfiles del SRS no son cuentas gestionadas por la aplicación.
### 3.1.1. Diagramas de Casos de uso
![Escenarios y actores de la implementación](../latex/imagenes/sad_casos.png)
| Caso | Objetos participantes y resultado |
| --- | --- |
| CU01 Consultar | app.js coordina carga; core.js reconstruye y filtra registros; categories.js y analysis.js incorporan dimensiones; charts.js representa gráficos. |
| CU02 Abrir ficha | La interfaz localiza la investigación, presenta sus metadatos y obtiene la evidencia compatible del fragmento público correspondiente. |
| CU03 Revisar | process_document coordina adquisición, recuperación de texto, recuperación de pasajes, auditoría y metodología. Guarda assessment.json antes de continuar. |
| CU04 Actualizar | research_pipeline.py completa ambas fuentes, construye y valida el modelo y lo publica conservando resultados compatibles. |
| CU05 Preguntar | ChatRuntime usa ResearchChatService; ResearchQueryService ejecuta el plan y ResearchDataStore aporta registros y evidencia. Python construye cantidades y citas. |
## 3.2. Vista Lógica
### 3.2.1. Diagrama de Subsistemas (paquetes)
La separación real agrupa captura y modelado, análisis documental, publicación y consulta. La organización es modular y mayormente funcional, sin suponer MVC. Los paquetes del diagrama se identifican por sus directorios y responsabilidades reales.
![Subsistemas y directorios](../latex/imagenes/sad_paquetes.png)
### 3.2.2. Diagrama de Secuencia (vista de diseño)
La actualización bibliográfica, el procesamiento documental y la consulta conversacional tienen secuencias independientes y cooperan mediante identificadores y artefactos publicados.
![Secuencia de actualización del catálogo](../latex/imagenes/sad_secuencia_etl.png)
![Secuencia de análisis documental y publicación](../latex/imagenes/sad_secuencia_analisis.png)
![Secuencia del chat local](../latex/imagenes/sad_secuencia_chat.png)
quality_gate.require_gate impide continuar con una configuración incompatible con la evaluada. processing_signature incluye código, modelos y entorno; la política de análisis permite comprobar compatibilidad de resultados entre entornos. research_dimensions mantiene una firma separada para la categorización metodológica. Si el documento no cambió y solo faltan categorías vigentes, se completa esa parte conservando el resultado de aplicación compatible.
### 3.2.3. Diagrama de Colaboración (vista de diseño)
![Colaboración numerada del procesamiento documental](../latex/imagenes/sad_colaboracion.png)
Las invocaciones numeradas describen funciones y módulos reales. El publicador y el flujo del catálogo no comparten una memoria ni una transacción de base de datos; coordinan cambios por identificador, revisión de fuente y versión de publicación.
### 3.2.4. Diagrama de Objetos
![Instancias y estructuras participantes](../latex/imagenes/sad_objetos.png)
RepositoryClient y el manejador HTTP del servidor representan fronteras. ChatRuntime y los servicios de consulta son controles. Las investigaciones, resultados y pasajes son estructuras de entidad. El diagrama muestra una ejecución ilustrativa sin asignar un resultado ficticio a una tesis real. Las sesiones de conversación pertenecen a memoria y no a una tabla persistente.
### 3.2.5. Diagrama de Clases
![Clases implementadas y módulos funcionales](../latex/imagenes/sad_clases.png)
ResearchDataStore, ResearchQueryService, ResearchChatService, ChatRuntime y RepositoryClient son clases existentes. research_model y thesis_processing son módulos de funciones y aparecen con ese estereotipo. Los elementos Registro, Resultado y Pasaje describen estructuras de datos, no clases Python inventadas.
El ETL transforma colecciones y publica contratos; por ello se representan dependencias y flujos, además de asociaciones. No se agregan operaciones de mantenimiento de tesis originales ni clases de negocio ajenas al alcance. Las responsabilidades de frontera, control y entidad adaptan el análisis al ETL y no implican una reescritura orientada a objetos.
### 3.2.6. Diagrama de Base de datos (relacional o no relacional)
data/catalogo.sqlite es generado por publish_research_model en etl/research_model.py. Su grano es una investigación por registro_id y contiene diez tablas. La web consume su representación JSON; no abre directamente SQLite. Los CSV de data/estrella/ usan alias como dim_registro y fact_registro, que no son tablas adicionales de la base.
![Esquema relacional persistente del catálogo](../latex/imagenes/sad_fisico_catalogo.png)
![Hecho y dimensiones de la base persistente](../latex/imagenes/sad_fisico_estrella.png)
La tabla madurez conserva señales textuales heredadas. No representa el resultado documental application_status ni acredita producción real. La fecha original y su precisión permanecen en registros; no se inventan meses o días. Los puentes de autores y materias evitan convertir relaciones múltiples en investigaciones adicionales.
### 3.2.7. Diagrama físico y tablas de la base de datos
Este apartado amplía la plantilla e identifica el almacenamiento real. El esquema completo, leído de SQLite, se adjunta en esquema_fisico_actual.sql. Las relaciones que no se declaran como FK no se presentan como restricciones implementadas.
| Tabla persistente | Claves y columnas principales | Concepto del SRS |
| --- | --- | --- |
| universidades | PK universidad_id TEXT; sigla, nombre TEXT. | Universidad. |
| repositorios | PK repositorio_id TEXT; FK universidad_id; url TEXT. | Repositorio de procedencia. |
| anios | PK anio_id INTEGER; nombre TEXT. El valor 0 identifica año no conocido. | Agrupación anual. |
| madurez | PK madurez_id TEXT; nombre TEXT; orden INTEGER. | Señal preliminar heredada, distinta de la revisión documental. |
| registros | PK registro_id; FK repositorio_id; handle, titulo, abstract, enlace y campos bibliográficos, de fecha y clasificación heredada. | Investigación y periodo de publicación. |
| hechos | PK y FK registro_id; FK universidad_id, anio_id, madurez_id; menciona_tacna, coincide_titulo, coincide_resumen, coincide_materias INTEGER. | Grano y selección de investigaciones. |
| autores | PK autor_id TEXT; nombre, nombre_normalizado y orcid TEXT. | Mención de autoría. |
| materias | PK materia_id TEXT; nombre, esquema y codigo TEXT. | Tema o clasificación declarada. |
| registro_autor | PK compuesta registro_id, autor_id; ambas FK; orden INTEGER. | Autoría de cada investigación. |
| registro_materia | PK compuesta registro_id, materia_id; ambas FK. | Temas de cada investigación. |
Los campos restantes de registros son fecha_original, fecha_publicacion, anio_id, precision_fecha, estado_fecha, fecha_ingreso_repositorio, fecha_extraccion, metodo, fuente, madurez_id, regla, evidencia, version_reglas y fecha_clasificacion. anio_id es INTEGER; el resto es TEXT. En registros solo repositorio_id tiene FK declarada; las FK de año y madurez están en hechos. El anexo SQL conserva exactamente nombres, tipos y restricciones existentes.
ResearchDataStore construye una segunda base SQLite en memoria con la tabla research. Después de cargarla activa PRAGMA query_only=ON. No es un almacén histórico ni una base compartida por el ETL y el chat. Sus filas combinan catálogo, dimensiones académicas y resultados mediante record_id.
![Proyección física en memoria del chatbot](../latex/imagenes/sad_fisico_chat.png)
research contiene record_id, title, abstract, subjects, university, publication_year, url, faculty, school, program, degree_level, purpose, approach, contribution, execution_start_year, execution_end_year, application_status, processing_status, categorization_status y review_status. Los tres campos terminados en _year son INTEGER; los demás son TEXT. La sentencia actual no declara PK ni FK para esta proyección; su unicidad procede de la colección de registros antes de insertarla.
| Información del SRS no persistida en esas tablas | Artefacto existente y acceso |
| --- | --- |
| Procedencia académica | academic_dimensions.json y su versión comprimida; academic_metadata.json conserva enriquecimiento de origen y academic_units.json las correspondencias verificadas. |
| Resultado, metodología y ejecución | assessment.json en el almacén de análisis; resumen en analysis_snapshot.json y exportaciones research_features.csv y analysis_features.csv. |
| Evidencia y ubicación | Pasajes de cada resultado; colección pública data/analysis/records/ dividida por fragmentos; exportación research_evidence.csv. |
| Vigencia e integridad | analysis_manifest.json registra revisión del snapshot y de los fragmentos; cada análisis conserva firmas y huella del documento. |
| Continuidad de procesamiento | Checkpoints por identificador en Drive; PDF, páginas extraídas e índices permanecen en la caché del entorno de procesamiento mientras exista. |
| Conversación | Sesiones en memoria de ChatRuntime con caducidad; no existe tabla persistente de mensajes ni historial público de conversaciones. |
El modelo lógico del SRS no exige que toda entidad sea una tabla. Aquí se explicita el mapeo real: investigación y temas son relacionales; revisión, metodología y evidencia son estructuras publicadas; preguntas y sesiones son transitorias. No se introducen tablas nuevas para hacer coincidir artificialmente el diagrama con una base que el programa no crea.
## 3.3. Vista de Implementación (vista de desarrollo)
### 3.3.1. Diagrama de arquitectura software (paquetes)
![Paquetes según el entorno de desarrollo](../latex/imagenes/sad_paquetes_desarrollo.png)
| Directorio | Responsabilidad y archivos representativos |
| --- | --- |
| etl/ | research_pipeline.py orquesta; repository_metadata.py y oai_metadata.py extraen; research_model.py modela y publica; research_features.py integra dimensiones; academic_metadata.py enriquece. |
| etl/ | thesis_catalog.py adquiere; thesis_processing.py coordina; thesis_ocr.py recupera texto; thesis_sections.py y thesis_retrieval.py preparan pasajes; application_assessment.py audita; research_dimensions.py clasifica metodología. |
| etl/ | progressive_analysis.py publica resultados; quality_gate.py valida vigencia; research_data_store.py, research_query_service.py, research_chat_service.py y research_chat_policy.py realizan la consulta asistida. |
| web/ | index.html, styles.css, app.js, core.js, categories.js, analysis.js, charts.js y chat.js. Presentación estática y panel de conversación opcional. |
| scripts/ | research_chat_server.py contiene ChatRuntime, servidor HTTP y API local. |
| colab/ | Notebook de preparación; session_runner.py reanuda y procesa; github_publisher.py publica lotes; model_verification.py verifica modelos. |
| data/ | Captura normalizada, catálogo, estrella, SQLite, dimensiones y resultados públicos. No incluye todos los PDF originales. |
| .github/workflows/ | Actualización del catálogo y categorías, comprobaciones del modelo y producción documental. |
| tests/ y evaluation/ | Pruebas automáticas y evaluaciones con resultados; no participan como pantallas del usuario. |
| powerquery/ y dax/ | Consultas y medidas del consumidor Power BI. |
| documentos/ | Plantillas, texto de informes, PlantUML, imágenes, Word, PDF y generadores. |
En el repositorio público, docs/ aloja la copia desplegada por Pages. En el directorio de trabajo también hay guías en docs/; no se consideran carpetas intercambiables ni un segundo módulo funcional.
### 3.3.2. Diagrama de arquitectura del sistema (Diagrama de componentes)
![Componentes y contratos implementados](../latex/imagenes/sad_componentes.png)
modelo_web.json representa el catálogo en estrella; academic_dimensions.json aporta procedencia; analysis_snapshot.json resume revisiones; analysis_manifest.json controla integridad y versiones; data/analysis/records/ conserva citas. El CSV compatible mantiene titulo, autores, anio, abstract, enlace, materias, universidad y nivel_madurez. Esa última columna es heredada y no sustituye la clasificación documental.
El servidor implementa GET /api/chat/status y POST /api/chat. La petición contiene una pregunta y opcionalmente un identificador de sesión. El servicio clasifica la consulta como investigación, concepto admitido o fuera de contexto. El modelo propone un plan restringido; ResearchQueryService usa SQL parametrizado. Python produce estadísticas y, para evidencia, incorpora pasajes guardados seleccionados por identificador. El modelo no puede ejecutar SQL libre ni comandos.
La búsqueda textual del chat consulta título, resumen y temas; no se presenta como búsqueda semántica libre sobre el texto completo de todas las tesis. La recuperación semántica de pasajes pertenece al procesamiento documental previo. El chat carga evidencia por fragmento cuando hace falta, comprobando su compatibilidad.
## 3.4. Vista de procesos
### 3.4.1. Diagrama de Procesos del sistema (diagrama de actividad)
![Procesos de captura, revisión y consulta](../latex/imagenes/sad_procesos.png)
actualizar_investigaciones.yml inicia la captura semanal el domingo a las 00:17 de Lima y admite ejecución manual. actualizar_categorias.yml programa enriquecimiento a la 01:17. La recolección completa ambas fuentes antes de publicar. La reconstrucción se combina con la revisión más reciente de la rama para preservar lotes de análisis concurrentes.
La revisión documental requiere un entorno con modelos disponibles y configuración validada. En Colab se prioriza el orden sin excluir el resto del catálogo; hay adquisición anticipada y procesamiento secuencial de inferencia. Cada resultado terminado se copia a Drive. La publicación en GitHub se realiza por lotes si existe credencial; sin ella los resultados quedan en Drive. No se configura inferencia continua por el solo hecho de programar la captura semanal.
process_document obtiene el PDF, recupera texto con alternativas y OCR, identifica secciones y recupera pasajes mediante embeddinggemma. audit_delivery utiliza Qwen para comprobar ejecución, contexto y resultados. classify_dimensions extrae finalidad, enfoque, contribución y periodo cuando hay sustento. Páginas críticas ilegibles fuerzan evidencia insuficiente. Se conservan fuente, fecha, huella, páginas y firmas.
La interfaz revisa el manifiesto aproximadamente cada dos minutos mientras está visible, comprueba hashes y conserva la última versión válida si falla la descarga. El chat fija sus archivos a una revisión Git al cargar; no se presume que una sesión local recargue automáticamente cada lote nuevo. Para incorporar datos posteriores se vuelve a cargar el servicio.
ChatRuntime usa un único ejecutor para la conexión SQLite y una inferencia simultánea. Conserva hasta veinte sesiones, que caducan tras treinta minutos sin uso. La cobertura y tasa se calculan sobre la población filtrada; la selección por resultado no redefine su denominador. Las preguntas estadísticas no recuperan todos los PDF ni vuelven a analizarlos.
## 3.5. Vista de Despliegue (vista física)
### 3.5.1. Diagrama de despliegue
![Nodos y conexiones del despliegue existente](../latex/imagenes/sad_despliegue.png)
![Despliegue del chatbot en el equipo local](../latex/imagenes/sad_despliegue_local.png)
El repositorio público Durdenxito/investigaciones-tacna-data conserva código público, datos y la carpeta docs/ del sitio. GitHub Pages entrega HTML, CSS y JavaScript al navegador, que descarga los artefactos públicos. GitHub Actions ejecuta actualización y comprobaciones. El entorno Colab, cuando se inicia, ejecuta modelos y procesamiento con GPU disponible y conserva checkpoints en Drive.
En la máquina local, scripts/research_chat_server.py sirve la interfaz y el chat en 127.0.0.1:8765. La aplicación consulta Ollama en 127.0.0.1:11434; los pesos están en D y pueden ejecutarse en RAM con --ram. Son procesos distintos del sistema operativo, no un contenedor implementado. El servidor no inicia el modelo por sí solo.
El botón del chat se habilita cuando el servidor local marca la página para ese entorno. Pages no aloja Python ni Ollama y no publica esta API. Power BI Desktop consume los datos mediante las consultas disponibles; no se afirma que Power BI Service esté configurado. Los Word y el PBIX pertenecen al repositorio académico privado, no al repositorio público de datos.
No hay recurso Azure ni conexión con Azure SQL materializados por el código inspeccionado. Los diagramas Azure anteriores se consideran antecedentes de diseño y no forman parte de este diagrama de despliegue real. Para migrar sería necesario empaquetado, configuración de red y origen, persistencia, supervisión y evaluación del acceso público; esta documentación no realiza esa migración.
# 4. ATRIBUTOS DE CALIDAD DEL SOFTWARE
## Escenario de Funcionalidad
Ante una selección de universidad, facultad y periodo, las seis vistas y la descarga deben contar las mismas investigaciones. La comprobación contrasta identificadores y verifica que finalidad aplicada no se use como resultado de ejecución real. La tabla del catálogo conserva una fila por investigación. Requisitos: RF03–RF11 y RNF08.
## Escenario de Usabilidad
Ante navegación con teclado o una pantalla pequeña, el visitante puede recorrer filtros, contraer la navegación, abrir una ficha y cerrar la ayuda conservando el foco y los criterios. La comprobación recorre la consulta sin ratón y verifica que los controles esenciales sean accesibles. Requisitos: RNF03 y RNF04.
## Escenario de confiabilidad
Ante fallo de una página de origen o de la integridad de un archivo descargado, se rechaza el conjunto inválido y se conserva la última versión válida. La comprobación verifica que no se mezclen capturas parciales ni se pierdan resultados terminados compatibles. Requisitos: RNF01, RNF02 y RNF07.
## Escenario de rendimiento
Ante peticiones de chat simultáneas, ChatRuntime mantiene un límite de inferencia y un único ejecutor propietario de SQLite. La comprobación debe medir espera, memoria y tiempo de respuesta con el equipo disponible. Las mediciones locales no se convierten en un compromiso para un despliegue diferente. Requisitos: RNF03 y RNF06.
## Escenario de mantenibilidad
Ante cambios de código, modelos o criterio de análisis, las firmas permiten detectar incompatibilidad y la validación bloquea reanudaciones no vigentes. Las pruebas deben cubrir la reutilización compatible y la actualización independiente de metodología. La notación de los diagramas distingue clases existentes de módulos funcionales. Requisitos: RNF02 y RNF07.
## Otros Escenarios
Seguridad: el servidor restringe Host y Origin locales, rutas estáticas permitidas, tamaño de cuerpo, longitud de pregunta, tiempos de lectura y frecuencia de peticiones. Aplica cabeceras de seguridad y presenta los datos como texto. Las consultas son de solo lectura y las sesiones no se publican. Una instrucción para inventar resultados, revelar secretos o ejecutar acciones se rechaza; estas medidas reducen riesgo sin constituir una garantía absoluta frente a toda entrada posible.
Honestidad: los conteos y porcentajes se calculan en Python. Las explicaciones de tesis se apoyan en citas guardadas; cuando faltan, el servicio comunica la limitación. Las preguntas ajenas al catálogo o a los conceptos admitidos reciben una indicación de fuera de contexto. Un resultado histórico no se presenta como confirmación de operación actual.
Recuperación: el procesamiento restaura checkpoints compatibles de Drive. La caché de PDF y texto del entorno temporal puede perderse al reiniciarlo; los resultados terminados y publicados son independientes de esa caché. La reanudación no debe omitir la verificación de configuración ni convertir errores en clasificaciones negativas.
Referencias de implementación: etl/research_pipeline.py; etl/repository_metadata.py; etl/research_model.py; etl/thesis_processing.py; etl/progressive_analysis.py; etl/research_data_store.py; etl/research_query_service.py; etl/research_chat_service.py; scripts/research_chat_server.py; colab/session_runner.py; web/; y .github/workflows/. El esquema físico adjunto se obtiene de data/catalogo.sqlite; las fuentes PlantUML acompañan las figuras.
