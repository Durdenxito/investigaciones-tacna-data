# Procesamiento progresivo y publicación desde Colab

Se mantiene Qwen2.5 7B y la misma lógica de análisis. Colab ejecuta el cálculo; no hace falta activar Ollama en el PC. Los pesos descargados se contrastan con las huellas de los modelos instalados en D: al generar el paquete.

La comprobación identifica el GGUF utilizado mediante `/api/show`, verifica tamaño y SHA256 de sus bytes y contrasta la plantilla de conversación cuando existe. El manifiesto puede incluir metadatos adicionales y su huella ya no se confunde con la de los pesos. Un cambio real del GGUF o la plantilla sigue bloqueando la ejecución. La validación de calidad en GPU sigue siendo obligatoria.

Si aparece el error de la versión anterior «Los pesos ... cambiaron», abre el notebook corregido y cambia `UPDATE_BUNDLE = False` a `UPDATE_BUNDLE = True` en la celda de subida del paquete. Ejecuta esa celda, selecciona el ZIP corregido y vuelve a ejecutar la celda de instalación/verificación. Esto sustituye solo el paquete; no borra checkpoints ni los modelos ya descargados en la VM. Al continuar con futuras sesiones, vuelve a dejarlo en `False`.

## Pasos

1. Abre <https://colab.research.google.com/github/Durdenxito/investigaciones-tacna-data/blob/main/colab/Investigaciones_Tacna_GPU.ipynb>. También puedes subir el notebook de esta carpeta.
2. En **Entorno de ejecución → Cambiar tipo de entorno de ejecución**, selecciona **GPU**.
3. Ejecuta las celdas en orden. Autoriza montar Drive cuando Colab lo solicite.
4. El paquete se actualiza automáticamente desde el repositorio público, contrastando su SHA256. Si no hay conexión, puedes usar `UPDATE_BUNDLE=True` y subir el ZIP manualmente. El paquete anterior y su validación se conservan para comprobar compatibilidad de checkpoints.
5. Espera la instalación, descarga de modelos y comprobación de que Qwen utiliza mayoritariamente la GPU. El notebook aborta si cambian los pesos esperados o la GPU no tiene suficiente capacidad.
6. Ejecuta la validación. Solo si supera los umbrales se habilita el procesamiento del catálogo. Es una prueba de regresión del cambio de hardware con las diez referencias existentes, no una nueva muestra independiente.
7. Para publicar automáticamente, crea en GitHub un token limitado a `Durdenxito/investigaciones-tacna-data`, con Contents: Read and write. Guárdalo como `GITHUB_TOKEN` en el panel de secretos (llave) de Colab y habilita el acceso del cuaderno. No lo pegues en código ni en el chat. Sin ese secreto el procesamiento funciona y guarda en Drive, pero no actualiza la web. Ejecuta la celda del catálogo. Trabaja hasta cuatro horas por invocación; puedes volver a ejecutar la celda para continuar. Una sola sesión debe escribir en esta carpeta de Drive a la vez.
8. Descarga `research_features.csv` y `research_evidence.csv` con la última celda, o búscalos en `Mi unidad/investigaciones_tacna_gpu`.

Colab no garantiza una GPU concreta ni una sesión ilimitada. Si la VM se desconecta, abre de nuevo el notebook y ejecuta las celdas en orden. Los resultados terminados se recuperan de Drive; el documento en curso puede repetirse. No se implementan mecanismos para eludir los límites del servicio. [Límites oficiales](https://research.google.com/colaboratory/faq.html).

## Chat con las investigaciones procesadas

La sección **6. Chat con las investigaciones procesadas** permite conversar con Qwen2.5 7B en el propio notebook. En una sesión nueva ejecuta primero el montaje de Drive y las secciones 1 y 2; puedes omitir la validación y el procesamiento del catálogo si solo vas a consultar. Detén o espera a que termine la celda 4 antes de usar el chat, para no compartir la GPU entre ambas tareas.

Ejecuta la celda de carga y después la conversación. Prueba «Compara la aplicación real documentada entre UPT y UNJBG», «Muéstrame investigaciones implementadas de ingeniería publicadas desde 2020» y luego «¿Y solo en UPT?». `/reiniciar` limpia el historial y `/salir` termina la conversación. Para incorporar resultados nuevos, vuelve a ejecutar la carga del chat. Se mantiene la conversación en memoria, sin escribirla en Drive ni en GitHub.

`research_data_store.py` descarga el catálogo, las categorías académicas y el snapshot de una misma revisión de GitHub, verifica la huella del snapshot e incorpora checkpoints de Drive cuando corresponden a la misma política y fuente. No modifica los archivos del ETL ni los checkpoints. La proyección SQLite es de solo lectura; las citas se cargan cuando se necesitan y se contrastan con la revisión del análisis y la huella del PDF. El chat no requiere un token de publicación.

`research_query_service.py` valida filtros y ejecuta consultas parametrizadas. Las cifras usan toda la población filtrada, no solo los ejemplos que caben en el contexto. La tasa usa positivos y negativos concluyentes; muestra por separado cobertura, pendientes, errores e insuficientes. Los filtros por aplicación seleccionan tesis sin cambiar artificialmente el denominador de esa tasa. La búsqueda temática inicial es por palabras de título, resumen y materias: no es una búsqueda semántica de todos los PDF.

`research_chat_service.py` clasifica la consulta mediante una ruta JSON validada. Las estadísticas se redactan con valores calculados en Python. Para tesis, el modelo solo selecciona IDs de evidencia y el código reproduce fragmentos guardados, con su página: no acepta afirmaciones libres ni referencias nuevas del modelo. Las preguntas conceptuales del proyecto usan definiciones revisadas; las ajenas al contexto o sin evidencia reciben una respuesta explícita de límite. Las citas guardadas no equivalen al texto íntegro de las tesis, ni las categorías pendientes a resultados negativos.

Esta sección funciona dentro de Colab, sin API pública ni túnel. Para probar el chat dentro del dashboard local, consulta el README principal y `scripts/research_chat_server.py --ram`. Las pruebas unitarias usan respuestas simuladas; la evaluación real en CPU/RAM se registra en `evaluation/chat_local/results.json`. Esa evaluación no sustituye una revisión independiente de los resultados ni mide la aceleración de esta versión en una GPU de Colab.

## Archivos persistentes y recuperación

Para corregir `/SymbolSetEncoding` en una sesión ya abierta, detén primero la celda del catálogo. Pega el contenido de `colab/apply_pdf_fix.py` en una celda nueva y ejecútala. Sube únicamente el archivo corregido `etl/thesis_document.py` cuando aparezca el selector. La celda actualiza el lector en memoria y en el ZIP guardado en Drive, sin borrar checkpoints. Después vuelve a ejecutar la celda 4: los fallidos se reintentan y los checkpoints compatibles se omiten.

El lector conserva `pypdf` en páginas compatibles y usa PyMuPDF cuando detecta `/SymbolSetEncoding` o un error de codificación. Cada página registra `text_status` para identificar su procedencia. Se mantienen los límites de tamaño, páginas y contenido descomprimido, y el rechazo de archivos cifrados. Los avisos de definiciones duplicadas de un diccionario son distintos del error de codificación y no necesariamente impiden procesar un PDF.

Drive guarda una clasificación con citas, páginas, huella del PDF, modelo y firma por documento, distribuida en subcarpetas. También guarda la validación y los CSV. Los PDF, el texto completo y los vectores se procesan en la VM y se eliminan después de confirmar el checkpoint. Esto reduce el almacenamiento y las operaciones pequeñas en Drive; los PDF necesarios para una nueva validación pueden descargarse otra vez.

Los errores se guardan en `errors/` y no reciben una clasificación inventada. Se reintentan en una sesión posterior. El notebook no importa automáticamente análisis antiguos de CPU como si estuvieran validados para GPU. Las salidas anteriores del PC permanecen en su sitio.

El paquete incluye código ETL, el modelo de datos público, dimensiones y diez referencias de prueba. Excluye Word, PDF, PBIX, credenciales y pesos del modelo. Para regenerarlo tras modificar el código:

```powershell
python colab/build_notebook.py
python colab/build_bundle.py
```

La configuración local sigue usando CPU y las rutas de D: por defecto. Las variables `THESIS_STORE`, `THESIS_OCR_DATA`, `THESIS_NUM_GPU`, `THESIS_NUM_THREADS` y `THESIS_RUNTIME_ID` permiten ejecutar en Colab. Cambiar código o configuración invalida una validación antigua; para volver a procesar localmente habría que validar de nuevo. La preparación no inicia ningún modelo local.

Se comprobaron las pruebas automatizadas y la sintaxis del notebook. **No se ejecutó en una GPU real de Colab**, por lo que no se ha medido todavía la aceleración ni se garantiza completar el catálogo en una sola sesión.


## Publicación y compatibilidad

Se publica por lotes aproximadamente cada cinco minutos y al cerrar la sesión. La publicación combina los resultados remotos con los nuevos por identificador y fecha, en un único commit sin forzar la rama. No reemplaza el catálogo con una copia vieja de Colab. Si hay un conflicto de rama, reintenta sobre el estado nuevo; si falla la red, conserva Drive y reintenta en el siguiente lote. `publication_status.json` informa el resultado.

El dashboard comprueba el manifiesto cada dos minutos mientras la pestaña está visible. Contrasta la huella del snapshot y conserva la última versión válida ante fallos. Los fragmentos de evidencia se descargan solo al abrir el detalle.

La versión de la política del clasificador se guarda separada del hardware. Una GPU nueva debe superar su validación antes de reutilizar checkpoints de la misma política y fuente. Para checkpoints antiguos sin ese campo, la migración solo se realiza si el paquete y el runtime anteriores permiten reconstruir exactamente la firma validada y el catálogo no cambió; si no puede demostrarlo, conserva el archivo sin relabelarlo y vuelve a analizarlo.

Se priorizan publicaciones recientes desde 2021. `priority_university='UPT'` o `'UNJBG'` cambia el orden, no elimina documentos de la otra universidad. Una descarga en segundo plano prepara el siguiente PDF mientras se analiza el actual; se mide por separado adquisición, OCR, recuperación e inferencia. No se promete un factor de aceleración sin medirlo en tu GPU.

La celda 4 completa finalidad, enfoque, aporte y periodo de ejecución cuando faltan en un checkpoint compatible o cambia su extractor. Usa un contexto propio de metodología y conserva la clasificación de aplicación si la huella del PDF coincide. Si el PDF cambió, vuelve a evaluar el documento. Los errores metodológicos se guardan y se reintentan en otra sesión; no se convierten en ausencia de evidencia ni descartan el análisis principal. El log distingue `categories=completed` y `categories=error`.

Para aplicar esta corrección, detén la celda 4 anterior, abre el notebook actualizado y ejecuta sus secciones en orden usando la misma carpeta de Drive. La preparación renueva las importaciones del proyecto para no ejecutar módulos viejos que seguían en memoria. La validación del runtime puede repetirse cuando cambia el código. Cada etiqueta publicada requiere cita y página verificadas; las dimensiones metodológicas mantienen revisión pendiente y todavía no tienen evaluación independiente de precisión.
