# Documentos académicos — Dashboard de investigación

La versión actual integra UNJBG y UPT mediante catálogo normalizado y estrella compartida con la web. FD04 incluye `{{MODELO_DATOS}}`: el generador inserta el diccionario y la cobertura producidos desde `data/manifest.json`.

Antes de regenerar: `python documentos/actualizar_modelo.py`, renderizar PlantUML, `python documentos/generar.py` y `python documentos/verificar.py`. El workflow `.github/workflows/documentacion.yml` instala Python y TeX, genera los seis Word/PDF, los valida y adjunta artefactos. En main crea el commit; en pull requests no escribe en la rama.

FD04 incorpora los diagramas de arquitectura de datos, carga periódica e infraestructura Azure. FD05 incorpora las seis vistas del dashboard y un ejemplo con año, mes y día. Sus imágenes se capturan del sitio con una presentación adaptada al documento y con conteos comprobados contra el mismo JSON y funciones JavaScript de la web.

Para regenerar las capturas: `npm ci --prefix documentos --ignore-scripts`, `npm exec --prefix documentos -- playwright install chromium` y `node documentos/capturar_reportes.cjs`, antes de generar los Word/PDF. Playwright está fijado en package-lock.json; es una herramienta documental y no una dependencia del sitio. En Linux CI se instala Chromium con `--with-deps`. `documentos/reportes_web.json` registra filtros y hashes; verificar.py rechaza capturas de otra versión del código o de los datos.

Linux usa Liberation Sans si Arial no está instalada. Los cortes del 10/10/2026 conservados en los informes son antecedentes históricos; la cobertura vigente está en FD04 y `docs/modelo_datos.md`.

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
