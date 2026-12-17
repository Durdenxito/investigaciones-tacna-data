# Mejora evaluada del diálogo contextual

## Qué se entrenó

Clasificador ligero de intenciones (Naive Bayes, palabras y n-gramas de caracteres), con 544 ejemplos sintéticos etiquetados para elecciones de opciones: todos, más reciente, más antiguo y otras respuestas. El archivo de parámetros es etl/choice_intents_model.json. El proceso reproducible es evaluation/train_choice_intents.py. No se realizó ajuste fino de los pesos de Qwen.

La prueba independiente del clasificador, sin reglas de seguridad ni contexto, obtuvo 27/30 ejemplos correctos (90 %). Por eso no se usa como autoridad única: las opciones válidas, los números, las negaciones y las ambigüedades se validan antes de aplicar una elección. No se presenta esa cifra como precisión general del chatbot.

## Conversaciones completas

El corpus evaluation/dialogue_choice_cases.json contiene 132 recorridos y sus resultados esperados. evaluation/evaluate_dialogue_choices.py ejecuta toda la conversación con datos de prueba que incluyen años empatados no consecutivos y años intermedios que deben quedar fuera. Resultado: 132/132 recorridos aprobados en ese conjunto controlado.

Se comprobaron respuestas como «Muéstrame el de los 3 años», «todos», «ambos», «los dos primeros», «los dos últimos», «el más reciente de los tres», años explícitos y exclusiones explícitas. Las frases ambiguas solicitan aclaración manteniendo tema y opciones. Un intervalo explícito se distingue de una lista: 2015, 2017 y 2019 no se convierte en 2015–2019.

Se añadió publication_years como filtro validado y parametrizado. Los botones muestran Todos los años empatados y la web muestra Años de publicación con la lista exacta. Las carreras con nombres relacionados también admiten elegir ambas opciones cuando existe una unión confirmable; criterios incompatibles no se mezclan automáticamente.

## Validación real en Azure

Release d0aa8c6-dialogue2. Programa Epidemiología: empate real de 2017, 2024 y 2025, cuatro publicaciones cada uno. Frase exacta «Muestrame el de los 3 años»: 12 registros, cinco títulos/enlaces en la primera página y respuesta en 813 ms. Filtro exacto publication_years=[2017,2024,2025], sin incluir los años intermedios ni añadir filtro institucional. «El más reciente de los tres años»: 2025, cuatro registros. Sin cargar Qwen durante ese recorrido.

Estas pruebas no garantizan que cualquier frase futura se interprete correctamente. El diseño prioriza no modificar silenciosamente el alcance y conservar el contexto cuando hace falta aclarar. La extracción y los recursos Azure no se modificaron.
