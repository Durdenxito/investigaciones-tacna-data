# Dashboard de investigación: análisis progresivo

El catálogo completo de investigaciones que mencionan Tacna permanece disponible mientras Colab procesa los PDF. Un documento pendiente, ilegible o fallido nunca se cuenta como una investigación sin aplicación. El modelo local del PC no se inicia con este flujo.

## Filtros y gráficos

La interfaz es un panel con navegación lateral y seis vistas. Vista general presenta seis gráficos; Categorías combina áreas, subáreas, temas, aportes y un mapa de calor por año; Procedencia presenta facultades, escuelas, programas y niveles; Evolución presenta series y periodos; Aplicación compara resultados; Catálogo presenta fichas con citas. Los gráficos permiten activar filtros al hacer clic o con el teclado. El CSV exportado corresponde a la selección actual. Las explicaciones se consultan en el diálogo de fuentes, sin subtítulos repetidos en los paneles.

La extracción académica utiliza el formato OAI-PMH `dim` de ambas fuentes, independiente del PDF y del listado HTML. La captura del 5 de diciembre recuperó campos académicos para 7.592 de las 7.683 investigaciones seleccionadas. `academic_metadata.json` conserva campos y URLs; `academic_dimensions.json.gz` publica la proyección ligera para la web. La tarea `Actualizar categorias academicas` la renueva semanalmente, sin ejecutar un modelo. Las áreas y subáreas se traducen de códigos URI OCDE documentados, nunca del título; la taxonomía se respalda en la [tabla CONCYTEC](https://portalbeneficiostributarios.concytec.gob.pe/wp-content/uploads/2024/10/anexos_directiva_001_2019_concyte_dpp.pdf).

- Universidad, facultad, escuela, programa y nivel académico. Facultad y escuela proceden de metadatos explícitos o de una correspondencia verificada de programa y nivel. Lo desconocido aparece como «Sin dato documentado».
- Tema: búsqueda entre las materias del repositorio, sin convertir coincidencias en prueba de aplicación.
- Año y rango de publicación; mes y día únicamente cuando la fuente ofrece esa precisión.
- Rango de ejecución: intersección con el periodo documentado. No usa la fecha de publicación como sustituto. Los registros sin periodo conocido quedan fuera al activar este filtro.
- Resultado del PDF, estado de procesamiento y estado de revisión. En análisis nuevos, una extracción semántica separada recupera finalidad, enfoque, aporte y fechas de ejecución con citas verificadas de los fragmentos del cuerpo de la tesis. No cambia la decisión de aplicación. Los análisis anteriores conservan los valores desconocidos: no se rellenan retrospectivamente por palabras clave. Estas dimensiones son automáticas y requieren revisión; no tienen una evaluación independiente de precisión.

El panorama muestra total, analizadas, aplicación documentada, pendientes, evidencia insuficiente y errores. La cobertura divide las analizadas entre la selección completa; la proporción de aplicaciones divide positivas entre positivas y negativas concluyentes. Excluye evidencia insuficiente, pendientes y errores de esa proporción. El gráfico temporal conserva la precisión de la fuente. La página Universidades permite agrupar por universidad, facultad, escuela, programa o nivel. Temas conserva el ranking de materias y el catálogo permite abrir las citas y páginas del PDF.

Las correspondencias de ingeniería están en `etl/academic_units.json`, con nivel académico y URL de respaldo: [UPT](https://portal.upt.edu.pe/site/web/contenido/facultad-de-ingenieria) y [UNJBG](https://www.gob.pe/institucion/unjbg/normas-legales/8119759-5746-2026-un-jbg). Describen la organización actual verificada; no certifican adscripción histórica. La cobertura académica inicial es limitada y se amplía al recuperar fichas y documentos.

## Activar la publicación desde Colab

1. Abre el [notebook actualizado](https://colab.research.google.com/github/Durdenxito/investigaciones-tacna-data/blob/main/colab/Investigaciones_Tacna_GPU.ipynb) y selecciona GPU. Ejecuta las celdas en orden. El paquete se descarga y comprueba automáticamente; no necesitas subir otro ZIP en cada sesión.
2. Crea un token de GitHub de acceso limitado al repositorio `Durdenxito/investigaciones-tacna-data`, con permiso **Contents: Read and write**. En el panel de la llave de Colab, guárdalo como `GITHUB_TOKEN` y permite su uso por el cuaderno. No lo pegues en una celda ni en el chat.
3. La celda de validación debe superar los umbrales en esa GPU antes del catálogo. Ejecuta la celda 4. Sin el secreto, funciona y guarda en Drive, pero no publica en GitHub.

Los checkpoints de Drive se conservan. La firma del runtime exige validación cuando cambia GPU o código. La política del clasificador identifica código y pesos por separado del hardware, permitiendo reutilizar resultados de la misma política y fuente después de validar el entorno nuevo. Para checkpoints antiguos se exige reconstruir exactamente la firma anterior y verificar el código y la fuente; si no es posible, permanecen archivados y el documento se vuelve a analizar.

El orden prioriza publicaciones desde 2021. `priority_university='UPT'` o `'UNJBG'` prioriza esa universidad sin excluir la otra. Se prepara un PDF siguiente en segundo plano mientras se analiza el actual. Los tiempos de adquisición, OCR, recuperación e inferencia se guardan por documento. No se ha medido la aceleración de esta versión en una GPU real.

## Actualización y conservación

Cada documento terminado se guarda en Drive. Aproximadamente cada cinco minutos, y al finalizar la celda, se intenta publicar un lote en un único commit. `publication_status.json` indica `published`, `no_changes` o `retry_pending`. Una caída de red conserva los checkpoints y vuelve a intentar la publicación; una caída de Colab exige reabrir el cuaderno y ejecutar las celdas. Colab debe estar ejecutándose para procesar tesis nuevas.

Los resultados públicos están distribuidos por identificador en `data/analysis/records/`. Incluyen clasificación automática, modelo, fecha, huella del PDF y citas acotadas con página; excluyen texto completo, rutas locales y razonamiento interno. Las salidas nuevas no sustituyen resultados posteriores con un lote antiguo. La publicación actualiza únicamente archivos de análisis y conserva el catálogo remoto, incluso si Colab tiene una captura anterior. Los conflictos de rama se reintentan sin forzar la rama.

`analysis_snapshot.json` es la proyección compacta para gráficos y filtros. `analysis_manifest.json` contiene su SHA256. La web comprueba el manifiesto cada dos minutos con la pestaña visible, conserva filtros y conserva la última proyección válida si hay un fallo o una versión incompleta. Las evidencias se descargan al abrir el detalle. La fecha mostrada es la de publicación del lote, no una señal de que Colab sigue activo.

El ETL semanal vuelve a unir el registro persistente de análisis al reconstruir metadatos. Conserva citas y resultados; un cambio de metadatos relevantes o de política deja el resultado pendiente de reanálisis. También conserva los metadatos académicos previamente recuperados con URL de respaldo cuando la captura nueva no los ofrece; los marca `cached_metadata`. Si llegan metadatos académicos explícitos nuevos, estos sustituyen al bloque anterior. Si al volver a descargar se comprueba que la huella del PDF es la misma, un análisis compatible se reutiliza sin repetir inferencia. Un conflicto entre el commit del ETL y otro escritor puede hacer fallar la actualización semanal; no fuerza ni descarta resultados remotos y puede reintentarse desde Actions.

## Power BI y límites de interpretación

`powerquery/AnalysisResults_web.pq` importa `data/analysis_features.csv`. Relaciona `record_id` con `estrella/registros.registro_id` (uno a uno), manteniendo una sola dirección de filtro desde registros. No relaciones por título. Este CSV incluye dimensiones académicas, etiquetas disponibles, años documentados de ejecución y estados; el CSV legado de ocho columnas mantiene su contrato anterior.

La publicación inicial recupera 21 análisis del lote local previamente validado: cinco positivos y dieciséis negativos, con sus citas contrastadas contra el texto guardado. Hay dos fallos históricos marcados para reintento. No son los resultados de una sesión de Colab actualmente conectada. Todas las clasificaciones automáticas quedan pendientes de revisión. La regresión existente usa diez casos de conveniencia, sin revisión humana independiente, y conserva un falso negativo conocido; no demuestra exactitud sobre todo el catálogo. Una aplicación documentada en una tesis no prueba que siga operativa hoy ni que produzca el efecto atribuido. Véase [evaluación y límites](research_analysis.md).
