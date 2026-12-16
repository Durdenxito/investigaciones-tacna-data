# 1. Antecedentes
El Dashboard de investigación comenzó como una consulta de referencias vinculadas con Tacna y evolucionó hacia integración de UNJBG y UPT, categorías académicas y revisión documental. La versión anterior utilizaba señales del resumen; la actual incorpora examen de pasajes del documento para distinguir aplicaciones sustentadas de propuestas y evidencia insuficiente. GitHub se utiliza para código, datos y publicación, no como fuente de proyectos de software que sustituyan a las investigaciones.
Este informe describe la implementación y las evidencias disponibles en la entrega. No reconstruye reuniones, entrevistas, horas ni aprobaciones que no se hayan registrado. Los integrantes son Enzo Leonel Laqui Luyo (2022073907) y RICHARD ALEXIS PODESTA CONDORI (2022075743), para el curso Inteligencia de negocios del Ing. PATRICK CUADROS QUIROGA.
# 2. Planteamiento del Problema
## 2.1. Problema
La información está distribuida y expresa procedencia, temas y fechas de formas diferentes. Una coincidencia con palabras como implementación o prototipo no permite concluir que una tesis se aplicó realmente. Se necesita comparar investigaciones con criterios consistentes y mostrar qué parte cuenta con revisión documental y qué sustento se conserva.
## 2.2. Justificación
La integración reduce el trabajo repetitivo de reunir referencias y facilita volver a la fuente. Los gráficos permiten explorar categorías y periodos; la evidencia permite contrastar el resultado de aplicación. El asistente complementa la consulta mediante comparaciones y citas sobre información ya procesada, sin sustituir la lectura crítica de las tesis.
## 2.3. Alcance
Se consideran menciones de Tacna en título, resumen o materias de ambas universidades. Se ofrecen seis vistas, procedencia académica, categorías temáticas y metodológicas, filtros temporales, catálogo y descarga. El chat está implementado para uso local. La revisión es progresiva; no se certifican calidad científica, impacto causal ni continuidad operativa actual. No hay despliegue Azure implementado en el código inspeccionado.
# 3. Objetivos
El objetivo general es facilitar la consulta y comparación de investigaciones vinculadas con Tacna y de la evidencia sobre su aplicación. Los objetivos específicos son integrar fuentes, conservar identificación y procedencia, organizar categorías, diferenciar publicación y ejecución, revisar documentos, publicar resultados compatibles y permitir consultas visuales y asistidas con límites explícitos.
# 4. Marco Teórico
El proceso ETL separa obtención, preparación y publicación de datos. OAI-PMH permite recolectar metadatos paginados; el complemento HTML de UPT recupera referencias y campos adicionales. La normalización y los puentes de autores y materias conservan el grano de una investigación. La estrella ofrece dimensiones para comparar sin multiplicar los hechos.
La revisión documental combina extracción de texto, OCR cuando hace falta y recuperación semántica de pasajes. Qwen examina material seleccionado para auditar acciones, contexto y resultados, además de extraer categorías metodológicas. Se utilizan modelos preentrenados mediante inferencia, sin afirmar un entrenamiento propio con estas tesis. El modelo generativo no lee necesariamente todas las páginas.
El chat combina planificación restringida, consultas parametrizadas y generación determinista de cifras y citas. El modelo no dispone de herramientas de ejecución ni puede sustituir los resultados guardados por afirmaciones sin fuente. La finalidad aplicada y una aplicación realizada permanecen como dimensiones diferentes.
# 5. Desarrollo de la Solución
## 5.1. Análisis de Factibilidad (técnico, económica, operativa, social, legal, ambiental)
La solución se apoya en código y artefactos existentes, con dependencia de fuentes y recursos de análisis. FD01 desarrolla la evaluación y un presupuesto académico hipotético de S/ 820. No se presenta costo histórico total, contrato ni financiamiento de inferencia pública permanente. La publicación conserva atribución y limita afirmaciones; no se acredita una auditoría legal ni impacto ambiental medido.
## 5.2. Tecnología de Desarrollo
Python implementa la captura, normalización, validación, almacenamiento y servicios locales. JSON y CSV publican el catálogo y resultados; SQLite contiene el catálogo persistente y una proyección independiente en memoria para el chat. HTML, CSS y JavaScript implementan el dashboard. Power Query y DAX permiten el consumo en Power BI. GitHub Actions programa actualizaciones; GitHub Pages sirve la interfaz pública; Colab permite procesar documentos con recursos disponibles y guardar checkpoints en Drive.
![Componentes programados de la solución](../latex/imagenes/sad_componentes.png)
## 5.3. Metodología de implementación (Documento de VISION, SRS, SAD)
El desarrollo fue incremental: delimitar fuentes y selección, integrar catálogo y modelo, construir consultas visuales, incorporar análisis documental, publicar resultados progresivos y añadir asistencia local. No se atribuye un proceso Scrum formal ni ceremonias sin registro. Visión describe capacidades y actores; SRS expresa requisitos en lenguaje natural; SAD muestra la organización real del código, datos y despliegue.
La documentación adicional incluye un diccionario obtenido del esquema SQLite y contratos del código, y un estándar de programación que distingue convenciones observadas de reglas que deben mantenerse en modificaciones futuras.
### 5.3.1. Captura y preparación de datos
research_pipeline.py coordina la extracción de ambas universidades y research_model.py genera catálogo, estrella y proyección Tacna. Los autores son menciones por investigación; los nombres iguales no demuestran identidad personal. El siguiente fragmento procede del código real y muestra la regla de selección y construcción del registro, no una ejecución simulada.
![Código real: selección de Tacna y construcción del registro](../latex/imagenes/entrega_codigo_modelo.png)
### 5.3.2. Revisión de tesis y categorías
thesis_processing.py coordina adquisición, recuperación de texto y pasajes, auditoría de aplicación y categorización. Se conservan estado, modelo, fecha, páginas, huella del documento y firmas. La finalidad y el enfoque se extraen separadamente del resultado de ejecución. Una página crítica ilegible puede forzar evidencia insuficiente; una tesis pendiente no se cuenta como negativa.
![Código real: recuperación de pasajes y auditoría de aplicación](../latex/imagenes/entrega_codigo_analisis.png)
### 5.3.3. Asistente de consulta
ResearchChatService propone y valida una ruta restringida; ResearchQueryService ejecuta consultas parametrizadas. Python calcula las cifras y reconstruye las citas guardadas. Los saludos y bloqueos inmediatos pueden resolverse sin inferencia. El servidor se limita al equipo local y el chat no está desplegado en Pages.
![Código real: consulta parametrizada y de solo lectura](../latex/imagenes/entrega_codigo_consulta.png)
## 5.4. Resultados y cobertura de la entrega
{{CORTE_ENTREGA}}
El denominador de aplicación incluye únicamente resultados concluyentes, mientras que cobertura compara análisis terminados con el catálogo seleccionado. No se presenta la tasa como proporción del total de tesis ni como estimación regional representativa. Las categorías no identificadas permanecen visibles y no se completan por suposición.
## 5.5. Evidencia del sistema
Las capturas siguientes se obtuvieron de la interfaz real ejecutada localmente con archivos públicos guardados de una misma revisión. No se alteró el contenido de las vistas ni se activó el modelo para obtenerlas. Las cifras y huellas de los archivos están en evidencias_entrega.json.
### 5.5.1. Vista general
La vista reúne volumen, cobertura y resultados de la selección. La navegación izquierda y los filtros permiten pasar a los demás análisis sin cambiar de conjunto por accidente.
![Sistema: Vista general](../latex/imagenes/entrega_sistema_panorama.png)
### 5.5.2. Categorías
Permite comparar áreas, temas, finalidad, enfoque y contribución. La falta de clasificación no se interpreta como ausencia de metodología.
![Sistema: Categorías](../latex/imagenes/entrega_sistema_temas.png)
### 5.5.3. Procedencia académica
Organiza universidad y unidades académicas cuando existen fuentes expresas o correspondencias comprobadas. El tema no se utiliza para inventar una facultad.
![Sistema: Procedencia académica](../latex/imagenes/entrega_sistema_universidades.png)
### 5.5.4. Evolución temporal
Permite examinar publicación por año y detalle conocido, conservando los periodos de ejecución como una dimensión distinta. El año en curso y las fechas parciales requieren interpretación cuidadosa.
![Sistema: Evolución](../latex/imagenes/entrega_sistema_tiempo.png)
### 5.5.5. Aplicación
Presenta resultados documentales y cobertura por categorías. Las aplicaciones documentadas proceden del sustento revisado; no confirman que la solución continúe en uso hoy.
![Sistema: Aplicación](../latex/imagenes/entrega_sistema_madurez.png)
### 5.5.6. Catálogo
La búsqueda conduce a fichas con metadatos, categorías, estado de revisión y acceso a la fuente. La exportación conserva las investigaciones seleccionadas.
![Sistema: Catálogo](../latex/imagenes/entrega_sistema_explorar.png)
### 5.5.7. Ejemplo de filtro por universidad
La captura aplica UPT sobre el mismo conjunto fijado. El generador comprueba que el total coincide con la selección de registros de esa universidad, además de verificar que solo una vista esté visible y que no existan errores de ejecución del navegador.
![Sistema: selección de UPT en Procedencia](../latex/imagenes/entrega_sistema_filtro_upt.png)
## 5.6. Verificación y límites
{{VERIFICACION_ENTREGA}}
Las capturas verifican carga y conteos de esta entrega; no equivalen a una prueba de carga, estudio de usuarios ni auditoría integral de accesibilidad. Las evaluaciones guardadas se identifican como antecedentes y no como pruebas repetidas durante la generación documental. Los resultados de una muestra pequeña de regresión no permiten afirmar precisión estadística del clasificador sobre todo el catálogo.
## 5.7. Publicación y operación
El workflow del catálogo programa ejecución semanal el domingo a las 00:17 de Lima y admite inicio manual. El enriquecimiento de categorías tiene su propio flujo. La revisión documental requiere una sesión de procesamiento validada y sus resultados se publican por lotes; sin credencial de publicación quedan en Drive. El navegador revisa periódicamente el manifiesto y conserva la última versión válida ante fallos.
El sitio se aloja en GitHub Pages. El servidor local del asistente usa 127.0.0.1:8765 y consulta Ollama en 127.0.0.1:11434. No se representa un contenedor Azure inexistente ni Power BI Service como configurado. La referencia pública es https://durdenxito.github.io/investigaciones-tacna-data/
# 6. Cronograma
El plan referencial para una entrega acotada comprende cuatro semanas. No sustituye el historial real del repositorio ni acredita fechas de ejecución.
| Semana | Actividad | Evidencia de entrega |
| --- | --- | --- |
| 1 | Problema, alcance y requisitos. | Factibilidad, Visión y SRS. |
| 2 | Integración y revisión de datos. | ETL, contratos, esquema y evidencia. |
| 3 | Consulta y asistencia. | Dashboard, filtros, PBIX y chat local. |
| 4 | Verificación y documentación. | SAD, informe, anexos y archivos Word/PDF. |
# 7. Presupuesto
El presupuesto hipotético de FD01 suma S/ 820: S/ 20 de materiales, S/ 60 de conectividad, S/ 20 de electricidad y 48 horas conjuntas valorizadas a S/ 15. No acredita costos reales ni financia inferencia pública continua.
Como escenario académico de tres años, cinco horas de ahorro conjunto mensual y una hora de mantenimiento a S/ 15 generan un flujo anual neto supuesto de S/ 720. Con descuento del 10%, VAN = S/ 970,53, B/C = 1,77 y TIR económica = 69,90%. Con tres horas de ahorro mensual el VAN baja a S/ 75,27. Son hipótesis de tiempo valorizado y no beneficios observados.
# 8. Conclusiones
La implementación integra ambas fuentes, mantiene un catálogo reproducible y permite consulta visual con categorías y periodos. La revisión documental incorpora evidencia progresiva y evita equiparar finalidad aplicada con ejecución real. El asistente consulta datos y pasajes guardados con controles de alcance; su despliegue sigue siendo local. Los cortes y capturas de este informe permiten verificar cifras sin atribuir cobertura exhaustiva ni impacto actual.
# 9. Recomendaciones
Continuar la revisión de tesis con checkpoints y configuración validada, ampliar los campos académicos desde fuentes verificadas y contrastar muestras de evidencia. Medir tiempos de consulta y mantenimiento antes de ampliar presupuesto. Para publicar inferencia, implementar y evaluar primero la infraestructura y las restricciones de acceso correspondientes.
# 10. Bibliografía
- Plantillas académicas FD01–FD06 y documentos Visión, SRS y SAD del proyecto.
- Código inspeccionado en etl/, web/, scripts/ y colab/; manifiestos y evidencias de la entrega.
- Repositorios de UNJBG y UPT: https://repositorio.unjbg.edu.pe/ y https://repositorio.upt.edu.pe/
- Código y datos públicos: https://github.com/Durdenxito/investigaciones-tacna-data
# 11. Anexos
## Anexo 01 Informe de Factibilidad
FD01 desarrolla riesgos, viabilidad y el ejercicio económico hipotético.
## Anexo 02 Documento de Visión
FD02 delimita actores, necesidades, capacidades y restricciones.
## Anexo 03 Documento SRS
FD03 expresa requisitos y modelos del dominio en lenguaje natural.
## Anexo 04 Documento SAD
FD04 describe la implementación real, esquema, procesos y despliegue.
## Anexo 05 Manuales y otros documentos
Se adjuntan por separado Anexo 01: Diccionario de Datos y Anexo 02: Estándar de Programación, con índices propios. Complementan las guías de operación y Power BI disponibles en docs/. La numeración de estos dos archivos independientes no reemplaza las referencias FD01–FD04 de la plantilla del informe final.
