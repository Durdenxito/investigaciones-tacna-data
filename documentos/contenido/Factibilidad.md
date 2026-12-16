# 1. Descripción del Proyecto
## 1.1. Nombre del proyecto
Dashboard de investigación. Proyecto académico de Inteligencia de negocios, Universidad Privada de Tacna, Facultad de Ingeniería, Escuela Profesional de Ingeniería de Sistemas.
## 1.2. Duración del proyecto
Se adopta un plan referencial de cuatro semanas para una entrega académica acotada, utilizando la implementación disponible. No constituye un registro retrospectivo de fechas, asistencia ni duración real del desarrollo completo.
## 1.3. Descripción
La solución integra investigaciones de UNJBG y UPT que mencionan Tacna en título, resumen o materias. Reúne referencias, procedencia académica y temas; permite comparar periodos y consultar evidencia sobre aplicación. El catálogo se actualiza mediante un ETL y la revisión de tesis se incorpora progresivamente. El sitio web presenta seis vistas; el chat local trabaja con datos y pasajes ya procesados. Power BI se conserva como consumidor complementario.
La selección por mención no demuestra lugar de ejecución. La finalidad aplicada no acredita una aplicación realizada, y la clasificación automática no certifica operación actual ni calidad científica. El alcance y las reglas se detallan en SRS; los componentes implementados, en SAD.
## 1.4. Objetivos
### 1.4.1. Objetivo general
Facilitar la consulta y comparación de investigaciones de ambas universidades vinculadas con Tacna y el examen del sustento disponible sobre su aplicación.
### 1.4.2. Objetivos Específicos
- Integrar referencias sin duplicar investigaciones por sus autores o temas.
- Organizar procedencia académica, categorías y periodos conservando los datos no identificados.
- Diferenciar revisión pendiente, error, evidencia insuficiente y resultado concluido.
- Ofrecer gráficos, filtros, fichas, descarga y ayuda de consulta con límites explícitos.
- Mantener una publicación válida y conservar las revisiones terminadas al reanudar el procesamiento.
# 2. Riesgos
| Riesgo | Efecto | Tratamiento |
| --- | --- | --- |
| Interrupción o cambio de una fuente | Catálogo incompleto o extracción fallida. | Completar ambas fuentes antes de publicar y conservar el conjunto anterior. |
| Datos académicos ausentes | Comparaciones con cobertura desigual. | Mostrar desconocidos y usar únicamente correspondencias verificadas. |
| Documento ilegible o evidencia parcial | Conclusión de aplicación incierta. | Recuperación alternativa, revisión de evidencia y estado insuficiente cuando corresponda. |
| Disponibilidad limitada de GPU o sesión Colab | Retraso del análisis documental. | Checkpoints, reanudación y separación entre captura semanal y revisión de tesis. |
| Cambios de código o modelos | Resultados incompatibles con la evaluación. | Firmas de configuración y validación antes de continuar. |
| Confusión entre finalidad y ejecución | Lectura incorrecta de gráficos o tasas. | Mantener dimensiones separadas y mostrar cobertura y sustento. |
| Publicación pública del chat sin adaptación | Exposición de una superficie prevista solo para uso local. | Mantener el alcance local hasta implementar y comprobar el despliegue público. |
# 3. Análisis de la Situación actual
## 3.1. Planteamiento del problema
La consulta separada de repositorios no produce por sí sola comparaciones consistentes de facultades, temas y periodos. Las expresiones del resumen pueden referirse a una propuesta y no a una aplicación. Se necesita organizar la información y permitir volver a la fuente para contrastarla, distinguiendo el catálogo completo de la porción documentalmente revisada.
## 3.2. Consideraciones de hardware y software
La implementación utiliza Python, un navegador, GitHub Actions y GitHub Pages para catálogo y consulta. El análisis añade extracción de PDF, OCR y modelos mediante Ollama; puede ejecutarse en Colab con GPU o en un entorno local disponible. La inferencia local con Qwen demanda más memoria y tiempo que el sitio estático. Se reutilizan equipo y pesos existentes; el alcance no incluye compra ni puesta en marcha de infraestructura Azure.
# 4. Estudio de Factibilidad
La evaluación toma como evidencia el código, artefactos de datos, pruebas guardadas y capturas verificadas de la entrega. No atribuye aprobación al docente ni a las universidades. El informe final identifica el corte de cada conjunto de datos, evitando presentar una captura histórica como cobertura actual completa.
## 4.1. Factibilidad Técnica
Existe un flujo de captura para ambas universidades, complemento HTML de UPT, normalización, modelo relacional, publicación JSON/CSV y dashboard de seis vistas. Existe análisis documental con evidencia, reanudación y publicación por lotes, así como un chat local de solo lectura. La viabilidad se limita a esas capacidades; la revisión completa de todas las tesis depende del tiempo y recursos de procesamiento disponibles.
![Componentes de la solución implementada](../latex/imagenes/sad_componentes.png)
## 4.2. Factibilidad económica
El siguiente presupuesto es un ejercicio académico hipotético para una entrega acotada. No representa gasto real, contrato, cotización ni costo histórico total del software. Reutiliza computadora y servicios disponibles; no incluye capacidad GPU de pago ni un servicio de inferencia permanente.
### 4.2.1. Costos Generales
Se asignan S/ 20 para materiales y preparación de la entrega digital. La computadora existente no se considera compra nueva.
### 4.2.2. Costos operativos durante el desarrollo
Se asignan S/ 60 de conectividad y S/ 20 de electricidad para el periodo. Son supuestos de planificación y no mediciones del consumo incremental.
### 4.2.3. Costos del ambiente
Se supone que no se contratan dominio, servidor ni capacidad de cómputo adicional. La disponibilidad de los servicios utilizados es una dependencia y no una garantía de capacidad ilimitada. Una operación continua del modelo requiere un presupuesto distinto.
### 4.2.4. Costos de personal
Se valorizan 48 horas conjuntas a S/ 15 por hora: S/ 720. Como distribución orientativa, cada integrante participa con 24 horas durante cuatro semanas. Esta distribución no acredita horas efectivamente trabajadas ni remuneraciones acordadas. La evaluación docente no se presupuesta como personal contratado.
### 4.2.5. Costos totales del desarrollo del sistema
| Concepto | Base hipotética | Total |
| --- | --- | --- |
| Materiales | Preparación de entrega. | S/ 20 |
| Conectividad | Asignación al periodo. | S/ 60 |
| Electricidad | Asignación al periodo. | S/ 20 |
| Esfuerzo académico | 48 horas conjuntas × S/ 15. | S/ 720 |
| Total valorizado | Sin adquisición de equipo. | S/ 820 |
El componente operativo supuesto es S/ 100 y el esfuerzo valorizado es S/ 720. No existe calendario contractual de pagos ni se acredita desembolso.
## 4.3. Factibilidad Operativa
El visitante puede consultar el sitio sin instalar el modelo. El responsable necesita supervisar fuentes, cobertura y publicación, y disponer de un entorno de análisis cuando quiera revisar nuevas tesis. El chat requiere el servidor y Ollama locales. El uso por visitantes no sustituye una evaluación formal de usabilidad con estudiantes y docentes.
## 4.4. Factibilidad Legal
La solución conserva atribución y enlaces de origen, pero el acceso público a una tesis no se interpreta como autorización irrestricta para redistribuirla. La evaluación de reutilización y tratamiento de datos debe considerar las condiciones de cada fuente y el alcance de publicación. No se acredita autorización institucional ni auditoría legal. Como marco de referencia se identifican la Ley sobre el Derecho de Autor, Decreto Legislativo 822, y el Reglamento de la Ley 29733 aprobado por el Decreto Supremo 016-2024-JUS; no se emite aquí un dictamen de cumplimiento.
Referencias oficiales: https://www.gob.pe/institucion/pcm/normas-legales/1670023-822 y https://www.gob.pe/institucion/anpd/normas-legales/6554453-16-2024-jus
## 4.5. Factibilidad Social
El panel puede facilitar el descubrimiento académico y comparaciones mejor sustentadas. La cobertura desigual no debe convertirse en un ranking de calidad ni una afirmación de impacto regional. El proyecto no presenta aceptación institucional, encuestas o cambios sociales medidos.
## 4.6. Factibilidad Ambiental
Se reutiliza equipo y se prioriza la entrega digital. La inferencia y el OCR también consumen recursos. No se calculó huella ambiental ni se atribuyen reducciones cuantificadas de emisiones o energía.
# 5. Análisis Financiero
## 5.1. Justificación de la Inversión
### 5.1.1. Beneficios del Proyecto
Los entregables verificables son el catálogo, las visualizaciones, el PBIX, el código y la documentación. Se espera ahorrar esfuerzo de búsqueda y mejorar la trazabilidad; no se afirman ventas, ingresos ni reducción de personal.
Para el ejercicio económico se suponen cinco usuarios, dos consultas mensuales cada uno y treinta minutos ahorrados por consulta: cinco horas conjuntas al mes. A S/ 15 por hora equivalen a S/ 900 anuales. Se estima una hora mensual de mantenimiento, S/ 180 al año. Estos supuestos no fueron medidos y se restringen al alcance sin cómputo contratado adicional.
| Periodo | Beneficio por tiempo valorizado | Inversión y mantenimiento | Flujo neto |
| --- | --- | --- | --- |
| Año 0 | S/ 0 | S/ 820 | S/ -820 |
| Año 1 | S/ 900 | S/ 180 | S/ 720 |
| Año 2 | S/ 900 | S/ 180 | S/ 720 |
| Año 3 | S/ 900 | S/ 180 | S/ 720 |
### 5.1.2. Criterios de Inversión
El horizonte supuesto es tres años, con descuento anual del 10% y sin valor residual. Se trata de tiempo valorizado, no de flujos monetarios observados. La conclusión depende de mantener el equipo existente y no contratar infraestructura adicional.
### 5.1.2.1. Relación Beneficio/Costo (B/C)
Beneficios actualizados: S/ 2.238,17. Costos actualizados, incluida la inversión: S/ 1.267,63. La relación B/C es 1,77. El resultado corresponde al escenario académico y no a dinero cobrado.
### 5.1.2.2. Valor Actual Neto (VAN)
VAN = -820 + 720/1,10 + 720/1,10² + 720/1,10³ = S/ 970,53. La recuperación simple es 1,14 años, aproximadamente catorce meses. Si el ahorro baja a tres horas conjuntas mensuales, el VAN es S/ 75,27; con dos horas, S/ -372,37. El equilibrio requiere aproximadamente 2,83 horas mensuales bajo los mismos supuestos.
### 5.1.2.3. Tasa Interna de Retorno (TIR)
La TIR económica del flujo (-820, 720, 720, 720) es 69,90% anual. Su magnitud resulta de una inversión pequeña y recursos reutilizados; no acredita una rentabilidad observada ni un rendimiento comercial ofrecido.
# 6. Conclusiones
El alcance académico es técnicamente viable con los componentes disponibles y con supervisión de sus dependencias. El procesamiento integral de tesis y la inferencia pública continua no están financiados por este ejercicio. El escenario económico resulta favorable únicamente bajo los supuestos de ahorro y costos declarados. Antes de ampliar la operación deben medirse tiempos, cobertura y esfuerzo real de mantenimiento.
