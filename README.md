## Dashboard de investigaciones sobre Tacna

La implementación actual integra UNJBG y UPT. Conserva un catálogo normalizado y publica una estrella para web y Power BI. `data/manifest.json` declara la cobertura; UNJBG histórica no se presenta como catálogo completo.

### Documentación académica actualizada

Los seis formatos reemplazan los Word anteriores y se acompañan de dos anexos independientes con índice. Todos incluyen a Enzo Leonel Laqui Luyo (2022073907), RICHARD ALEXIS PODESTA CONDORI (2022075743), al docente Ing. PATRICK CUADROS QUIROGA y el curso Inteligencia de negocios.

[Ver el video de presentación (MP4)](Video%20de%20presentaci%C3%B3n.mp4).

| Documento | Word | PDF |
| --- | --- | --- |
| FD01 — Factibilidad | [Abrir](<FD01-EPIS-Informe de Factibilidad.docx>) | [Abrir](documentos/pdf/FD01.pdf) |
| FD02 — Visión | [Abrir](<FD02-EPIS-Informe Vision.docx>) | [Abrir](documentos/pdf/FD02.pdf) |
| FD03 — SRS | [Abrir](<FD03-EPIS-Informe Especificación Requerimientos.docx>) | [Abrir](documentos/pdf/FD03.pdf) |
| FD04 — SAD | [Abrir](<FD04-EPIS-Informe Arquitectura de Software.docx>) | [Abrir](documentos/pdf/FD04.pdf) |
| FD05 — Informe final | [Abrir](<FD05-EPIS-Informe ProyectoFinal.docx>) | [Abrir](documentos/pdf/FD05.pdf) |
| FD06 — Propuesta | [Abrir](<FD06-EPIS-PropuestaProyecto.docx>) | [Abrir](documentos/pdf/FD06.pdf) |
| Anexo 01 — Diccionario de Datos | [Abrir](<documentos/Anexo 01 - Diccionario de Datos.docx>) | [Abrir](<documentos/pdf/Anexo 01 - Diccionario de Datos.pdf>) |
| Anexo 02 — Estándar de Programación | [Abrir](<documentos/Anexo 02 - Estandar de Programacion.docx>) | [Abrir](<documentos/pdf/Anexo 02 - Estandar de Programacion.pdf>) |

[Entrega completa en ZIP](documentos/entrega/Documentacion_Dashboard_de_investigacion.zip) · [Fuentes y regeneración](documentos/README.md). FD05 incorpora capturas del sistema y del código. El workflow documental valida la entrega revisada y adjunta artefactos sin volver a escribir los Word/PDF desde otra composición.

La web incluye seis reportes: panorama, evolución temporal, procedencia académica, aplicación documentada, temas y catálogo. Comparte filtros académicos, temas, resultados del PDF y periodos de publicación y ejecución, conservando la precisión de fechas disponible.

- Modelo y diccionario: [docs/modelo_datos.md](docs/modelo_datos.md).
- Web, consultas M y relaciones: [docs/guia_estrella.md](docs/guia_estrella.md).
- Reproducción sin red: `python etl/research_pipeline.py --desde-json data/origen.json`.
- Documentos automáticos: workflow `Generar documentacion`.
- Análisis progresivo, filtros y publicación desde Colab: [docs/progressive_dashboard.md](docs/progressive_dashboard.md).
- Clasificación académica y validación del PDF: [docs/research_analysis.md](docs/research_analysis.md).

Las notas siguientes sobre fuente única y corte inicial describen la entrega anterior; los enlaces anteriores detallan el modelo vigente.

- Dashboard publico: https://durdenxito.github.io/investigaciones-tacna-data/
- Informe Power BI: [ProyectitoIN.pbix](ProyectitoIN.pbix).
- Configuracion y propuesta de dashboards: [docs/guia_powerbi.md](docs/guia_powerbi.md).
- Arquitectura: [docs/arquitectura.md](docs/arquitectura.md).
- Codigo del sitio web: [web/](web/).
- ETL de investigaciones: [etl/](etl/).
- Medidas DAX: [dax/medidas_powerbi.dax](dax/medidas_powerbi.dax).
- Consulta Power Query para el CSV publico: [powerquery/Investigaciones_web.pq](powerquery/Investigaciones_web.pq).

Solo se incluyen investigaciones de la UNJBG que mencionan la palabra Tacna en el titulo, resumen o materias. La madurez se estima con palabras del resumen y no acredita implementaciones reales.

El CSV publico y el dashboard se mantienen en https://github.com/Durdenxito/investigaciones-tacna-data . Su ETL se ejecuta semanalmente mediante GitHub Actions. Este repositorio conserva el informe Power BI, el codigo y los documentos del proyecto.

### Probar el chat local

Desde la carpeta del proyecto, ejecuta `py -3 scripts/research_chat_server.py --ram` y abre <http://127.0.0.1:8765/>. Pulsa **Asistente** para conversar. Ollama debe estar disponible en `127.0.0.1:11434` con `qwen2.5:7b-instruct`; los pesos existentes permanecen en D:. `--ram` usa CPU, 0 capas GPU, contexto de 4096 y mantiene el modelo cargado durante 15 minutos entre consultas. El servidor no inicia Ollama ni descarga pesos.

Al iniciar recupera una captura actual de GitHub y la guarda en `chat_cache/`. El dashboard y el chat usan esa misma captura, incluyendo clasificaciones y citas ya publicadas. Los avances que solo estén en Google Drive necesitan publicarse primero para aparecer aquí. Reinicia el servidor para cargar una captura más reciente; `--offline` utiliza los archivos de `data/` y `--port 8766` permite cambiar el puerto.

`POST /api/chat` mantiene conversaciones separadas en memoria, ejecuta los cálculos con Python y devuelve referencias a las evidencias. Saludos, agradecimientos y ayuda responden directamente, sin convertirlos en consultas de investigación ni cargar el modelo. Las consultas estadísticas no descargan citas de PDF y los procesos largos muestran etapa y tiempo transcurrido en el panel. El historial se elimina al cerrar el servidor. **Nueva conversación** inicia otro contexto. Ctrl+C detiene el servidor del dashboard; el servicio de Ollama se administra por separado. Esta primera prueba escucha solo en tu PC y no habilita el chat del sitio público de Pages.

El chat responde conceptos generales del proyecto mediante definiciones revisadas. Para temas externos indica que están fuera de su contexto; si falta evidencia, se abstiene. Las cifras se calculan en Python y las respuestas sobre tesis reproducen fragmentos guardados seleccionados por el modelo: no acepta afirmaciones libres del modelo aunque incluyan un ID de cita real. Esto limita la síntesis; no equivale a leer todos los PDF ni a revisar de nuevo la exactitud del clasificador original.

La API limita tamaño, duración y frecuencia de peticiones, acepta solo origen/Host local y serializa la inferencia. SQLite es de solo lectura y usa parámetros. No sirve archivos privados; añade CSP, protección de marcos y tipos de contenido. Los textos se muestran mediante `textContent`, las referencias se restringen a IDs existentes y los intentos de revelar secretos, ejecutar instrucciones o inventar citas se rechazan. Estas medidas corresponden al servidor local, no a una API pública autenticada.

Para repetir las pruebas reales, inicia el servidor con `--ram` y ejecuta `py -3 evaluation/evaluate_research_chat.py`. El informe guarda preguntas, tiempos, resultados y comprobación de RAM/VRAM en `evaluation/chat_local/results.json`. Las pruebas unitarias no activan modelos.

### Comprobar el codigo

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node tests/test_web.cjs
```

Para ejecutar el ETL localmente: `python etl/research_pipeline.py`.
Para ver el sitio localmente: `python -m http.server 8765 --bind 127.0.0.1` y abrir `http://127.0.0.1:8765/web/`.

## Documentación completada — Dashboard de investigación

Los seis Word FD01 a FD06 están completados con los datos del curso y sus diagramas. Los PDF se encuentran en [documentos/pdf/](documentos/pdf/). Las fuentes XeLaTeX, imágenes PNG, diagramas PlantUML y plantillas originales están en [documentos/](documentos/README.md).

Curso: Inteligencia de negocios. Docente: Patrick Cuadros Quiroga. Integrante: Enzo Leonel Laqui Luyo (2022073907). Las estimaciones de presupuesto y cronograma están identificadas como referenciales, sin atribuir gastos o aprobaciones no documentados.
