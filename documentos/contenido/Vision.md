# 1. Introducción
## 1.1. Propósito
Establecer la visión del Dashboard de investigación para el curso Inteligencia de negocios. El documento permite acordar necesidades, capacidades y límites entre los integrantes y el docente Ing. PATRICK CUADROS QUIROGA. Complementa la factibilidad, el SRS y el SAD sin sustituirlos.
## 1.2. Alcance
La solución reúne investigaciones de UNJBG y UPT que mencionan Tacna en título, resumen o materias. Permite explorar procedencia, categorías, fechas y evidencia de aplicación. Incluye seis vistas, filtros compartidos, fichas, descarga y un asistente local sobre información ya procesada. La revisión documental se incorpora progresivamente y su cobertura permanece visible.
## 1.3. Definiciones, Siglas y Abreviaturas
| Término | Significado |
| --- | --- |
| Catálogo | Conjunto de referencias disponibles para consulta. |
| Aplicación documentada | Resultado de revisión con evidencia de ejecución en un contexto real. |
| Finalidad aplicada | Orientación del estudio a un problema práctico; no demuestra ejecución. |
| Cobertura de revisión | Proporción del catálogo seleccionado que cuenta con análisis terminado. |
| SRS y SAD | Documentos de requisitos y de arquitectura del proyecto. |
| ETL | Proceso de extracción, transformación y carga de información. |
## 1.4. Referencias
FD01 estudia la factibilidad; FD03 expresa requisitos y reglas; FD04 describe el código y el despliegue real; FD05 presenta resultados y capturas; FD06 desarrolla la propuesta. Los anexos independientes precisan diccionario de datos y estándar de programación. Las fuentes académicas son https://repositorio.unjbg.edu.pe/ y https://repositorio.upt.edu.pe/
## 1.5. Visión General
Ofrecer un punto de consulta que permita pasar de una comparación visual a la investigación y su sustento, conservando la diferencia entre información disponible, información revisada y datos aún desconocidos.
# 2. Posicionamiento
## 2.1. Oportunidad de negocio
La oportunidad es académica: reducir búsqueda repetitiva y facilitar comparaciones verificables. No existe una empresa contratante ni una previsión de ventas. El valor del producto procede de integrar fuentes y hacer visibles el contexto, las categorías y la incertidumbre.
## 2.2. Definición del problema
| Elemento | Descripción |
| --- | --- |
| Problema | Información distribuida y dificultad para reconocer aplicaciones realmente descritas en las tesis. |
| Afectados | Estudiantes, docentes y personas interesadas en investigaciones vinculadas con Tacna. |
| Consecuencia | Comparaciones manuales difíciles de repetir y riesgo de confundir propuesta con ejecución. |
| Solución esperada | Catálogo integrado, filtros comprensibles, gráficos coherentes y sustento accesible. |
# 3. Descripción de los interesados y usuarios
## 3.1. Resumen de los interesados
| Interesado | Participación |
| --- | --- |
| Ing. PATRICK CUADROS QUIROGA | Docente del curso; orienta y evalúa la entrega académica. No se registra aprobación anticipada. |
| Enzo Leonel Laqui Luyo (2022073907) | Integrante del proyecto. |
| RICHARD ALEXIS PODESTA CONDORI (2022075743) | Integrante del proyecto. |
| Universidades de procedencia | Fuentes académicas externas; no se atribuye contratación ni patrocinio. |
## 3.2. Resumen de los usuarios
El visitante consulta, compara y revisa fuentes. El responsable mantiene la actualización y supervisa análisis. El revisor contrasta resultados con las tesis fuera de una pantalla administrativa propia de esta entrega. Estos son roles funcionales y no cuentas gestionadas por el sistema.
## 3.3. Entorno de usuario
El panel público se consulta con un navegador. El asistente funciona en el entorno local con su servidor y modelo disponibles. El responsable necesita acceso al código, datos y entorno de procesamiento; la captura periódica no depende de que un visitante tenga instalada una aplicación de análisis.
## 3.4. Perfiles de los interesados
El equipo requiere requisitos claros y fuentes reproducibles para mantener la solución. El docente requiere coherencia entre el problema, las capacidades demostradas y la documentación. La inclusión de los integrantes no atribuye retrospectivamente horas, tareas o aprobaciones no registradas.
## 3.5. Perfiles de los Usuarios
El visitante necesita comprender categorías, cobertura y limitaciones sin conocer el procesamiento interno. El responsable debe poder reconocer fallos y reanudar trabajo terminado. El revisor necesita identificar el documento, su fecha y los pasajes que sustentan una clasificación.
## 3.6. Necesidades de los interesados y usuarios
| Necesidad | Respuesta prevista |
| --- | --- |
| Comparar facultades y escuelas | Procedencia académica identificada por fuentes expresas y correspondencias comprobadas. |
| Explorar temas y metodología | Categorías separadas, incluyendo valores no identificados. |
| Consultar cambios temporales | Publicación por periodos y ejecución solo cuando esté documentada. |
| Reconocer aplicaciones | Revisión de acciones, contexto y resultados, con acceso al sustento. |
| Conocer límites | Pendientes, errores, cobertura y evidencia insuficiente visibles. |
| Formular preguntas | Asistencia sobre el catálogo, sin completar datos por invención. |
# 4. Vista General del Producto
## 4.1. Perspectiva del producto
El panel complementa los repositorios universitarios y no modifica sus documentos. La presentación pública y el procesamiento documental son independientes. El SRS organiza un único módulo de consulta; el SAD mantiene la división implementada entre ETL, archivos publicados, interfaz y servicios locales.
![Planificación de las vistas del producto](../latex/imagenes/srs_paquetes.png)
## 4.2. Resumen de capacidades
| Capacidad | Entrega |
| --- | --- |
| Vista general | Volumen, cobertura y distribución de la selección. |
| Categorías | Áreas, temas, finalidad, enfoque y contribución disponibles. |
| Procedencia | Universidad, facultad, escuela, programa y nivel académico. |
| Evolución | Distribución temporal con precisión de fechas conocida. |
| Aplicación | Resultado documental y cobertura; finalidad aplicada separada. |
| Catálogo | Búsqueda, fichas, acceso a fuentes y descarga. |
| Asistencia | Comparaciones y evidencia mediante el servicio local. |
## 4.3. Suposiciones y dependencias
Se depende de disponibilidad de los repositorios, legibilidad de documentos y continuidad de los servicios utilizados. Los campos ausentes no se reconstruyen por el tema de la tesis. Las sesiones de análisis requieren recursos disponibles y las clasificaciones automáticas necesitan evaluación y contraste humano cuando se requiera una conclusión definitiva.
## 4.4. Costos y precios
No se ha definido precio de venta. FD01 plantea un presupuesto hipotético valorizado de S/ 820 para una entrega acotada con recursos existentes. No financia una operación de inferencia pública permanente ni acredita desembolsos.
## 4.5. Licenciamiento e instalación
El visitante del sitio público no instala el modelo. El entorno local del asistente requiere sus dependencias y pesos disponibles. La reutilización de código, herramientas, modelos y documentos debe atender sus condiciones particulares; no se supone una licencia institucional global sobre las tesis.
# 5. Características del producto
La consulta conserva criterios entre vistas, navegación contraíble, selección desde gráficos, catálogo por grupos y exportación. El análisis distingue aplicación documentada, sin aplicación documentada y evidencia insuficiente, además de pendientes y errores. El asistente calcula comparaciones sobre datos disponibles y limita sus respuestas a las fuentes y conceptos admitidos.
# 6. Restricciones
La mención de Tacna no acredita ejecución en ese lugar. La fecha de publicación no sustituye el periodo de ejecución. Los resultados históricos no confirman funcionamiento actual. GitHub Pages no ejecuta el chat Python ni Ollama. No hay despliegue Azure ni editor público de clasificaciones implementados.
# 7. Rangos de calidad
Se exige coherencia de cifras para una misma selección, integridad de referencias, conservación de datos válidos frente a fallos, trazabilidad de resultados y uso de la interfaz con teclado y distintos tamaños de pantalla. El SRS define comprobaciones; no se declara disponibilidad garantizada ni una evaluación integral de accesibilidad realizada.
# 8. Precedencia y Prioridad
Primero se asegura identificación, cobertura e integridad; después categorías, consulta visual y evidencia; finalmente asistencia y mejoras de interacción. La cantidad de documentos analizados aumenta progresivamente sin impedir consultar el catálogo.
# 9. Otros requerimientos del producto
## b) Estandares legales
Mantener procedencia, alcance de reutilización y protección de información privada. La referencia normativa se encuentra en FD01; no se presume que la publicación abierta resuelva automáticamente todas las condiciones de derechos de autor y datos personales.
## c) Estandares de comunicación
Usar términos consistentes en las seis vistas y explicar la diferencia entre catálogo, revisión y conclusión. Las respuestas indican selección y límites; un valor desconocido no se etiqueta como un resultado negativo.
## d) Estandaraes de cumplimiento de la plataforma
Respetar la separación existente entre sitio estático y servicio local. La actualización se realiza mediante procesos previstos y conserva resultados compatibles. El funcionamiento del asistente depende de su entorno, sin atribuir a Pages capacidad de ejecutar modelos.
## e) Estandaraes de calidad y seguridad
Mantener validación de entrada y fuentes, presentación segura, controles de consulta de solo lectura y pruebas de integridad. El Anexo 02 desarrolla las convenciones de programación y distingue prácticas actuales de reglas que deben mantenerse al modificar el proyecto.
# CONCLUSIONES
La visión corresponde a una consulta académica de investigaciones, con categorías y revisión documental progresiva. Las capacidades se presentan según su entorno real y conservan la diferencia entre propósito de un estudio y aplicación sustentada.
# RECOMENDACIONES
Priorizar cobertura y trazabilidad antes de interpretar tasas. Contrastar muestras con las tesis y medir necesidades de usuarios antes de ampliar fuentes o publicar un servicio de inferencia.
# BIBLIOGRAFIA
Plantillas académicas del proyecto; SRS y SAD vigentes; código y evidencias documentadas en el informe final. No se atribuyen entrevistas ni aprobaciones institucionales no realizadas.
# WEBGRAFIA
- Repositorios académicos: https://repositorio.unjbg.edu.pe/ y https://repositorio.upt.edu.pe/
- Dashboard: https://durdenxito.github.io/investigaciones-tacna-data/
