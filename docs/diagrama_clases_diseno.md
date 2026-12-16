# Diagrama de clases — fase de diseño

Este diseño describe el dashboard integrado UNJBG/UPT de la rama del modelo estrella. Incluye la extracción, la construcción del modelo y su consulta desde la web. Se divide en dos vistas para conservar la legibilidad: responsabilidades de software y entidades del contrato compartido.

## Responsabilidades y colaboración

![Diagrama de clases de diseño del dashboard](../documentos/latex/imagenes/clases_diseno.png)

[Abrir vector SVG](../documentos/latex/imagenes/clases_diseno.svg) · [Fuente editable PlantUML](../documentos/diagramas/clases_diseno.puml)

Los elementos con estereotipo «módulo» agrupan funciones ya implementadas. Cliente y Pagina sí son clases Python. Los DTO y las entidades representan diccionarios, filas y objetos JavaScript; el diagrama no afirma una conversión del sistema a orientación a objetos ni un MVC estricto. Los tipos y retornos documentan el diseño, aunque el código no tenga anotaciones de tipos.

| Elemento de diseño | Implementación y responsabilidad |
| --- | --- |
| DashboardWeb | web/app.js: descarga el modelo, conserva selección/página y actualiza indicadores, gráficos y tabla. Los eventos y el DOM son locales al navegador. |
| TacnaData | web/core.js: valida y reconstruye los registros del JSON, aplica filtros, calcula indicadores y valida enlaces. |
| RegistroVista | Objeto devuelto por fromStar: combina el registro y sus dimensiones con autores/materias para mostrar una fila por hecho. |
| Indicadores | Objeto devuelto por stats: total, applied, production y rate. |
| EjecutorETL | etl/research_pipeline.py: elige recolección o captura local y coordina construir/publicar. |
| Recolector | Funciones de etl/repository_metadata.py: completa ambas universidades y contrasta UPT contra su listado HTML. |
| Cliente | Clase de etl/repository_metadata.py: sesión HTTP, espera entre solicitudes, reintentos y timeout. |
| Pagina | Clase de etl/repository_metadata.py que hereda de HTMLParser; obtiene enlaces y filas de metadatos del HTML. |
| OaiPmh | etl/oai_metadata.py: paginación OAI-PMH y lectura del XML; recibe get como función para acceder a la red. |
| ModeloDatos | etl/research_model.py: normaliza, identifica, clasifica, construye tablas, valida referencias y publica salidas preparadas previamente. |
| ModeloEstrella | Estructura producida por construir; su proyección web conserva las claves y selecciona menciones de Tacna. |

## Entidades y cardinalidades

![Entidades y asociaciones del diseño](../documentos/latex/imagenes/clases_entidades.png)

[Abrir vector SVG](../documentos/latex/imagenes/clases_entidades.svg) · [Fuente editable PlantUML](../documentos/diagramas/clases_entidades.puml)

| Entidad de diseño | Tabla o colección |
| --- | --- |
| Universidad | dim_universidad.csv / universidades |
| Repositorio | repositorio.csv / repositorios |
| RegistroInvestigacion | dim_registro.csv / registros |
| HechoRegistro | fact_registro.csv / hechos |
| Anio | dim_anio.csv / anios |
| NivelMadurez | dim_madurez.csv / madurez |
| MencionAutor | dim_autor.csv / autores |
| Autoria | puente_registro_autor.csv / registro_autor |
| Materia | dim_materia.csv / materias |
| AsignacionMateria | puente_registro_materia.csv / registro_materia |

El grano es un registro identificado por Handle o URL canónica. Un registro tiene exactamente un hecho. Puede carecer de autores o materias; cada asociación referencia entidades existentes y sus claves compuestas impiden repetir un par. Una mención de autor pertenece a una posición de un registro: no se fusionan personas por compartir nombre. Las materias sí se reutilizan entre registros.

El catálogo guarda procedencia y fechas originales; la proyección JSON omite parte de la auditoría para reducir transferencia. Power BI utiliza los CSV relacionados del mismo modelo. El diagrama muestra asociaciones, no prescribe direcciones de filtros de Power BI: estas se documentan en guia_estrella.md.

## Límites y decisiones

- Web y ETL se ejecutan por separado y se comunican mediante archivos publicados. El navegador no invoca funciones Python ni consulta SQLite directamente.
- Las dos universidades usan el protocolo OAI-PMH; UPT añade verificación y recuperación de fichas HTML. Ese complemento es una decisión de extracción, no una transición de estados de una entidad.
- Los errores de fuente o integridad abortan la actualización. La documentación automatizada y Power BI son consumidores de las salidas, no clases de dominio del dashboard.
- El estado de la interfaz (loaded, page y selected) no implica que se haya implementado el patrón State.

El workflow documental ya renderiza los PNG de documentos/diagramas/*.puml. También genera los SVG de estas dos vistas y los incluye en los artefactos. FD04 incorpora ambos diagramas y esta distinción entre módulos y entidades.
