## Dashboard de investigaciones sobre Tacna

La implementación actual integra UNJBG y UPT. Conserva un catálogo normalizado y publica una estrella para web y Power BI. `data/manifest.json` declara la cobertura; UNJBG histórica no se presenta como catálogo completo.

La web incluye seis reportes: panorama, evolución temporal, universidades, madurez, temas y catálogo. Comparten filtros de universidad, año, mes, día, madurez y búsqueda. Mes y día se habilitan con los datos disponibles, sin completar artificialmente las fechas parciales.

- Modelo y diccionario: [docs/modelo_datos.md](docs/modelo_datos.md).
- Web, consultas M y relaciones: [docs/guia_estrella.md](docs/guia_estrella.md).
- Reproducción sin red: `python etl/main_oaipmh.py --desde-json data/origen.json`.
- Documentos automáticos: workflow `Generar documentacion`.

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

### Comprobar el codigo

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
node tests/test_web.cjs
```

Para ejecutar el ETL localmente: `python etl/main_oaipmh.py`.
Para ver el sitio localmente: `python -m http.server 8765 --bind 127.0.0.1` y abrir `http://127.0.0.1:8765/web/`.

## Documentación completada — Dashboard de investigación

Los seis Word FD01 a FD06 están completados con los datos del curso y sus diagramas. Los PDF se encuentran en [documentos/pdf/](documentos/pdf/). Las fuentes XeLaTeX, imágenes PNG, diagramas PlantUML y plantillas originales están en [documentos/](documentos/README.md).

Curso: Inteligencia de negocios. Docente: Patrick Cuadros Quiroga. Integrante: Enzo Leonel Laqui Luyo (2022073907). Las estimaciones de presupuesto y cronograma están identificadas como referenciales, sin atribuir gastos o aprobaciones no documentados.
