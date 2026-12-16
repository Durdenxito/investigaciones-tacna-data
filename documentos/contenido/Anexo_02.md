# 1. Propósito y alcance
Este estándar organiza la modificación y mantenimiento del Dashboard de investigación. Se basa en la estructura y contratos del código actual: ETL funcional en Python, interfaz JavaScript sin framework, almacenamiento publicado y chat local. No impone MVC, arquitectura hexagonal ni clases adicionales que el programa no necesita.
Se distinguen dos niveles: las prácticas existentes que se describen como tales y las convenciones que deben aplicarse a cambios nuevos. La entrega del documento no significa que todos los archivos históricos hayan sido reformateados ni que exista un comprobador automático de estilo instalado.
# 2. Organización del proyecto
| Directorio | Responsabilidad y criterio |
| --- | --- |
| etl/ | Captura, normalización, dimensiones, análisis, publicación y servicios de consulta. Mantener módulos pequeños por responsabilidad. |
| web/ | Presentación y lógica del navegador. No introducir procesamiento de documentos ni secretos en el cliente. |
| scripts/ | Entradas de ejecución y servidor local; conservar validación de parámetros y fronteras de acceso. |
| colab/ | Preparación del entorno, sesiones reanudables y publicación de resultados. Mantener la persistencia separada de la caché temporal. |
| data/ | Artefactos de captura y publicación. No usarlos para almacenar credenciales o documentos privados del curso. |
| tests/ y evaluation/ | Pruebas automatizadas, muestras y resultados con su configuración; no sustituir una evaluación por un cambio de etiquetas. |
| documentos/ | Plantillas, fuentes de informes, diagramas, evidencias y generadores reproducibles. |
| powerquery/ y dax/ | Consultas y medidas del consumidor Power BI; preservar compatibilidad cuando se cambian contratos. |
Los paquetes reflejan directorios reales. Los módulos research_model.py y thesis_processing.py contienen funciones; no se documentan como clases implementadas. Se conserva la separación entre sitio estático y servidor local del chat.
# 3. Nombres y lenguaje
## 3.1. Convenciones para código nuevo
| Elemento | Convención | Ejemplo existente |
| --- | --- | --- |
| Archivo y módulo Python | snake_case y nombre que indique función. | research_query_service.py |
| Función o variable Python | snake_case; verbo en funciones que ejecutan una acción. | process_document, source_revision |
| Clase Python | PascalCase. | ResearchDataStore, ResearchChatService |
| Constante de módulo | MAYÚSCULAS_CON_GUIONES_BAJOS. | SNAPSHOT_FIELDS, POLICY_FILES |
| Función o variable JavaScript | camelCase. | refreshAnalysis, downloadCSV |
| Selector HTML/CSS | Nombre consistente con su función; conservar referencias entre archivos. | toggle-sidebar, analysis-updated |
| Identificador de investigación | Contrato estable compartido, sin reemplazarlo por el título. | registro_id y record_id |
Se prefieren nombres funcionales en inglés en componentes nuevos. Los textos del producto y documentación académica se mantienen en español. Los campos históricos en español son contratos existentes: no se traducen de forma aislada ni se mezclan ambos nombres sin una conversión explícita.
## 3.2. Compatibilidad de nombres
Antes de renombrar, revisar importaciones, llamadas, pruebas, exportaciones CSV/JSON, consultas Power BI y firmas de procesamiento. Una mejora de nombre no justifica invalidar datos guardados sin un plan de compatibilidad. Los archivos antiguos de entrada pueden mantenerse como adaptadores mientras existan consumidores conocidos.
# 4. Estilo y estructura de funciones
## 4.1. Python
Usar cuatro espacios de indentación, importaciones explícitas y funciones centradas en una tarea. Separar entrada, transformación y publicación. Las funciones de normalización no deben iniciar red o inferencia como efecto secundario oculto. Mantener los puntos de entrada bajo la condición __name__ == '__main__' cuando corresponda.
Documentar la responsabilidad y los límites, especialmente en adquisición, OCR, firmas y publicación. En código nuevo, dividir expresiones largas cuando mejore la lectura; no reescribir todo un módulo por cambios cosméticos. El proyecto no declara un formateador o linter obligatorio que no esté configurado realmente.
## 4.2. JavaScript
Mantener separación entre core.js para catálogo, categories.js para categorías, analysis.js para resultados, charts.js para representación, app.js para coordinación y chat.js para conversación. Preservar las exportaciones utilizadas por las pruebas Node y el navegador.
En cambios nuevos, preferir instrucciones legibles y funciones de responsabilidad concreta aunque parte del código existente esté compactada. Usar const cuando no haya reasignación y let cuando la haya. Mantener validación de estructura antes de representar datos y conservar el estado de filtros al cambiar de vista.
## 4.3. Comentarios y documentación
Explicar decisiones o límites que el código no haga evidentes. Evitar comentarios que prometan lectura completa del documento, precisión poblacional, disponibilidad continua o un despliegue inexistente. Mantener SRS en lenguaje del dominio y SAD según la implementación. Las capturas de código deben proceder de archivos y líneas identificables.
# 5. Datos, identificadores y contratos
El Anexo 01 es la referencia de campos, tipos y relaciones. Mantener registro_id/record_id estables, correspondencia de fuentes y una fila por investigación. Un nombre de autor coincidente no acredita identidad personal; un tema no acredita facultad. Las relaciones múltiples usan puentes sin inflar el hecho.
Conservar UTF-8, fechas parciales y valores desconocidos. No convertir año conocido en una fecha ficticia ni sustituir periodo de ejecución por publicación. No cambiar texto vacío, NULL, 0 y not_identified sin comprobar el contrato del consumidor. Los tipos de SQLite y las validaciones de aplicación no son equivalentes: no documentar restricciones que no declara el DDL.
Mantener compatibilidad del CSV de ocho columnas cuando exista un consumidor que lo necesita. Las nuevas categorías se publican mediante sus contratos y no se introducen silenciosamente como significado nuevo de nivel_madurez. Cambios de esquema requieren actualizar productores, consumidores, pruebas, diccionario y versión aplicable.
![Fragmento real del constructor del modelo](../latex/imagenes/entrega_codigo_modelo.png)
# 6. Errores, red y publicación
Las operaciones de red deben tener límites de espera, comprobación de estado y errores distinguibles. Una fuente incompleta no se trata como una captura completa. Un documento ilegible no se etiqueta automáticamente como negativo. El mensaje visible debe permitir reconocer la limitación sin exponer credenciales ni rutas privadas innecesarias.
Preparar y validar salidas antes de reemplazarlas. La implementación del catálogo reemplaza archivos individualmente desde un área temporal; no afirmar una transacción global con reversión si no existe. La publicación Git agrupa cambios y debe preservar lotes concurrentes mediante revisión de la rama y reconstrucción compatible, sin usar sobrescritura forzada como procedimiento ordinario.
Mantener la última versión válida al fallar una descarga del navegador. Comprobar manifiesto, revisión y huellas de los resultados. El chat carga una revisión fijada de los datos; no se supone una recarga automática durante toda una sesión si el servidor no la implementa.
# 7. Análisis documental y modelos
## 7.1. Separación de resultados
No mezclar finalidad, enfoque y contribución con el resultado sobre aplicación. Mantener estados pendientes, errores y evidencia insuficiente. Una propuesta, simulación o recomendación no basta para afirmar ejecución. Las categorías se registran con el sustento que el documento permite y no para completar gráficos.
## 7.2. Evidencia y compatibilidad
Conservar identificador, modelo, fecha, huella PDF, página y pasaje. Mantener límites de claims y comprobación de página dentro del documento. Las firmas detectan cambios de código, modelos y política; no se omite quality_gate para resolver un error de reanudación. La metodología puede requerir completar o actualizar su propia firma.
Un checkpoint terminado debe guardarse antes de avanzar. La caché temporal de PDF, OCR e índices no sustituye la persistencia del resultado. Indicar que el índice puede cubrir el documento y que el modelo lee pasajes seleccionados; no atribuirle lectura generativa exhaustiva de cada página.
![Fragmento real del análisis documental](../latex/imagenes/entrega_codigo_analisis.png)
# 8. Consulta asistida y seguridad
## 8.1. Planes y respuestas
Aceptar solo rutas y planes del esquema permitido. Validar años, categorías e identificadores antes de consultar. Usar SQL parametrizado y conexión de solo lectura; no aceptar SQL libre del modelo. Los cálculos se realizan en Python y las citas se reconstruyen a partir de pasajes guardados. El modelo no recibe una herramienta de ejecución sobre archivos o servicios.
![Fragmento real de consulta parametrizada](../latex/imagenes/entrega_codigo_consulta.png)
Las preguntas conceptuales se limitan al ámbito admitido. Ante falta de evidencia, operación actual no demostrada o una pregunta externa, comunicar el límite. Un saludo no debe forzar una consulta documental compleja. Conservar la negativa a fabricar investigaciones, citas o datos y a revelar secretos.
## 8.2. Entrada y exposición
Mantener las restricciones locales de Host y Origin, la lista de recursos servidos, controles de cuerpo JSON, longitud de pregunta y concurrencia. El servicio actual limita preguntas a 2.000 caracteres, cuerpos a 16 KiB y una inferencia simultánea; esos límites deben comprobarse antes de modificarlos. Las sesiones son transitorias y no se convierten en historial público.
Presentar metadatos y respuestas como texto, validar enlaces y conservar cabeceras de seguridad. Mantener secretos fuera de HTML, JavaScript, capturas y commits. No publicar el puerto de Ollama como sustituto de una API protegida. El estándar no declara que todos los riesgos de entrada estén resueltos de forma absoluta.
# 9. Interfaz, filtros y métricas
Conservar las seis vistas y el estado compartido de selección. Los gráficos y la descarga deben operar sobre los mismos registros. Mantener teclado, foco, navegación contraíble y adaptación móvil. Respetar la preferencia de movimiento reducido al añadir animaciones.
No contar varias veces una investigación por múltiples autores o áreas. La tasa documental usa positivos/(positivos + negativos concluyentes); la cobertura usa terminados/total seleccionado. Los insuficientes, errores y pendientes no se convierten en negativos ni se incorporan al denominador de la tasa. Sin concluyentes se presenta ausencia de tasa.
Comprobar la semántica de intervalos en cada consumidor. El código de consulta conversacional y el de filtrado de ejecución no tienen por defecto la misma condición de intervalo; una modificación debe probar esa diferencia explícitamente antes de declarar equivalencia.
# 10. Dependencias y entorno
Mantener dependencias en los archivos de requisitos y lock existentes. Los workflows de Python usan su versión configurada y el entorno local puede utilizar otra compatible; no atribuir compatibilidad a versiones no comprobadas. La generación documental de esta entrega usa Python, python-docx, Pillow, Word y PlantUML local; las capturas usan el Playwright fijado en documentos/package-lock.json.
No añadir una dependencia solo para una función pequeña disponible en la biblioteca estándar o un componente existente. Separar herramientas de documentación de dependencias del sitio. La preparación de documentos y la consulta de datos no deben activar modelos de forma implícita.
# 11. Pruebas y revisión de cambios
Antes de modificar una función compartida, localizar consumidores y contratos. Ejecutar pruebas proporcionales al cambio: extracción e integridad para ETL, firmas y reanudación para análisis, filtros y agregaciones para web, y planes, límites y sustento para chat. Las pruebas con modelos reales deben ser explícitas, conservar su configuración y distinguirse de las pruebas con respuestas simuladas.
La generación documental comprueba estructura de plantillas, nombres de integrantes, profesor, índices, figuras, fuentes de capturas y correspondencia del esquema. Un resultado guardado no se describe como una prueba recién ejecutada. Una muestra pequeña de regresión no constituye una estimación de precisión general del clasificador.
# 12. Versionado, entrega y documentación
Usar commits con un propósito concreto y sin secretos, archivos temporales o documentos académicos privados en el repositorio público de datos. Revisar qué archivos se publican y conservar las plantillas originales. Los PDF de la entrega se exportan desde Word para mantener su maquetación; la alternativa LaTeX puede tener paginación distinta.
Actualizar conjuntamente código, contratos, diccionario y diagramas cuando cambie la implementación. Conservar evidencia de capturas mediante hashes, corte de datos y líneas de código. No atribuir despliegues, aprobaciones, contribuciones retrospectivas o costos reales que no estén documentados.
# 13. Referencias de implementación
etl/research_model.py; etl/research_features.py; etl/thesis_processing.py; etl/progressive_analysis.py; etl/research_chat_policy.py; etl/research_query_service.py; scripts/research_chat_server.py; web/; tests/; evaluation/; requisitos y workflows del proyecto. Este estándar es una guía del proyecto y no una certificación externa de conformidad.
