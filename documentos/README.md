# Documentos académicos — Dashboard de investigación

Los seis Word de la raíz se completaron conservando las portadas de sus plantillas. Los PDF se generan con XeLaTeX: A4, Arial, márgenes laterales de 3 cm y verticales de 2,5 cm, escudo UPT, control de versiones e índice. La composición de Word y LaTeX puede diferir en los saltos de línea y página.

- `contenido/`: texto editable de FD01 a FD06.
- `datos_portada.json`: proyecto, curso, docente, estudiante y fecha.
- `latex/`: seis fuentes `.tex` e imágenes PNG incluidas con `includegraphics`.
- `diagramas/`: fuentes PlantUML `.puml` de las imágenes.
- `pdf/`: seis PDF compilados desde LaTeX.
- `plantillas/`: originales Word, conservados para regenerar sin perder el formato de portada.

## Regenerar

Se necesita Python con `python-docx` y Pillow, XeLaTeX (MiKTeX o TeX Live) con los paquetes declarados en los `.tex`, fuente Arial y Java con PlantUML. Estas dependencias son de documentación, no del ETL.

```powershell
java '-Djava.awt.headless=true' -jar '<ruta a plantuml.jar>' -charset UTF-8 -tpng -o '../latex/imagenes' 'documentos/diagramas/*.puml'
python documentos/generar.py
```

El generador produce los Word completados en la raíz y compila cada PDF dos veces para resolver el índice. El índice Word lista las secciones sin números de página; el índice PDF tiene enlaces y paginación calculados por LaTeX.

Las cifras corresponden al corte 10/10/2026. Los costos y el cronograma son referenciales; no representan pagos, horas ni fechas reales de ejecución. Las señales de madurez no acreditan despliegues. No se incluyen aprobaciones o firmas inventadas.

El análisis económico de FD01 plantea un escenario académico hipotético de tres años: S/ 820 de inversión, cinco horas mensuales de ahorro valorizadas a S/ 15, una hora mensual de mantenimiento y descuento supuesto del 10% anual. FD05 y FD06 resumen los mismos resultados. VAN, TIR y B/C se calculan sobre tiempo valorizado, no sobre ingresos comprobados. `python documentos/verificar.py` comprueba los cálculos y los documentos generados.
