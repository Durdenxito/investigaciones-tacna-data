# Clasificación de investigaciones y análisis local de tesis

El procesamiento verifica una pregunta concreta: **¿la tesis documenta la aplicación de su solución principal a personas, cultivos, animales o procesos reales?** Las etiquetas antiguas de madurez no equivalen a esta evidencia. La interfaz y el PBIX conservan sus contratos anteriores.

## Componentes

Los componentes usan nombres descriptivos en inglés y `snake_case`.

| Componente | Función |
| --- | --- |
| `repository_metadata.py` | Reutilizar el scraping UPT y resolver fichas y PDF públicos de UPT/UNJBG |
| `research_model.py` / `research_pipeline.py` | Construir el catálogo y las salidas compatibles |
| `research_features.py` | Producir dimensiones académicas y temporales |
| `thesis_document.py` | Descargar y extraer texto de PDF por página física |
| `thesis_ocr.py` | Recuperar páginas escaneadas con OCR español/inglés local |
| `thesis_sections.py` | Separar metodología, resultados, conclusiones, antecedentes y anexos |
| `thesis_retrieval.py` | Indexar todo el texto extraído y recuperar evidencia semántica |
| `application_assessment.py` | Evaluar la ejecución de la intervención principal |
| `thesis_processing.py` | Procesar una tesis y conservar huellas, citas y resultados |
| `thesis_evaluation.py` / `quality_gate.py` | Medir errores y bloquear lotes que no cumplan los criterios |
| `thesis_catalog.py` | Recorrer el catálogo con caché, reintentos y reanudación |

`modelo.py`, `fuentes.py`, `extract_oaipmh.py` y `main_oaipmh.py` son adaptadores de compatibilidad. `thesis_analysis.py` conserva experimentos anteriores: su CLI no ejecuta el clasificador validado del lote actual.

## Etiquetas y alcance

- `real_application_documented`: ejecución, contexto y resultados observados de la intervención principal en un contexto real.
- `no_real_application_documented`: observación, propuesta o pruebas de laboratorio/simulación sin aplicación de la solución a su contexto destinatario.
- `insufficient_evidence`: faltan pruebas, existen contradicciones o no se pueden leer páginas relevantes.
- `not_analyzed`: registro pendiente.

Una encuesta o correlación no demuestra implementación. Un entrenador PLC operativo en laboratorio tampoco acredita adopción industrial o educativa. Un programa realmente impartido, una aplicación utilizada por sus destinatarios o tratamientos aplicados en una granja sí pueden contar, aunque sus resultados sean negativos. El diseño «observacional» no anula la ejecución documentada de un programa existente.

Estas etiquetas **no certifican uso actual, eficacia causal ni continuidad operativa**. Las categorías finas de madurez no están validadas: `stage_candidate` es diagnóstico y `detail_stage_validated=false`. Los resultados automáticos mantienen `review_status=pending`.

## Evidencia del PDF

1. Resolver y descargar el PDF público principal, rechazando enlaces ambiguos, restringidos y destinos no permitidos.
2. Extraer texto por página. Aplicar OCR a páginas con imágenes grandes y texto insuficiente; separar páginas en blanco y registrar las que sigan ilegibles.
3. Segmentar por encabezados estructurales. Excluir índices, antecedentes, referencias y anexos como prueba de la ejecución propia.
4. Crear embeddings de **todo el texto extraído**, incluyendo OCR, con `embeddinggemma:latest`. Recuperar metodología, resultados y conclusiones, incluyendo límites y contradicciones.
5. Pedir a `qwen2.5:7b-instruct` una evaluación razonada y referencias a fragmentos. Las citas se recuperan del original mediante identificadores.
6. Para candidatos positivos, ejecutar una comprobación separada de uso final con los fragmentos originales, sin revelar la conclusión inicial. Distinguir entrega a destinatarios de funcionamiento físico, encuestas y propuestas.
7. Exigir ejecución, contexto y resultado en el cuerpo del estudio y al menos dos fragmentos distintos para una aplicación real. Páginas relevantes ilegibles fuerzan evidencia insuficiente. El OCR tiene un límite de 15 segundos por página; los tiempos agotados quedan registrados.

El modelo generativo **lee la evidencia recuperada, no todas las páginas una por una**. Se registra `generative_model_reads_every_page=false`. Una cita literal válida demuestra su procedencia, no la corrección de su interpretación.

## Instalación local en D:

```powershell
python -m pip install --require-hashes -r requirements.lock.txt
./scripts/setup_local_model.ps1
./scripts/setup_thesis_ocr.ps1
```

Ollama: `D:/Ollama/app`. Modelos: `D:/Ollama/models`. PDF, texto, vectores y checkpoints: `D:/Ollama/catalog`. OCR e idiomas: `D:/Ollama/ocr`. El servicio escucha en `127.0.0.1:11434` y el setup deshabilita funciones de nube. El modelo de 7B utiliza CPU con seis hilos; Ollama gestiona el recurso disponible para embeddings. No se envían tesis a una API externa.

`requirements-analysis.txt` contiene las dependencias opcionales de renderizado instaladas por el setup de OCR. El modelo pequeño conservado en la configuración sirve a experimentos heredados.

## Validación y catálogo

Las referencias y errores medidos están en [evaluation/README.md](../evaluation/README.md). La revisión de referencia la realizó el asistente sobre los PDF; no hubo revisión humana independiente. La muestra es pequeña y dirigida, sin representatividad estadística del catálogo.

El lote exige precisión de positivos ≥90 %, recuperación de positivos ≥75 %, cobertura ≥80 %, acierto global ≥85 % y citas literales verificadas al 100 % sobre la muestra reservada. Las abstenciones no cuentan como negativos acertados.

```powershell
python etl/thesis_evaluation.py --references evaluation/third_review_cases.json --version candidate-v7 --split holdout --scope full --model qwen2.5:7b-instruct --write-gate
./scripts/start_catalog_processing.ps1
```

Para una evaluación nueva, utilizar otro nombre de versión. Cambiar código, configuración o pesos del modelo invalida el resultado anterior. El trabajador comprueba la firma antes de empezar y periódicamente. No hay opción de omitir el control de calidad.

El script genera la cola de investigaciones que mencionan Tacna desde `data/modelo_web.json` e inicia un trabajador oculto de prioridad baja. Reanuda resultados con firma vigente y reintenta errores por documento hasta tres veces. Un bloqueo impide dos trabajadores sobre la misma caché. El proceso necesita el equipo y Ollama encendidos.

```powershell
Get-Content data/catalog_processing_summary.json
Get-Content D:/Ollama/catalog/worker.stdout.log -Tail 10
Get-Content D:/Ollama/catalog/worker.stderr.log -Tail 10
```

`completed_or_partial` cuenta análisis guardados y `current_record` identifica el documento en curso. `partial_ocr` indica páginas pendientes de lectura; las páginas críticas del cuerpo pueden haberse leído correctamente. Los fallos conservan su error y no reciben una clasificación inventada. La duración estimada usa tiempos recientes y puede variar mucho.

Las exportaciones se actualizan al arrancar, después del primer registro, aproximadamente cada diez minutos y al terminar:

- `data/research_features.csv`: estado, modelo, fecha y firma por investigación.
- `data/research_evidence.csv`: citas, páginas, sección, papel de la evidencia, huella del PDF y procedencia OCR.
- `data/catalog_processing_summary.json`: progreso del lote.

El CSV público anterior, la web y el PBIX todavía no consumen estas etiquetas nuevas. Los documentos completos permanecen en D:; el CSV de evidencia contiene fragmentos. La reconstrucción del modelo escribe las mismas salidas y debe ejecutarse cuando el trabajador esté detenido.

## Dimensiones académicas y temporales

Se conservan universidad, facultad, escuela, programa, grado, nivel y fechas. Facultad y escuela requieren metadatos explícitos o equivalencias revisadas en `academic_units.json`; no se deducen del tema. Las equivalencias se acotan por universidad y programa.

`research_topics.csv` conserva códigos OCDE y su procedencia. El lote actual no valida las inferencias experimentales de finalidad, enfoque, aporte o temas semánticos. Códigos detallados y áreas generales son niveles distintos.

Publicación, depósito y extracción son fechas diferentes. Inicio y fin de ejecución requieren evidencia propia: publicación no los sustituye. El lote actual se concentra en aplicación documentada y no completa automáticamente periodos de ejecución.

```powershell
python etl/research_features.py --publication-from 2021 --publication-to 2025 --output data/research_publications_2021_2025.csv
python etl/research_features.py --execution-from 2021 --execution-to 2025 --output data/research_execution_2021_2025.csv
```

Los filtros preservan fechas parciales. Ejecución se filtra por solapamiento y excluye periodos desconocidos.

## Comprobaciones del código

```powershell
python -m unittest discover -s tests -v
node tests/test_web.cjs
```

Estas pruebas verifican contratos y fallos del procesamiento; no sustituyen la evaluación del modelo con tesis reales.
