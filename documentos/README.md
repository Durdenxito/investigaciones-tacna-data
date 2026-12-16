# Documentación — Dashboard de investigación

La entrega vigente reúne seis formatos y dos anexos independientes, cada uno en Word y PDF. Conserva las plantillas originales de `plantillas/`. Los PDF locales se exportan desde Word con sus índices actualizados.

| Documento | Fuente vigente | PDF |
| --- | --- | --- |
| FD01 — Factibilidad | contenido/Factibilidad.md | pdf/FD01.pdf |
| FD02 — Visión | contenido/Vision.md | pdf/FD02.pdf |
| FD03 — SRS | contenido/SRS.md | pdf/FD03.pdf |
| FD04 — SAD | contenido/SAD.md | pdf/FD04.pdf |
| FD05 — Informe del proyecto | contenido/Informe_proyecto.md | pdf/FD05.pdf |
| FD06 — Propuesta | contenido/Propuesta.md | pdf/FD06.pdf |
| Anexo 01 — Diccionario de Datos | contenido/Anexo_01.md | pdf/Anexo 01 - Diccionario de Datos.pdf |
| Anexo 02 — Estándar de Programación | contenido/Anexo_02.md | pdf/Anexo 02 - Estandar de Programacion.pdf |

Los seis Word se guardan en la raíz del proyecto; los dos Word anexos, en `documentos/`. Las fuentes antiguas `contenido/FD01.md` a `FD06.md` son antecedentes y ya no alimentan los informes. El SRS usa lenguaje del dominio y el SAD describe la implementación existente, sin presentar las propuestas Azure históricas como desplegadas.

`datos_portada.json` define título, integrantes, docente y curso. Todos los documentos incluyen a Enzo Leonel Laqui Luyo (2022073907) y RICHARD ALEXIS PODESTA CONDORI (2022075743), con Ing. PATRICK CUADROS QUIROGA e Inteligencia de negocios. Revisión y aprobación permanecen pendientes.

## Regenerar en Windows

Se requieren Word, Python, Node y las dependencias documentales disponibles. Playwright está fijado en `package-lock.json`.

```powershell
npm ci --prefix documentos --ignore-scripts
py -3.14 documentos/restaurar_captura.py
node documentos/capturar_entrega.cjs
py -3.14 documentos/generar_entrega.py
py -3.14 documentos/verificar.py
```

Si falta Chromium: `npm exec --prefix documentos -- playwright install chromium`. La captura utiliza la revisión guardada más reciente de `data/` y `chat_cache/`; también acepta una carpeta explícita como argumento. Ejecuta la interfaz real, con peticiones limitadas al servidor local, sin iniciar el chat ni los modelos. Guarda siete capturas y comprueba sus conteos y huellas en `evidencias_entrega.json`.

`preparar_entrega.py`, invocado por el generador, consulta SQLite en modo de solo lectura, prepara el diccionario y representa fragmentos reales de código con archivo y líneas. El catálogo local y los datos de las capturas pueden pertenecer a cortes distintos: ambos se identifican. No se crean tablas operativas ni se modifica el catálogo para documentarlo.

`evidencias/datos_captura.zip` conserva únicamente los cuatro JSON públicos usados en las capturas. `restaurar_captura.py` verifica sus hashes y los restaura en la carpeta ignorada de caché; no incluye tesis PDF, credenciales ni pesos. Si falta `data/catalogo.sqlite`, puede reconstruirse con `python etl/research_pipeline.py --desde-json data/origen.json` antes de generar o validar los documentos.

El generador conserva portada, secciones, márgenes y cuadros de versiones; sustituye campos de ejemplo y añade contenido en el orden de las plantillas. Los anexos adoptan la presentación de FD04 con título e índice propios. FD05 incorpora siete capturas del sistema, tres fragmentos de código y el diagrama de componentes. Todas las imágenes están incrustadas.

## Diagramas y alternativa LaTeX

Las fuentes PlantUML están en `diagramas/` y los PNG, en `latex/imagenes/`. `diagramas_srs_sad.py` prepara los diagramas del SRS/SAD y el SQL desde el catálogo local. Para renderizar se utiliza Java con el JAR PlantUML local. `generar_srs_sad.py` permite regenerar solo esos dos informes.

`generar.py` utiliza las fuentes actuales de los seis formatos y compila mediante XeLaTeX. Es una composición alternativa cuya paginación puede diferir del Word. Las fuentes `.tex` de los anexos también se conservan; los PDF de esta entrega se exportaron desde Word.

## Verificación y paquete

`verificar.py` comprueba SRS/SAD y los ocho documentos: estructura, portadas, índices, columnas del diccionario, figuras, límites de página, ausencia de páginas vacías, hashes y cálculos del escenario económico. Los resultados están en `verificacion_entrega.json` y `verificacion_srs_sad.json`.

`entrega/Documentacion_Dashboard_de_investigacion.zip` contiene ocho Word, ocho PDF, textos fuente, esquema SQL y registros de evidencia. Es una entrega local: estos documentos académicos no se publican en el repositorio público de datos.

Las evaluaciones de modelo citadas son antecedentes guardados y fechados; no se repitió inferencia para documentar. El presupuesto es hipotético: S/ 820 iniciales, cinco horas conjuntas mensuales de ahorro y una hora mensual de mantenimiento a S/ 15. No acredita gastos ni beneficios observados y no financia inferencia pública permanente.

