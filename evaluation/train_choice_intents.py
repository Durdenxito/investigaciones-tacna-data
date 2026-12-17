"""Train a local, inspectable intent model with disjoint conversational examples."""
from pathlib import Path
from collections import Counter
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'etl'))
from research_choice_intents import features,predict,model

training={
'all':['todos','todos los años','los tres años','los 3 años','los dos años','ambos','ambos años','los años empatados','todos los que empataron','incluye todos','quiero los tres','muestra todos','muestra tesis de todos esos años','de los tres','los tres juntos','los tres por favor','todas las opciones','cualquiera de esos años pero todos','sin escoger solo uno','incluye los años que tienen el mismo máximo'],
'latest':['el más reciente','el último año','el año más nuevo','el más actual','el mayor de esos años','quiero el año reciente','el de fecha más reciente','elige el último','muéstrame el más nuevo','prefiero el último año','del más reciente de los empatados','solo el último'],
'earliest':['el más antiguo','el primer año','el año más viejo','el más temprano','el menor de esos años','el de fecha más antigua','quiero el primero','elige el primer año','prefiero el más antiguo','solo el primero','el primero de los empatados','el de menor fecha'],
'other':['quiero cambiar de tema','busco odontología','qué significa eso','por qué hay empate','no entendí la pregunta','prefiero otra carrera','no quiero esos años','ninguno','busca otra cosa','muéstrame software','cuántos resultados hay','quiero filtrar por universidad','no todos','no ambos','solo tesis aplicadas','sin medicina','cambia el intervalo','ahora quiero Ingeniería Civil','no el último','no el primero','entre 2020 y 2024','quiero ver los resúmenes']}
for template in ['Muéstrame las tesis de {}','Quiero consultar los trabajos de {}','Me interesan los resultados de {}','Dame investigaciones de {}','Puedes mostrar tesis de {}']:
 for selection in ['todos los años','los tres años','los 3 años','ambos años','los dos años','los años empatados']:
  training['all'].append(template.format(selection))
 for selection in ['el año más reciente','el último año','el año más nuevo']:
  training['latest'].append(template.format(selection))
 for selection in ['el año más antiguo','el primer año','el año más viejo']:
  training['earliest'].append(template.format(selection))
training['other']+=['No sé qué opción elegir','Excluye una universidad','Qué metodología emplearon','Ninguno de los años indicados','No incluyas todas las opciones','Omite la primera opción','No quiero consultar todos','Busca solo de una universidad','Cómo seleccionaste los años','Necesito más información para decidir']
prefixes=['','Por favor, ','Entonces ','Está bien, ']
records=[]
for label,phrases in training.items():
 for phrase in phrases:
  for prefix in prefixes:records.append({'text':prefix+phrase,'intent':label})
counts={};vocabulary=set()
for record in records:
 feature=features(record['text']);vocabulary.update(feature)
 counts.setdefault(record['intent'],Counter()).update(feature)
artifact={'format_version':1,'algorithm':'multinomial_naive_bayes_word_and_character_ngrams','minimum_margin':3.0,'training_examples':len(records),'vocabulary_size':len(vocabulary),'classes':{label:{'total':sum(values.values()),'counts':dict(values)} for label,values in counts.items()}}
(ROOT/'etl/choice_intents_model.json').write_text(json.dumps(artifact,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
(ROOT/'evaluation/conversation_choice_training.jsonl').write_text(''.join(json.dumps(record,ensure_ascii=False)+'\n' for record in records),encoding='utf-8')
model.cache_clear()
heldout={
'all':['Muéstrame el de los 3 años','muéstrame los tres años','quiero ver los tres','incluye los tres años que empataron','de ambos años por favor','muestra los resultados de todos los años empatados','los 3 juntos','todas esas opciones','dame tesis de los años empatados','me interesan los tres años'],
'latest':['dame el más reciente','del último año por favor','me quedo con el año más nuevo','muestra el año más reciente','quiero los trabajos del último año'],
'earliest':['dame el más antiguo','del primer año por favor','me quedo con el año más viejo','muestra el año más antiguo','quiero los trabajos del primer año'],
'other':['no sé cuál elegir','quiero cambiar a derecho','excluye la UPT','qué métodos utilizan','muéstrame otro tema','ninguno de esos años','no incluyas todos','omite el primero','quiero comparar dos tesis','busco otra investigación']}
results=[]
for expected,phrases in heldout.items():
 for phrase in phrases:
  predicted,margin=predict(phrase);results.append({'text':phrase,'expected':expected,'predicted':predicted,'margin':margin,'passed':predicted==expected})
report={'training_examples':len(records),'heldout_examples':len(results),'passed':sum(r['passed'] for r in results),'results':results}
(ROOT/'evaluation/choice_intents_evaluation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'training_examples':len(records),'heldout_examples':len(results),'passed':report['passed'],'failed':[r for r in results if not r['passed']]},ensure_ascii=False))
