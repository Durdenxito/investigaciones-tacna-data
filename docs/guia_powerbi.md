# Investigaciones de Tacna — configuracion en Power BI

La unica fuente es el repositorio academico de la UNJBG, universidad de Tacna. GitHub se utiliza para alojar el CSV y ejecutar la actualizacion; no se consultan repositorios de software.

Solo se incluyen investigaciones que mencionan la palabra **Tacna** en el titulo, resumen o materias, sin distinguir mayusculas. Pertenecer a la UNJBG no basta para entrar en el dataset. Este filtro identifica menciones textuales; no certifica que el estudio se haya realizado en Tacna.

## 1. Conectar ahora en Power BI Desktop

El archivo para importar es `data/investigaciones_tacna.csv`.

1. Abrir **Power BI Desktop > Obtener datos > Consulta en blanco**.
2. En Power Query, abrir **Editor avanzado**.
3. Reemplazar el contenido por el codigo de [`powerquery/Investigaciones.pq`](../powerquery/Investigaciones.pq). La ruta local ya corresponde a este proyecto; cambiar `RutaCsv` si se mueve la carpeta.
4. Nombrar la consulta **Investigaciones**. Este nombre debe coincidir con las medidas DAX.
5. Seleccionar **Cerrar y aplicar**.

La consulta lee CSV UTF-8, promueve los encabezados y aplica estos tipos:

| Columna | Tipo |
|---------|------|
| `titulo`, `autores`, `abstract`, `enlace`, `materias`, `universidad`, `nivel_madurez` | Texto |
| `anio` | Numero entero |

Tambien se puede importar con **Obtener datos > Texto/CSV**, seleccionar el archivo, elegir delimitador **coma** y codificacion **UTF-8**, y renombrar la tabla a **Investigaciones**. [Conector Texto/CSV de Microsoft](https://learn.microsoft.com/es-es/power-query/connectors/text-csv).

## 2. Agregar las medidas

En **Modelado > Nueva medida**, crear por separado cada medida de [`dax/medidas_powerbi.dax`](../dax/medidas_powerbi.dax).

| Medida | Uso |
|--------|-----|
| `Total_Investigaciones` | Total de investigaciones |
| `Investigaciones_Implementadas` | Clasificadas como Prototipo / Piloto o En Produccion |
| `Tasa_Implementacion_%` | Proporcion implementada; seleccionar formato Porcentaje |
| `En_Produccion_Directa` | Clasificadas como En Produccion |
| `Total_Por_Universidad` | Conteo por universidad |

`nivel_madurez` es una clasificacion automatica por palabras del resumen, no una verificacion del despliegue real. `anio` toma la fecha de publicacion sin hora informada por UNJBG, descartando las fechas de carga al repositorio. Solo se incluyen registros con un anio de publicacion valido.

## 3. Armar el informe

Propuesta: un informe con dos paginas, usando las columnas y medidas existentes.

### Pagina 1 — Panorama de investigaciones sobre Tacna

Objetivo: conocer el volumen de investigaciones, su evolucion y las senales de aplicacion que aparecen en los resumenes.

| Ubicacion | Visual | Campos / medida | Que muestra |
|-----------|--------|-----------------|-------------|
| Arriba | Tarjeta: Investigaciones | `Total_Investigaciones` | Total bajo los filtros activos |
| Arriba | Tarjeta: Senales de aplicacion | `Investigaciones_Implementadas` | Resumenes clasificados como Prototipo / Piloto o En Produccion |
| Arriba | Tarjeta: Porcentaje con senales | `Tasa_Implementacion_%` | Proporcion de esos registros; formato porcentaje con dos decimales |
| Arriba | Tarjeta: Senales de produccion | `En_Produccion_Directa` | Resumenes clasificados como En Produccion |
| Centro izquierda, mayor ancho | Columnas: Investigaciones por anio | Eje X: `anio`; eje Y: `Total_Investigaciones` | Volumen de publicaciones por anio |
| Centro derecha | Barras horizontales: Madurez estimada | Eje Y: `nivel_madurez`; eje X: `Total_Investigaciones` | Comparacion entre las tres clasificaciones |
| Franja superior | Segmentadores | `anio` y `nivel_madurez` | Filtrar la pagina |

Ordenar los anios de menor a mayor y elegir **No resumir** para `anio` en el eje. Activar etiquetas de datos en las barras. Las columnas permiten comparar periodos y las barras acomodan los nombres de las categorias. [Tipos de visualizaciones de Microsoft](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-types-for-reports-and-q-and-a).

En la descarga del 10 de octubre de 2026, sin filtros adicionales, las tarjetas deberian mostrar **4.016**, **31**, **0,77 %** y **7**, respectivamente. Estos valores sirven para comprobar la configuracion inicial; cambiaran al actualizar el dataset.

Agregar debajo del titulo: **Fuente: UNJBG. Seleccion por mencion de Tacna en titulo, resumen o materias. Madurez estimada automaticamente.** El anio 2026 esta incompleto y debe indicarse al interpretar la tendencia. Una caida de publicaciones no demuestra una caida de la investigacion regional: este informe representa lo disponible en esta fuente.

### Pagina 2 — Explorar las investigaciones

Objetivo: encontrar los estudios que explican los indicadores y abrir su documento original.

| Ubicacion | Visual | Configuracion |
|-----------|--------|---------------|
| Arriba | Segmentadores | `anio` y `nivel_madurez`, sincronizados con la pagina 1 |
| Arriba | Tarjeta: Resultados | `Total_Investigaciones` |
| Centro, ancho completo | Tabla de detalle | `titulo`, `autores`, `anio`, `materias`, `nivel_madurez`, `enlace` |
| Panel de filtros | Filtro de texto | `titulo`: filtro avanzado **contiene** para buscar un tema |

Ordenar la tabla por `anio` descendente. Activar ajuste de texto para los titulos y darles el mayor ancho. Incluir `abstract` como columna adicional si se necesita leer el resumen; conservarlo fuera de la tabla inicial para facilitar la lectura. Para revisar posibles aplicaciones, seleccionar **Prototipo / Piloto** o **En Produccion** en el segmentador y contrastar el resumen con el documento.

### Estilo y alcance

- Lienzo 16:9, fondo claro, texto oscuro y titulos que expliquen lo que mide cada visual.
- Colores consistentes: gris para Teorico, azul para Prototipo / Piloto y verde oscuro para En Produccion. Mantener etiquetas de texto para que el color no sea la unica pista.
- Las tarjetas y graficos deben responder a los mismos filtros. Al seleccionar una barra o un anio, comprobar que el resto de los visuales responde.
- Mantener visibles la fuente y el criterio de seleccion. Usar las etiquetas **senales** y **madurez estimada**, porque las medidas no prueban implementaciones reales.

Con los datos actuales no propongo un mapa por distrito: no hay ubicaciones estructuradas. Tampoco un ranking por universidad, pues solo existe UNJBG. Un ranking de temas o autores individuales requeriria separar los valores de `materias` o `autores` en filas y ajustar el modelo para no duplicar el conteo de investigaciones.

Seleccionar la columna `enlace` y establecer **Categoria de datos > URL web** para abrir la investigacion desde la tabla. No se necesitan relaciones entre tablas: hay una sola tabla.

Guardar el informe como `.pbix`.

## 4. Actualizar los datos locales

Desde la raiz del proyecto:

```sh
python -m pip install -r requirements.txt
python etl/research_pipeline.py
```

En este equipo, si el comando `python` abre Microsoft Store, usar el ejecutable instalado:

```powershell
& "$env:LOCALAPPDATA/Python/bin/python.exe" etl/research_pipeline.py
```

Luego pulsar **Actualizar** en Power BI Desktop. Si la extraccion falla o no obtiene registros validos, el ETL termina con error y conserva el CSV anterior.

## 5. Dashboard publico y actualizacion automatica

El repositorio del proyecto `UPT-FAING-EPIS/si885-2026-ii-si885-2026-ii-proyecto-group-9` es privado. Para consumir el CSV sin credenciales se publica solo el dataset y su ETL en [Durdenxito/investigaciones-tacna-data](https://github.com/Durdenxito/investigaciones-tacna-data).

Flujo: **UNJBG → GitHub Actions → CSV publico → refresco de Power BI Service → informe publico**. El repositorio de documentos permanece privado.

### 5.1. Cambiar el PBIX existente de archivo local a Web

1. Abrir `ProyectitoIN.pbix` en Power BI Desktop.
2. Ir a **Transformar datos** y seleccionar la consulta existente **Investigaciones**.
3. Abrir **Editor avanzado** y reemplazar todo el codigo por [`powerquery/Investigaciones_web.pq`](../powerquery/Investigaciones_web.pq).
4. Mantener el nombre **Investigaciones** y sus ocho columnas para conservar las medidas y visuales.
5. Cuando solicite credenciales para `https://raw.githubusercontent.com`, elegir **Anonimo**. Si solicita nivel de privacidad, elegir **Publico**.
6. Pulsar **Cerrar y aplicar**, comprobar las dos paginas y guardar el PBIX.

URL publica del CSV:

```text
https://raw.githubusercontent.com/Durdenxito/investigaciones-tacna-data/main/data/investigaciones_tacna.csv
```

Esta consulta ya no lee `C:\...`. Al usar exclusivamente este origen Web accesible desde Power BI Service, no se necesita la puerta de enlace del equipo. No agregar tokens de GitHub al codigo M. [Origen Web y actualizacion en Power BI](https://learn.microsoft.com/en-us/power-bi/connect-data/refresh-data).

### 5.2. Actualizacion del CSV en GitHub

El repositorio publico tiene el workflow **Actualizar Investigaciones Tacna**:

- Corre los domingos a las **00:17 de Peru** (05:17 UTC).
- Corre cuando cambia el codigo del ETL en `main`.
- Se puede lanzar desde **Actions > Actualizar Investigaciones Tacna > Run workflow > main**.
- Ejecuta cuatro pruebas, descarga la fuente, aplica el filtro de Tacna y publica el CSV si cambio.
- Si la extraccion falla o no hay registros validos, no publica un reemplazo del CSV.

Revisar **Actions** para verificar que termine correctamente. El cron solo funciona desde la rama predeterminada y puede tener demoras. En repositorios publicos GitHub puede desactivarlo tras 60 dias sin actividad; reactivarlo desde Actions si sucede. [Workflows programados de GitHub](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

### 5.3. Publicar el informe y programar el refresco

1. En Power BI Desktop, iniciar sesion y elegir **Inicio > Publicar**.
2. Seleccionar el area de trabajo disponible y abrir el informe en Power BI Service.
3. En el area de trabajo, localizar el **modelo semantico** asociado al informe y abrir **Configuracion**.
4. En **Credenciales del origen de datos**, configurar el origen Web con autenticacion **Anonima**, privacidad **Publico**. Segun la interfaz, puede aparecer en **Conexiones de puerta de enlace y nube**; asociarlo a la conexion Web correspondiente.
5. Ejecutar **Actualizar ahora** y verificar el historial de actualizaciones.
6. Activar **Actualizacion programada**: frecuencia semanal, **lunes a las 12:00**, zona horaria **UTC-5 / Lima**.

GitHub actualiza el CSV y Power BI actualiza su modelo por separado. Cambiar el CSV no refresca automaticamente el informe si no se configura este segundo horario. La programacion depende de la licencia y capacidad disponibles en tu cuenta. [Actualizacion de modelos en Power BI](https://learn.microsoft.com/en-us/power-bi/connect-data/refresh-data).

### 5.4. Obtener el enlace publico sin inicio de sesion

1. Abrir el **informe** en Power BI Service.
2. Elegir **Archivo > Insertar informe > Publicar en la web (publico)**.
3. Crear el codigo de insercion y confirmar la publicacion de los datos.
4. Copiar el enlace publico y agregarlo al README del repositorio del proyecto. El iframe que genera Power BI tambien sirve para insertarlo en una pagina web.
5. Abrir el enlace en una ventana privada para comprobar que no requiere iniciar sesion.

**Publicar** desde Desktop carga el informe en tu cuenta; **Publicar en la web** genera el acceso publico. Los visitantes no necesitan cuenta de Power BI. Se necesita licencia de Power BI para publicar desde Mi area de trabajo y Pro o Premium por usuario para otras areas de trabajo, y el administrador debe habilitar **Publicar en la web**. Si no aparece la opcion, solicitar su habilitacion al administrador del tenant. [Publicar en la web: requisitos y pasos](https://learn.microsoft.com/en-us/power-bi/collaborate-share/service-publish-to-web).

Esta modalidad hace accesibles el informe y los datos subyacentes del modelo. Comprobar que el modelo contenga unicamente los datos academicos que se desea publicar. Los cambios pueden tardar alrededor de una hora en verse por la cache del informe publico. La madurez sigue siendo una estimacion por palabras del resumen.

## 6. Version web publica en GitHub Pages

El dashboard tambien se publica en:

**https://durdenxito.github.io/investigaciones-tacna-data/**

Tiene dos paginas: **Panorama** y **Explorar investigaciones**. Los filtros de anio, madurez y busqueda se comparten entre ambas. La tabla incluye paginacion, resumenes y enlaces al documento original.

El sitio descarga el CSV publico al abrirse. Cuando el ETL semanal actualiza el archivo, basta con recargar el sitio para consultar los datos nuevos. No necesita Power BI Service, una licencia de Power BI, un tunel ni mantener este equipo encendido. Si la descarga falla, muestra un error y permite reintentar.

Codigo local: `web/`. Codigo publicado: carpeta `docs/` del repositorio `Durdenxito/investigaciones-tacna-data`. GitHub Pages esta configurado para publicar desde `main`, carpeta `/docs`. Al cambiar el sitio, subir los archivos web a esa carpeta del repositorio publico. Los documentos del repositorio del proyecto siguen privados.

Para comprobar el sitio localmente:

```sh
node tests/test_web.cjs
python -m http.server 8765 --bind 127.0.0.1
```

Abrir `http://127.0.0.1:8765/web/`. Esta version reconstruye los indicadores a partir del CSV y no modifica el archivo `.pbix`.
