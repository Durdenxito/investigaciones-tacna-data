# INTRODUCCION
El Dashboard de investigación reúne investigaciones de la Universidad Nacional Jorge Basadre Grohmann y la Universidad Privada de Tacna que mencionan Tacna en su título, resumen o temas. Permite comparar su procedencia, contenido y periodos, y consultar el sustento disponible sobre su aplicación en un contexto real.
La especificación describe primero el problema y los procesos de trabajo y después el comportamiento y la información que requiere la solución. Todos sus modelos se expresan mediante conceptos y acciones del dominio, sin elegir herramientas de construcción. La finalidad aplicada de una investigación no demuestra por sí sola que sus resultados se hayan aplicado. La revisión automática orienta la consulta y no reemplaza una comprobación humana cuando se necesite una conclusión definitiva.
# I. Generalidades de la Empresa
## 1. Nombre de la Empresa
Universidad Privada de Tacna, Facultad de Ingeniería, Escuela Profesional de Ingeniería de Sistemas, como contexto académico del curso Inteligencia de negocios. Ambas universidades aportan fuentes públicas; no se atribuye a ninguna la contratación ni la aprobación del producto.
## 2. Vision
Facilitar una visión comprensible y verificable de las investigaciones vinculadas con Tacna y de las aplicaciones descritas en sus documentos. Esta es la visión del proyecto y no una declaración institucional de las universidades.
## 3. Mision
Reunir, organizar y presentar investigaciones de ambas universidades, conservando su procedencia y permitiendo contrastar el sustento de sus clasificaciones. Esta misión corresponde al proyecto académico.
## 4. Organigrama
Ing. PATRICK CUADROS QUIROGA participa como docente del curso Inteligencia de negocios. Enzo Leonel Laqui Luyo (2022073907) y RICHARD ALEXIS PODESTA CONDORI (2022075743) son los integrantes del proyecto académico. El responsable de actualización mantiene la información; el visitante consulta los resultados. Estos son roles del proyecto y no cargos institucionales atribuidos a las universidades.
![Responsabilidades del proyecto](../latex/imagenes/srs_responsabilidades.png)
# II. Visionamiento de la Empresa
## 1. Descripcion del Problema
Las investigaciones se encuentran repartidas entre repositorios y expresan su procedencia académica de distintas formas. Comparar universidades, facultades, escuelas, temas y periodos requiere reunir información. Reconocer una aplicación exige revisar el documento: una expresión aislada puede describir una intención, recomendación o simulación y no una ejecución real. Los campos ausentes y los documentos ilegibles limitan las conclusiones.
## 2. Objetivos de Negocios
Facilitar la localización de investigaciones; comparar su distribución académica, temática y temporal; mostrar la cobertura real de revisión; y permitir que una afirmación sobre aplicación se contraste con su fuente. El beneficio esperado es reducir el esfuerzo de consulta y mejorar la claridad de las comparaciones. No se afirman ingresos ni ahorros económicos comprobados.
## 3. Objetivos de Diseño
Organizar un único módulo de consulta con seis vistas: Vista general, Categorías, Procedencia, Evolución, Aplicación y Catálogo. Compartir criterios de selección al navegar y permitir pasar de los gráficos a las investigaciones que los explican. Facilitar una ficha con información y sustento y una conversación de ayuda sobre los resultados disponibles.
## 4. Alcance del proyecto
La consulta incluye autores, universidad, facultad, escuela, programa, grado, tipo de documento, área, subárea, temas, fecha de publicación, periodo de ejecución, finalidad, enfoque, contribución y situación de revisión, cuando la información permite identificarlos. Comprende búsqueda, gráficos, fichas, descarga de la selección, actualización periódica y asistencia de consulta.
Mencionar Tacna no demuestra que el trabajo se ejecutara allí. Una aplicación descrita en el pasado no demuestra que siga funcionando hoy. Quedan fuera la modificación de tesis originales, la certificación de su calidad científica y la identificación de personas por simple coincidencia de nombres. La consulta no incluye una pantalla de administración de revisiones humanas.
## 5. Viabilidad del Sistema
Existen referencias públicas y documentos consultables de ambas universidades. La disponibilidad y legibilidad de las fuentes condicionan la cobertura. La entrega puede ser progresiva: una investigación aparece en el catálogo antes de terminar su revisión, sin recibir por ello un resultado negativo. Una actualización incompleta debe conservar la información válida publicada anteriormente.
## 6. Informacion obtenida del Levantamiento de Informacion
Los requisitos proceden de los acuerdos del proyecto, la revisión de las fuentes y el examen del panel existente. No se realizaron entrevistas ni encuestas formales. Se encontraron fechas con distinta precisión, campos académicos ausentes y clasificaciones anteriores basadas en expresiones aisladas. Por ello se separan dato desconocido, revisión pendiente, error, falta de evidencia y conclusión sustentada.
# III.  Análisis de Procesos
## a) Diagrama del Proceso Actual – Diagrama de actividades
El visitante consulta por separado las universidades, reúne referencias, compara información y abre los documentos para comprobar su contenido. Si repite la consulta, debe volver a organizar parte de la información.
![Proceso de consulta manual](../latex/imagenes/srs_proceso_actual.png)
## b) Diagrama del Proceso Propuesto – Diagrama de actividades Inicial
El responsable incorpora y comprueba referencias de ambas universidades. Los documentos disponibles pasan a revisión y los resultados terminados se añaden progresivamente. El visitante consulta la última información válida y contrasta el sustento de las investigaciones de su interés.
![Proceso de consulta y actualización](../latex/imagenes/srs_proceso_propuesto.png)
# IV Especificacion de Requerimientos de Software
## a) Cuadro de Requerimientos funcionales Inicial
| Identificación | Necesidad inicial | Prioridad |
| --- | --- | --- |
| RI01 | Reunir investigaciones vinculadas con Tacna de ambas universidades. | Alta |
| RI02 | Comparar investigaciones por procedencia, tema y periodo. | Alta |
| RI03 | Reconocer aplicaciones sustentadas en los documentos. | Alta |
| RI04 | Llegar desde una comparación hasta la investigación original. | Alta |
| RI05 | Mantener la información actualizada y conservar el trabajo terminado. | Alta |
| RI06 | Resolver preguntas sobre la información reunida. | Media |
## b) Cuadro de Requerimientos No funcionales
| Identificación | Requisito | Comprobación esperada |
| --- | --- | --- |
| RNF01 | Confiabilidad. | Una actualización incompleta conserva el conjunto válido anterior y comunica el fallo al responsable. |
| RNF02 | Trazabilidad. | Un resultado sobre aplicación permite identificar su fuente y consultar el sustento disponible. |
| RNF03 | Facilidad de uso. | Las seis vistas son reconocibles, comparten selecciones y permiten restablecerlas. |
| RNF04 | Accesibilidad. | La navegación admite teclado y consulta en pantalla pequeña y de escritorio. |
| RNF05 | Claridad de la incertidumbre. | Se distinguen valores desconocidos, pendientes, errores y evidencia insuficiente. |
| RNF06 | Protección de la consulta. | La asistencia no permite modificar información, revelar credenciales ni realizar acciones ajenas a la consulta. |
| RNF07 | Continuidad. | Una interrupción conserva revisiones terminadas compatibles y permite continuar con las pendientes. |
| RNF08 | Coherencia. | Gráficos, descarga y respuestas cuentan la misma selección sin multiplicar investigaciones por sus autores o temas. |
## c) Cuadro de Requerimientos funcionales Final
| Identificación | Requisito final | Necesidad de origen |
| --- | --- | --- |
| RF01 | Reunir referencias de ambas universidades y conservar la identificación y procedencia de cada investigación. | RI01 |
| RF02 | Incluir solo investigaciones que mencionen Tacna en título, resumen o temas. | RI01 |
| RF03 | Presentar las seis vistas previstas con indicadores y gráficos del conjunto seleccionado. | RI02 |
| RF04 | Permitir buscar por texto y seleccionar universidad, facultad, escuela, programa, grado, tipo de documento, área, subárea y tema disponibles. | RI02 |
| RF05 | Consultar la publicación por año o intervalo, mes y día conocidos, distinguiéndola del periodo de ejecución del trabajo. | RI02 |
| RF06 | Seleccionar finalidad, enfoque, contribución, estado de revisión y resultado de aplicación, conservando los valores no identificados. | RI02, RI03 |
| RF07 | Examinar el contenido disponible de la tesis para reconocer acciones realizadas, contexto y resultados, diferenciándolos de propuestas o simulaciones. | RI03 |
| RF08 | Distinguir aplicación documentada, sin aplicación documentada y evidencia insuficiente; presentar por separado pendientes y errores. | RI03 |
| RF09 | Presentar una ficha con información bibliográfica, procedencia, fechas, resultado, sustento disponible y acceso a la fuente. | RI04 |
| RF10 | Conservar los criterios al cambiar de vista, seleccionar desde los gráficos y restablecer la consulta. | RI02, RI04 |
| RF11 | Descargar la selección y recorrer el catálogo por grupos de resultados. | RI04 |
| RF12 | Actualizar el catálogo semanalmente o por solicitud del responsable e incorporar progresivamente las revisiones terminadas. | RI05 |
| RF13 | Reanudar revisiones interrumpidas comprobando la vigencia de los resultados conservados. | RI05 |
| RF14 | Responder preguntas de conteo, comparación y evidencia sobre la información disponible, indicando la selección y su cobertura. | RI06 |
| RF15 | Explicar conceptos de investigación y uso del panel e indicar falta de sustento o pregunta fuera de su contexto cuando corresponda. | RI06 |
## d) Reglas de Negocio
| Identificación | Regla |
| --- | --- |
| RN01 | Una investigación se reconoce por su referencia de origen; un título coincidente no demuestra identidad. |
| RN02 | La selección de Tacna depende de su mención en título, resumen o temas, no de la ubicación de la universidad. |
| RN03 | Facultad, escuela y programa proceden de información expresa o correspondencias institucionales comprobadas; no se deducen del tema. |
| RN04 | Finalidad aplicada y aplicación realizada son dimensiones distintas. Una aplicación exige sustento de acciones ejecutadas y su contexto. |
| RN05 | Intenciones, recomendaciones y simulaciones no demuestran por sí solas aplicación real. Una prueba en contexto real puede considerarse, indicando sus límites. |
| RN06 | Sin aplicación documentada expresa lo encontrado en el material revisado; no prueba que nunca existiera aplicación. Evidencia insuficiente indica que no se puede concluir. |
| RN07 | La tasa de aplicación usa solo resultados concluyentes: aplicaciones documentadas frente a aplicaciones documentadas más resultados sin aplicación documentada. Excluye insuficientes, pendientes y errores; sin concluyentes no se calcula. |
| RN08 | Publicación y ejecución son periodos distintos. Si solo se conoce un año, no se inventan mes ni día. El periodo de ejecución requiere sustento expreso. |
| RN09 | Varios autores o temas no multiplican el total de investigaciones. Nombres iguales no identifican automáticamente a una misma persona. |
| RN10 | La clasificación automática es orientativa. No se considera validada por una persona por defecto ni acredita que una solución siga funcionando hoy. |
| RN11 | Los datos ausentes permanecen no identificados; no se completan por suposición. |
| RN12 | Las respuestas se limitan al conjunto y evidencia disponibles. Ante una pregunta sin sustento o fuera del ámbito, se comunica ese límite. |
| RN13 | Una actualización fallida no reemplaza información válida. Si cambia la fuente o el criterio de revisión, se comprueba compatibilidad antes de reutilizar un resultado. |
# V Fase de Desarrollo
## 1. Perfiles de Usuario
| Perfil | Necesidad y responsabilidad |
| --- | --- |
| Visitante | Consultar, comparar, abrir investigaciones, examinar evidencia, descargar su selección y preguntar. No modifica el catálogo. |
| Responsable de actualización | Incorporar información, iniciar o supervisar revisiones, atender fallos y comprobar la cobertura. |
| Revisor de resultados | Contrastar el sustento con la tesis. Sus observaciones se gestionan fuera de la interfaz de consulta de esta entrega. |
## 2. Modelo Conceptual
El modelo describe las necesidades de consulta sin elegir herramientas. Los paquetes planifican la interfaz actual de un único módulo: seis vistas y funciones compartidas. No representan directorios ni procesos de construcción.
## a) Diagrama de Paquetes
Las vistas comparten búsqueda, filtros, indicadores y ficha. Vista general resume; Categorías distribuye por tema y metodología; Procedencia compara unidades académicas; Evolución presenta periodos; Aplicación muestra resultados y cobertura; Catálogo permite localizar y examinar investigaciones. La navegación puede contraerse y la ayuda acompaña la consulta.
![Planificación del módulo de consulta y sus vistas](../latex/imagenes/srs_paquetes.png)
## b) Diagrama de Casos de Uso
El visitante consulta, compara, abre fuentes y pregunta. El responsable actualiza información y supervisa revisiones. Los repositorios universitarios actúan como fuentes externas.
![Casos de uso del panel](../latex/imagenes/srs_casos.png)
## c) Escenarios de Caso de Uso (narrativa)
| Caso | Condición previa | Resultado |
| --- | --- | --- |
| CU01 Consultar y comparar | Existe un conjunto de información publicado. | Gráficos y totales corresponden a una selección conservada entre vistas. |
| CU02 Revisar una ficha | Existe una investigación seleccionada. | Información y sustento disponibles, con acceso a la fuente. |
| CU03 Examinar aplicación | Existe una investigación pendiente y material para revisar. | Resultado y categorías sustentadas, o una limitación expresamente registrada. |
| CU04 Actualizar información | El responsable inicia la tarea prevista o solicitada. | Nuevo conjunto válido o conservación del anterior si la tarea falla. |
| CU05 Preguntar | El visitante plantea una consulta sobre el ámbito permitido. | Comparación o sustento de datos disponibles, o indicación de sus límites. |
CU01. El visitante abre Procedencia, selecciona universidad, facultad y periodo y obtiene gráficos. Cambia a Categorías y mantiene sus criterios. Puede seleccionar una escuela desde un gráfico, descargar las coincidencias o limpiar los criterios. Si no existen resultados, se muestra la selección vacía. Una facultad desconocida no se atribuye a Ingeniería.
CU02. El visitante abre una ficha y revisa título, autores, resumen, procedencia y situación de análisis. Si existe evidencia, lee los pasajes y su ubicación. Puede abrir el documento original para contrastarlos. Si falta el documento o el sustento, se comunica la limitación sin completar información por suposición.
CU03. Se examinan partes pertinentes del documento y se buscan acciones realizadas, contexto, resultados y posibles indicios de una propuesta. Finalidad y enfoque se registran solo si el texto lo permite. Se conserva el resultado terminado antes de continuar. Un documento ilegible o una interrupción no produce un resultado negativo por defecto.
CU04. Se reúnen referencias de ambas universidades y se comprueba que la obtención de información se completó para esa ejecución. Se evitan duplicados y se conservan revisiones compatibles. Si la comprobación termina correctamente, se publica el conjunto y su fecha; si falla, se mantiene la publicación anterior. Las revisiones pueden incorporarse en entregas sucesivas.
CU05. Ante una comparación, se delimita universidad, periodo u otros criterios y se indican cantidades y cobertura. Ante una petición de ejemplos se presentan investigaciones con sustento disponible. Si la pregunta es ajena al ámbito o pretende inventar resultados, se indica el límite. Sin evidencia reciente no se confirma que una aplicación continúe operativa.
## 3. Modelo Logico
Se describen responsabilidades e información mediante objetos de frontera, control y entidad. Esta clasificación distingue la interacción con el visitante y las fuentes, las tareas de coordinación y la información que se consulta.
## a) Analisis de Objetos
| Tipo | Objetos y responsabilidad |
| --- | --- |
| Frontera | Panel de consulta: recibe selecciones. Ficha de investigación: muestra detalle y sustento. Conversación de consulta: recibe preguntas. Fuente universitaria: entrega referencias y documentos. |
| Control | Organizar investigaciones: reúne y comprueba. Revisar investigación: coordina el examen y conserva resultados. Preparar consulta: aplica criterios y calcula comparaciones. Preparar respuesta: delimita la pregunta y reúne cifras o sustento. |
| Entidad | Investigación, Universidad, Repositorio, Autoría, Tema, Procedencia académica, Periodo, Revisión y Evidencia: representan la información consultada o contrastada. |
![Objetos participantes](../latex/imagenes/srs_objetos.png)
## b) Diagrama de Actividades con objetos
Las referencias comprobadas forman el catálogo. Una revisión terminada produce un resultado y puede reunir evidencia. El catálogo admite investigaciones revisadas y pendientes, claramente diferenciadas.
![Actividades y objetos de información](../latex/imagenes/srs_actividades_objetos.png)
## c) Diagrama de Secuencia
Las solicitudes y respuestas expresan acciones de consulta, revisión y ayuda. Los participantes conservan sus nombres del dominio.
![Secuencia de consulta y comparación](../latex/imagenes/srs_secuencia_consulta.png)
![Secuencia de revisión progresiva](../latex/imagenes/srs_secuencia_revision.png)
![Secuencia de consulta asistida](../latex/imagenes/srs_secuencia_ayuda.png)
## d) Diagrama de Clases
Las clases representan conceptos de la investigación. Una referencia procede de un repositorio universitario, menciona autorías y temas y puede tener procedencia académica y revisiones. Una evidencia sustenta una revisión concreta; no se atribuye automáticamente a otras investigaciones de su categoría.
![Clases del dominio](../latex/imagenes/srs_clases.png)
## e) Diagrama lógico de la información
Este apartado amplía la plantilla para precisar las relaciones de la información. Se diferencia del diagrama de clases porque presenta su recorrido desde la procedencia hasta una conclusión sustentada.
![Relaciones lógicas de la información](../latex/imagenes/srs_logico.png)
| Información | Relación y condición |
| --- | --- |
| Universidad y repositorio | La investigación se publica en un repositorio de una universidad. Esa procedencia no certifica la afiliación de todos sus autores. |
| Investigación y autoría | Un trabajo puede mencionar varias autorías, conservando su orden y sin resolver homónimos por el nombre. |
| Investigación y temas | Un trabajo puede abordar varios temas, sin duplicarse en el total general. |
| Investigación y procedencia académica | Facultad, escuela, programa y grado se conservan cuando se identifican; pueden desconocerse. |
| Investigación y periodos | Publicación describe la referencia; ejecución describe el trabajo realizado y puede no conocerse. |
| Investigación y revisión | Puede haber sucesivas revisiones. Se consulta el resultado vigente compatible, sin multiplicar investigaciones. |
| Revisión y evidencia | La revisión puede conservar varios pasajes con ubicación. La conclusión se limita a lo que el material permite afirmar. |
# CONCLUSIONES
La especificación organiza un módulo de consulta con seis vistas y asistencia contextual. Distingue finalidad aplicada, ejecución sustentada y cobertura de revisión. Los modelos permiten comprender necesidades, comportamiento y relaciones sin imponer decisiones de construcción.
# RECOMENDACIONES
Contrastar muestras con las tesis originales, revisar resultados inciertos y comparar universidades considerando la cobertura. Incorporar procedencia y periodos solo cuando existan fuentes que los sustenten. Comprobar los requisitos y reglas sin exigir una cantidad fija de investigaciones.
# BIBLIOGRAFIA
Plantillas académicas proporcionadas para los informes de Especificación de Requerimientos y Arquitectura de Software. Acuerdos del proyecto Dashboard de investigación y revisión de su panel de consulta. No se atribuyen entrevistas ni validaciones institucionales no realizadas.
# WEBGRAFIA
- Universidad Nacional Jorge Basadre Grohmann: https://repositorio.unjbg.edu.pe/
- Universidad Privada de Tacna: https://repositorio.upt.edu.pe/
- Dashboard de investigación: https://durdenxito.github.io/investigaciones-tacna-data/
