"""Resolve references only against years already confirmed by the dialogue."""
import re
from research_direct_statistics import clean
from research_choice_intents import predict

NUMBERS={'dos':2,'tres':3,'cuatro':4,'cinco':5,'seis':6,'siete':7,'ocho':8,'nueve':9,'diez':10}


def resolve_year_selection(question, available):
    text=clean(question);available=sorted(set(available))
    text=re.sub(r'^(?:(?:por favor|entonces|me interesa|quiero|prefiero|muestrame|dame|me quedo con|elige) )+','',text)
    if not available:return None
    if re.search(r'\b(?:upt|unjbg|odontologia|ingenieria|carrera|tema|universidad)\b',text):return None
    mentioned=sorted({int(v) for v in re.findall(r'\b(?:19|20)\d{2}\b',text)})
    excluding=bool(re.search(r'\b(?:excepto|menos|excluye|excluyendo|omite|omitiendo|sin)\b',text))
    if len(mentioned)==2 and (re.search(r'\b(?:entre|desde|hasta)\b',text) or re.search(r'\d{4}\s*[-–]\s*\d{4}',question)):
        return {'kind':'range','from':mentioned[0],'to':mentioned[-1]}
    if mentioned and re.search(r'\bno\b',text):
        return {'kind':'unclear','reason':'Indica los años que quieres incluir, para no interpretar una negación de forma incorrecta.'}
    if mentioned:
        if any(y not in available for y in mentioned):return {'kind':'unclear','reason':'Esos años no coinciden con los años empatados. Indica cuáles de las opciones quieres conservar.'}
        chosen=[y for y in available if y not in mentioned] if excluding else mentioned
        return {'kind':'selected','years':chosen,'via':'explicit_years'} if chosen else {'kind':'unclear','reason':'La selección quedaría vacía. ¿Qué años quieres conservar?'}
    if excluding or re.search(r'\b(?:no|ninguno|ninguna|comparar|compara|comparacion)\b',text):return {'kind':'unclear','reason':'¿Cuáles de los años empatados quieres incluir? Puedes escribir los años o elegir todos.'}
    # A singular relative choice takes precedence over the number of offered options:
    # "el más reciente de los tres" selects one year, not all three.
    if re.search(r'\b(?:ultimo|ultima|reciente|actual|nuevo|nueva)\b',text):
        return {'kind':'selected','years':[available[-1]],'via':'singular_relative'}
    if re.search(r'\b(?:primer|primero|primera|antiguo|antigua|viejo|vieja|temprano)\b',text):
        return {'kind':'selected','years':[available[0]],'via':'singular_relative'}
    if re.search(r'\b(?:segundo|segunda)\b',text) and len(available)>=2:
        return {'kind':'selected','years':[available[1]],'via':'singular_relative'}
    numeric=re.search(r'\b([2-9]|10)\b',text)
    count=int(numeric[1]) if numeric else next((n for word,n in NUMBERS.items() if re.search(r'\b'+word+r'\b',text)),None)
    if 'ambos' in text or 'ambas' in text:count=2
    if count:
        if count>len(available):return {'kind':'unclear','reason':f'Hay {len(available)} años empatados. ¿Quieres todos o algunos de ellos?'}
        if re.search(r'\b(?:primeros|primeras|antiguos|antiguas)\b',text):return {'kind':'selected','years':available[:count],'via':'relative_count'}
        if re.search(r'\b(?:ultimos|ultimas|recientes|nuevos|nuevas)\b',text):return {'kind':'selected','years':available[-count:],'via':'relative_count'}
        if count==len(available):return {'kind':'selected','years':available,'via':'matching_count'}
        return {'kind':'unclear','reason':f'Quieres {count} años. ¿Cuáles? Puedes escribirlos, por ejemplo «{available[0]} y {available[-1]}».'}
    if re.search(r'\b(?:todos|todas)\b',text):return {'kind':'selected','years':available,'via':'explicit_all'}
    if re.fullmatch(r'(?:la |el )?(?:primera|primero|primera opcion|primer ano)',text):return {'kind':'selected','years':available[:1],'via':'ordinal'}
    if re.fullmatch(r'(?:la |el )?(?:segunda|segundo|segunda opcion|segundo ano)',text) and len(available)>=2:return {'kind':'selected','years':[available[1]],'via':'ordinal'}
    cues=re.search(r'\b(?:reciente|actual|nuevo|ultimo|ultima|antiguo|viejo|primero|temprano|empatados|opciones)\b',text)
    if not cues:return None
    intent,margin=predict(text)
    if intent=='latest' and re.search(r'\b(?:reciente|actual|nuevo|ultimo|ultima)\b',text):return {'kind':'selected','years':[available[-1]],'via':'trained_intent','margin':margin}
    if intent=='earliest' and re.search(r'\b(?:antiguo|viejo|primero|temprano)\b',text):return {'kind':'selected','years':[available[0]],'via':'trained_intent','margin':margin}
    if intent=='all' and re.search(r'\b(?:empatados|opciones)\b',text):return {'kind':'selected','years':available,'via':'trained_intent','margin':margin}
    return None
