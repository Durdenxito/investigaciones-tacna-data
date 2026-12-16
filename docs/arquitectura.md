# Arquitectura del sistema

## Diagrama de flujo

```
[Repositorio academico UNJBG - Tacna]
     |  (OAI-PMH / XML)
     v
[GitHub Actions (Cron)]
  Ejecuta ETL OAI-PMH (Python)
     |
     v
[data/investigaciones_tacna.csv]
  Commit al repositorio publico de datos
     |
     v
[Power BI Service]
  Conector Web + Refresh programado
```

El dataset contiene unicamente investigaciones de la UNJBG que mencionan la palabra Tacna en el titulo, resumen o materias, sin distinguir mayusculas. GitHub aloja el codigo y el CSV; no se consulta su API para obtener proyectos de software. El filtro se aplica en `transformOaipmhData` antes de generar el CSV.

El ETL y el CSV se publican en `Durdenxito/investigaciones-tacna-data`. Los documentos del proyecto permanecen en el repositorio privado `UPT-FAING-EPIS/si885-2026-ii-si885-2026-ii-proyecto-group-9`. Power BI consume el CSV publico mediante `powerquery/Investigaciones_web.pq`. La actualizacion del modelo y la publicacion en la web se configuran en Power BI Service.

## Componentes

| Componente              | Tecnologia           |
|-------------------------|----------------------|
| Extraccion DSpace UNJBG | Python + requests + OAI-PMH |
| Transformacion          | pandas               |
| Clasificacion           | regex heuristica     |
| Orquestacion            | GitHub Actions       |
| Almacenamiento          | CSV en GitHub        |
| Visualizacion           | Power BI Service     |

## Workflows de GitHub Actions

| Workflow                          | Archivo                                  | Frecuencia        |
|-----------------------------------|------------------------------------------|--------------------|
| ETL Investigaciones DSpace        | `.github/workflows/actualizar_investigaciones.yml` | Domingo 05:17 UTC (00:17 Peru), cambios de codigo o manual |

## Ejecucion local

Desde la raiz del proyecto:

```sh
pip install -r requirements.txt
python etl/research_pipeline.py
```

Los endpoints academicos se configuran en `etl/config.json`. El resultado se guarda en `data/investigaciones_tacna.csv`, la misma ruta que publica el workflow y consume Power BI.

Para importar el CSV local ya generado en Power BI Desktop, usar `powerquery/Investigaciones.pq` y seguir `docs/guia_powerbi.md`. La consulta aplica los tipos y el nombre de tabla esperado por las medidas DAX.
