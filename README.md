# Investigaciones sobre Tacna: UNJBG y UPT

El sitio de GitHub Pages consume una estrella JSON validada y muestra una fila por investigación que menciona Tacna. Incluye panorama, evolución temporal, procedencia académica, aplicación documentada, temas y catálogo. Comparte filtros de universidad, facultad, escuela, programa, temas, publicación, ejecución documentada y estados del análisis. Colab analiza los PDF y publica resultados progresivamente, sin activar el modelo del PC.

Mes se habilita al elegir año y día al elegir mes, usando únicamente fechas con esa precisión. Las fechas parciales no se completan artificialmente. El reporte temporal informa cuántos registros quedan fuera por falta de detalle. La captura histórica UNJBG solo conserva año.

- Sitio: https://durdenxito.github.io/investigaciones-tacna-data/
- Web: docs/.
- JSON compartido: data/modelo_web.json.
- Tablas relacionadas para Power BI: data/estrella/.
- Catálogo capturado antes del filtro: data/origen.json.
- Esquema, conteos y cobertura: data/manifest.json.
- Diccionario: [docs/modelo_datos.md](docs/modelo_datos.md).
- Consultas y relaciones Power BI: [docs/guia_estrella.md](docs/guia_estrella.md).
- Filtros, resultados y actualización progresiva: [docs/progressive_dashboard.md](docs/progressive_dashboard.md).
- Notebook GPU y configuración del secreto de publicación: [colab/README.md](colab/README.md).
- Evaluación y límites del clasificador: [evaluation/README.md](evaluation/README.md).

## Cobertura y límites

La captura integrada conserva 4016 registros de la selección histórica UNJBG y 5296 del catálogo UPT. De UPT, 3667 mencionan Tacna. El manifiesto conserva el alcance por fuente: los dos catálogos totales no son directamente comparables. La web compara selecciones bajo la misma regla de mención de Tacna, con fechas de captura distintas.

El modelo no fusiona autores por nombre ni registros por título. La aplicación documentada se determina mediante evidencia del PDF con citas y páginas, y queda pendiente de revisión. Los trabajos pendientes, con evidencia insuficiente y con errores se cuentan por separado. La clasificación anterior por palabras del resumen se conserva como indicio heredado y no alimenta los nuevos indicadores de aplicación.

## Actualización

GitHub Actions intenta actualizar ambas fuentes los domingos a las 05:17 UTC, ante cambios de código en main y manualmente. Se exige completar ambas fuentes; cualquier fallo impide publicar datos parciales. UPT usa OAI-PMH y completa los identificadores faltantes mediante su listado y fichas HTML públicas, con pausas y reintentos limitados.

Las pruebas de pull request y de rama reconstruyen la captura guardada sin depender de las universidades. SQLite se genera localmente y se adjunta como artefacto de CI; no se versiona su binario.

Para analizar y publicar tesis nuevas, abre el [notebook de Colab](https://colab.research.google.com/github/Durdenxito/investigaciones-tacna-data/blob/main/colab/Investigaciones_Tacna_GPU.ipynb), configura el secreto `GITHUB_TOKEN` con Contents: Read and write para este repositorio y ejecuta las celdas. Drive conserva los checkpoints; los lotes se publican aproximadamente cada cinco minutos y al finalizar. La web comprueba resultados cada dos minutos mientras está visible. Sin ese secreto, Colab guarda en Drive pero no publica. La actualización semanal conserva los análisis ya publicados.

## Reproducir

Los saludos y la ayuda tienen una respuesta directa y no cargan el modelo. Para las preguntas de investigación, el panel muestra la etapa y el tiempo transcurrido. Las consultas estadísticas calculan sobre todos los registros filtrados sin descargar citas de PDF.

Para probar el chat del dashboard en tu PC, ejecuta `py -3 scripts/research_chat_server.py`, abre <http://127.0.0.1:8765/> y pulsa **Asistente**. El servidor recupera una captura actual de los resultados publicados y usa esa misma captura para los gráficos y el chat. Ollama debe estar disponible en `127.0.0.1:11434` con `qwen2.5:7b-instruct`; no se inicia ni se consulta el modelo hasta enviar una pregunta desde el panel.

Añade `--ram` para CPU/RAM sin VRAM, contexto de 4096 y residencia del modelo durante 15 minutos entre consultas; los pesos existentes permanecen en D:. Para repetir las preguntas reales y verificar RAM/VRAM: `py -3 evaluation/evaluate_research_chat.py` con el servidor iniciado en ese modo. El informe está en `evaluation/chat_local/results.json`; las pruebas unitarias no activan modelos.

El asistente responde conceptos generales del proyecto con definiciones revisadas y declara las preguntas ajenas a su contexto. Cuando no hay evidencia suficiente, se abstiene. Las cifras se calculan en Python; en las respuestas sobre tesis el modelo solo selecciona IDs y el código reproduce fragmentos guardados, sin aceptar afirmaciones libres aunque contengan un ID de cita válido. No puede acreditar vigencia actual, causalidad ni detalles ausentes del texto conservado. Las citas no sustituyen el PDF completo ni una revisión del clasificador original.

La API limita tamaño, tiempo, frecuencia y concurrencia, valida Host/Origin local, no sirve archivos privados y añade CSP y protección de marcos/tipos de contenido. SQLite usa consultas parametrizadas y es de solo lectura. No hay herramientas para ejecutar código o leer secretos; los intentos de cambiar reglas o fabricar citas se rechazan. La interfaz usa `textContent` y enlaces de referencia restringidos. Son controles para el servidor local, no autenticación para una API pública.

Las conversaciones se mantienen separadas en memoria y **Nueva conversación** limpia el contexto del panel. Reinicia el servidor para cargar publicaciones más recientes; `--offline` usa `data/` y `--port 8766` cambia el puerto. Los avances que solo estén en Drive necesitan publicarse antes de consultarlos aquí. El servidor escucha únicamente en `127.0.0.1`; esta prueba local no habilita un endpoint público ni el chat en GitHub Pages. Ctrl+C detiene el servidor del dashboard, sin detener el servicio independiente de Ollama.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python etl/research_pipeline.py --desde-json data/origen.json
node tests/test_web.cjs
```

Para recolectar en vivo: `python etl/research_pipeline.py`. Para previsualizar: `python -m http.server 8765 --bind 127.0.0.1` y abrir `http://127.0.0.1:8765/web/`. Las fuentes del sitio se editan en `web/` y su copia publicada está en `docs/`.

El CSV antiguo data/investigaciones_tacna.csv conserva ocho columnas y las etiquetas heredadas para el PBIX anterior. El sitio nuevo consume JSON y los modelos nuevos de Power BI deben usar la estrella y dax/medidas_estrella.dax. El PBIX binario y la documentación académica se mantienen en el repositorio académico; no se publica aquí información de portadas.
