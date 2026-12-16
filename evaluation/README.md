# Evaluación del análisis de aplicación documentada

Fecha de trabajo: 3 de diciembre de 2026. Se evalúa la detección de **aplicación de la intervención principal en un contexto real**, no las facultades, las demás dimensiones semánticas ni el uso actual de una solución.

## Referencias y separación de muestras

Las referencias se elaboraron leyendo metodología, resultados y conclusiones de PDF públicos de UPT y UNJBG. `review_pages` usa páginas físicas del PDF y `review_rationale` explica la decisión. La revisión la hizo el asistente: **no es una evaluación humana independiente**.

- `sample_manifest.json` y `review_cases.json`: 20 documentos iniciales. Una referencia ambigua se conserva sin etiqueta binaria. Sus divisiones originales se mantienen para reproducir los experimentos, pero toda la muestra pasó a desarrollo después de utilizar sus errores para ajustar el modelo.
- `final_sample_manifest.json` y `final_review_cases.json`: 10 documentos nuevos, cinco por universidad y cinco por clase. La prueba `candidate-v6` falló. Esta muestra también pasó a desarrollo; repetirla después de corregir esos errores no sería validación independiente.
- `third_sample_manifest.json` y `third_review_cases.json`: otras 10 tesis, cinco por universidad y cinco por clase, reservadas antes de ejecutar el clasificador sobre ellas. Las etiquetas se decidieron por el PDF, no por el título: el sistema web UPT/4781 declara expresamente que no se implementó, mientras que el trabajo UNJBG/3084 sobre percepciones también documenta un programa aplicado a escolares.

La selección es dirigida para cubrir casos difíciles, no una muestra aleatoria del catálogo. El porcentaje de aciertos no se puede generalizar a las 7.683 investigaciones. Una muestra de diez casos ofrece poca precisión estadística, incluso si todos salen bien.

## Errores observados

| Experimento | Alcance | TP | TN | FP | FN | Abstenciones | Precisión positivos | Recuperación positivos | Acierto global |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `candidate-v4`, primera muestra reservada | Pipeline completo, 10 tesis | 3 | 4 | 0 | 3 | 0 | 100 % | 50 % | 70 % |
| `candidate-v6`, segunda muestra reservada | Pipeline completo, 10 tesis nuevas | 5 | 1 | 4 | 0 | 0 | 55,6 % | 100 % | 60 % |
| `candidate-v7`, tercera muestra reservada | Pipeline completo, otras 10 tesis nuevas | 4 | 5 | 0 | 1 | 0 | 100 % | 80 % | 90 % |

La primera versión omitió aplicaciones reales en una granja, colegios y un programa de riego. Al recuperar esos casos, la siguiente versión se volvió demasiado permisiva: tomó un entrenador PLC, correlaciones de motivación, cultivos in vitro y encuestas tributarias como aplicación real. Ambas versiones quedaron rechazadas.

La corrección posterior añade una comprobación separada de **uso por los destinatarios o ejecución en campo**, aplicada a candidatos positivos. Esta comprobación recibe los fragmentos originales sin la conclusión inicial, exige evidencia propia y distingue funcionamiento físico de adopción. También se reforzó la segmentación de capítulos y se limitó el tiempo de OCR por página. Las citas se recuperan por identificadores, sin permitir al modelo inventar texto citado.

La tercera prueba terminó y superó los umbrales: cobertura 100 %, citas coincidentes con el texto extraído 100 % y ningún fallo de ejecución. La firma validada es `a5e8dedd326ee947c7f04851088dc6cc3533161b527c1a186737d02d0755defd`. Resultados completos: [candidate-v7/holdout/full/metrics.json](results/candidate-v7/holdout/full/metrics.json).

**Error pendiente:** UNJBG/3084 fue un falso negativo. Aunque la tesis documenta mindfulness aplicado a 26 escolares, la comprobación final se concentró en las percepciones docentes y descartó la aplicación. Las páginas 74–78, 112 y 127 sustentan la referencia positiva. La recuperación incluyó principalmente percepciones y conclusiones y omitió procedimientos importantes de la intervención. No se cambió el código ni se corrigió artificialmente la puntuación después de observar este error. El resultado automático conserva su clasificación y estado de revisión pendiente; no debe confundirse con la referencia del PDF.

La aceptación es preliminar y se limita a las etiquetas generales. La prueba de diez casos no certifica una precisión de 100 % para el catálogo ni una detección completa de todas sus intervenciones.

Los experimentos iniciales con paquetes de páginas, incluyendo `baseline`, se conservan en `results/`. No deben compararse como si midieran el pipeline completo. Las pruebas de desarrollo sobre evidencia ya recuperada tampoco sustituyen la prueba final de descarga, lectura, recuperación y decisión.

## Métricas y aceptación

- TP: aplicación documentada detectada correctamente.
- TN: caso sin aplicación documentada clasificado correctamente.
- FP: se afirma aplicación documentada cuando la referencia no la acredita.
- FN: una aplicación documentada recibe una clasificación negativa.
- Abstención: evidencia insuficiente o fallo. No cuenta como TN ni como acierto.

`precision_real = TP / (TP + FP)` y `recall_real = TP / (TP + FN + abstenciones positivas)`. `binary_accuracy` incluye todos los casos de referencia clara en el denominador. `coverage` mide la proporción con una decisión concluyente. Una precisión sin positivos predichos se registra como `null`, no como 100 %.

El control exige precisión ≥90 %, recuperación ≥75 %, cobertura ≥80 %, acierto global ≥85 % y citas verificadas al 100 %. Debe haberse completado la muestra y publicado únicamente etiquetas generales. Las categorías finas de madurez no están validadas. Verificar una cita literal no demuestra que su interpretación sea correcta.

## Reproducción y trazabilidad

```powershell
python -m unittest discover -s tests -v
node tests/test_web.cjs
python etl/thesis_evaluation.py --references evaluation/third_review_cases.json --version candidate-v7 --split holdout --scope full --model qwen2.5:7b-instruct --write-gate
```

Utilizar un nombre de versión nuevo para un experimento con código o referencias distintos. `experiment.json` fija la firma del código/modelos y el SHA256 de las referencias. El evaluador rechaza cachés incompatibles y comprueba al terminar que el código no haya cambiado durante la ejecución.

Cada resultado conserva la huella del PDF, las páginas, el alcance de lectura, la firma del procesamiento, el modelo, las decisiones y las citas recuperadas. Los PDF, texto completo, OCR y vectores permanecen en `D:/Ollama/catalog`. El generador lee fragmentos semánticos de un índice de todo el texto extraído; **no se afirma que lea cada página exhaustivamente**.

`quality_gate.json` registra la última aceptación o rechazo. `results/<versión>/holdout/full/metrics.json` contiene los conteos y el resultado de cada caso. Una firma diferente invalida el permiso del trabajador para recorrer el catálogo; no hay opción de forzarlo.

Una vez aprobada una versión, `scripts/start_catalog_processing.ps1` inicia el lote local reanudable. El estado efectivo del lote se consulta en `data/catalog_processing_summary.json`. Los resultados automáticos conservan `review_status=pending`.

## Recorrido iniciado

El 3 de diciembre de 2026 se inició el trabajador sobre las **7.683 investigaciones que mencionan Tacna**. Se verificó la primera tesis nueva fuera de la muestra, `hdl:20.500.12510/3726`: descarga, análisis, checkpoint y exportación de citas completados. La comprobación inicial dejó 11 análisis exportados, incluidos los diez de validación, y 44 filas de evidencia. El lote continúa en segundo plano; estas cifras son una fotografía del arranque.

El progreso vivo está en `data/catalog_processing_summary.json` y los registros en `D:/Ollama/catalog/worker.*.log`. Con el modelo de 7B en CPU, el recorrido completo puede tardar días y requiere el equipo y Ollama encendidos. Repetir el comando de arranque detecta al trabajador activo; después de una interrupción reanuda checkpoints con la firma vigente. La reanudación tras una interrupción no se ha probado aquí sobre todo el catálogo.
