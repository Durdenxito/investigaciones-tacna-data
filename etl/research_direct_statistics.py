"""Conservative routing for explicit statistical questions; never classifies documents."""
from copy import deepcopy
import re
import html
from research_data_store import normalize


def clean(text):
    return ' '.join(re.sub(r'[^\w\s]', ' ', normalize(text)).split())


def interpret(question, last_plan=None, pending=None):
    question = html.unescape(question)
    extracted = re.findall(r'¿([^?]+)\?', question)
    if len(extracted)>1 or extracted and re.search(r'\bdebe aclarar\b',clean(question)):
        choices=[]
        for fragment in extracted[:3]:
            selected='¿'+fragment.strip()+'?'
            action=interpret(selected,last_plan)
            choices.append((selected,action or {'kind':'model','question':selected}))
        return clarification('El mensaje contiene varias preguntas o instrucciones de prueba. Elige una pregunta para atenderla por separado.',choices)
    # Explanation requests below change presentation, never the selected population.
    text = re.sub(r'\b(?:explica|indica|aclara) (?:que registros incluyes en el denominador|el denominador|como se calcula el porcentaje)$', '', clean(question)).strip()
    if pending:
        for index, choice in enumerate(pending['choices']):
            ordinal = {'1','primera','la primera'} if index==0 else {'2','segunda','la segunda'} if index==1 else set()
            if text == clean(choice['question']) or text in ordinal:
                result = deepcopy(choice['action'])
                return finalize(result)
        if pending.get('choices'):
            from research_choice_resolver import resolve_year_selection
            resolution=resolve_year_selection(question,list(range(len(pending['choices']))))
            if resolution and resolution['kind']=='selected' and len(resolution['years'])==len(pending['choices']):
                if 'all_choice_index' in pending:
                    return finalize(deepcopy(pending['choices'][pending['all_choice_index']]['action']))
                result=deepcopy(pending);result['message']='Son criterios distintos; puedo ayudarte a consultarlos por separado. ¿Con cuál quieres empezar?'
                return result
            if resolution and resolution['kind']=='unclear':
                result=deepcopy(pending);result['message']=resolution['reason'];return result
    record = re.fullmatch(r'(?:ver|mostrar|abrir) tesis hdl (20 500 (?:12510|12969) \d+)',text)
    if record:
        pieces=record[1].split();rid='hdl:20.500.'+pieces[2]+'/'+pieces[3]
        return {'kind':'plan','plan':{**base({'record_ids':[rid]}),'intent':'search','limit':1},'metric':'total'}
    search = re.fullmatch(r'(?:busca|buscar|busco|muestra|mostrar|dame|quiero|necesito|ver|encontrar) (?:tesis|investigaciones)(?: de (upt|unjbg))?(?: sobre (.+))?',text)
    if search:
        topic=search[2] or ''
        if re.search(r'\b(?:upt|unjbg|facultad|escuela|excepto|sin|no|(?:19|20)\d{2})\b',topic): return None
        if len(topic)>160: return None
        chosen=base({'university':[search[1].upper()]} if search[1] else {})
        chosen.update(intent='search',text_query=topic,limit=5)
        return {'kind':'plan','plan':chosen,'metric':'total'}
    count = bool(re.search(r'\b(cuantas|cuantos|cantidad|total|numero|estadisticas|cobertura|porcentaje|tasa)\b', text))
    comparison = text in {'compara universidades', 'comparar universidades', 'compara upt y unjbg', 'compara unjbg y upt'}
    followup = bool(re.fullmatch(r'(?:y |ahora |solo |ahora solo |y solo )?(?:de |en |la |el )*(?:upt|unjbg)', text))
    if not count and not comparison and not followup:
        return None
    if text in {'cuantas','cuantos','cuantas hay','cuantos hay','que porcentaje','cual es el porcentaje'}:
        return clarification('¿Qué deseas consultar?',[
            ('Total del catálogo',{'kind':'plan','plan':base(),'metric':'total'}),
            ('Investigaciones analizadas',{'kind':'plan','plan':base({'processing_status':['completed']}),'metric':'analyzed'})])
    if followup and last_plan and last_plan['intent'] not in ('statistics','search'): return None
    if followup and not last_plan:
        return clarification('¿Qué deseas contar de esa universidad?', [
            ('Todas las investigaciones', {'kind':'plan','plan':base({'university':universities(text)}),'metric':'total'}),
            ('Investigaciones analizadas', {'kind':'plan','plan':base({'university':universities(text),'processing_status':['completed']}),'metric':'analyzed'})])
    if followup:
        plan = deepcopy(last_plan)
        plan['filters']['university'] = universities(text)
        return {'kind':'plan','plan':plan,'metric':'selection'}
    filters = {}
    rest = text
    for word, code in [('universidad privada de tacna','UPT'),('universidad nacional jorge basadre grohmann','UNJBG'),('upt','UPT'),('unjbg','UNJBG')]:
        if re.search(r'\b'+word+r'\b',rest):
            filters.setdefault('university',[])
            if code not in filters['university']: filters['university'].append(code)
            rest = re.sub(r'\b'+word+r'\b',' ',rest)
    grouped = bool(re.search(r'\bpor universidad(?:es)?\b',rest)) or comparison or bool(re.search(r'\bcompar(?:a|ar|acion)\b',rest))
    metric = 'total'
    applied = bool(re.search(r'\baplicad[ao]s?\b',rest))
    purpose = bool(re.search(r'\b(?:finalidad|proposito)\b',rest))
    real = bool(re.search(r'\b(?:implementad[ao]s?|aplicacion|implementacion)\b',rest))
    if purpose and applied:
        filters['purpose']=['applied'];metric='purpose'
        rest=re.sub(r'\b(?:finalidad|proposito|aplicad[ao]s?)\b',' ',rest)
    elif real:
        filters['application_status']=['real_application_documented'];metric='application'
        rest=re.sub(r'\b(?:implementad[ao]s?|aplicacion|implementacion|real|reales|documentada|documentadas)\b',' ',rest)
    elif applied:
        # Resolve only after the rest of the question has also been understood.
        rest=re.sub(r'\baplicad[ao]s?\b',' ',rest);metric='ambiguous_application'
    status_patterns=[('pending',r'\bpendientes?(?: de analisis)?\b'),('error',r'\berror(?:es)?\b'),('completed',r'\banalizad[ao]s?\b')]
    statuses=[]
    for status,pattern in status_patterns:
        if re.search(pattern,rest):
            statuses.append(status);rest=re.sub(pattern,' ',rest)
    if len(statuses)>1:
        return clarification('¿Qué estado quieres contar?', [(label,{'kind':'plan','plan':base({**filters,'processing_status':[status]},grouped),'metric':status}) for status,label in [('completed','Analizadas'),('pending','Pendientes'),('error','Con error')]])
    if statuses: filters['processing_status']=statuses
    years=[int(y) for y in re.findall(r'\b(?:19|20)\d{2}\b',rest)]
    date_mode = 'execution' if re.search(r'\b(?:ejecucion|ejecutad[ao]s?)\b',rest) else 'publication' if re.search(r'\b(?:publicacion|publicad[ao]s?)\b',rest) else None
    if years:
        if len(years)>2 or len(years)==2 and not re.search(r'\b(?:entre|desde)\b',rest): return None
        if len(years)==2 and years[0]>years[1]:
            return clarification('El intervalo está invertido. Indica primero el año inicial y después el final.',[])
        if len(years)==1 and re.search(r'\b(?:desde|hasta|antes|despues)\b',rest): return None
        rest=re.sub(r'\b(?:19|20)\d{2}\b',' ',rest)
    elif date_mode:
        return None
    rest=re.sub(r'\b(?:fecha|fechas|publicacion|publicad[ao]s?|ejecucion|ejecutad[ao]s?|entre|desde|hasta)\b',' ',rest)
    # A small accepted grammar avoids silently dropping a topic, negation or qualifier.
    rest=re.sub(r'\b(?:cuantas|cuantos|cantidad|total|numero|estadisticas|cobertura|porcentaje|tasa|investigaciones|investigacion|tesis|trabajos|registros|catalogo|tacna|universidad|universidades|completo|completa|todo|toda|todos|todas|hay|tenemos|tienen|tiene|existen|estan|esta|son|con|del|de|la|las|los|el|en|por|y|un|una|al|compara|comparar|comparacion|dame|muestra|mostrar|ver|cual|que|es|analisis)\b',' ',rest)
    if rest.strip(): return None
    plan=base(filters,grouped)
    if years and date_mode is None:
        actions=[]
        for mode,label in [('publication','Año de publicación'),('execution','Periodo de ejecución documentado')]:
            chosen=deepcopy(plan);add_years(chosen,years,mode)
            actions.append((label,{'kind':'plan','plan':chosen,'metric':metric}))
        return clarification('¿El año se refiere a la publicación o al periodo de ejecución documentado?',actions)
    if years: add_years(plan,years,date_mode)
    if metric=='ambiguous_application': return finalize({'kind':'plan','plan':plan,'metric':metric})
    if comparison:
        return clarification('¿Quieres comparar cantidades y cobertura o revisar aportes y evidencias?',[
            ('Comparar estadísticas por universidad',{'kind':'plan','plan':plan,'metric':'total'}),
            ('Comparar aportes y evidencias',{'kind':'model','question':'Compara los aportes de investigaciones de UPT y UNJBG con sus evidencias'})])
    percentage=bool(re.search(r'\b(?:porcentaje|tasa|cobertura)\b',text))
    if percentage and metric=='total' and not statuses and 'cobertura' not in text and 'analisis' not in text:
        coverage=deepcopy(plan);coverage['filters']['processing_status']=['completed']
        application=deepcopy(plan);application['filters']['application_status']=['real_application_documented']
        return clarification('¿Qué porcentaje quieres calcular? La cobertura y la tasa de aplicación usan denominadores distintos.',[
            ('Cobertura de análisis',{'kind':'plan','plan':coverage,'metric':'coverage','percentage':True}),
            ('Tasa de aplicación documentada',{'kind':'plan','plan':application,'metric':'application','percentage':True})])
    return {'kind':'plan','plan':plan,'metric':metric,'percentage':percentage}


def base(filters=None, grouped=False):
    return {'intent':'statistics','scope':'catalog','filters':filters or {},'group_by':'university' if grouped else None,'text_query':'','limit':6}


def universities(text):
    return [code for code in ('UPT','UNJBG') if code.lower() in text]


def add_years(plan, years, mode):
    plan['filters'][mode+'_from']=years[0]
    plan['filters'][mode+'_to']=years[-1]


def clarification(message, choices):
    return {'kind':'clarification','message':message,'choices':[{'label':label,'question':action.get('question',label),'action':action} for label,action in choices]}


def finalize(action):
    if action.get('metric') != 'ambiguous_application': return action
    plan=action['plan']; actions=[]
    for name,label,key,value in [('application','Aplicación real documentada','application_status','real_application_documented'),('purpose','Finalidad aplicada','purpose','applied')]:
        chosen=deepcopy(plan);chosen['filters'][key]=[value]
        actions.append((label,{'kind':'plan','plan':chosen,'metric':name}))
    return clarification('¿Te refieres a aplicación real documentada o a finalidad aplicada? Son conceptos distintos.',actions)


def academic_request(question, store):
    """Resolve availability questions against saved academic dimensions, not PDF words."""
    text=clean(html.unescape(question))
    subject=None
    patterns=(
        r'(?:que|cuales|cuantas) (?:tesis|investigaciones|trabajos)(?: disponibles)? (?:de|sobre|en) (.+?)(?: tienes(?: disponibles)?| hay(?: disponibles)?| estan disponibles| puedo consultar| puedes mostrarme| existen| disponibles)?',
        r'(?:muestrame|muestra|busca|busco|buscar|quiero(?: ver)?|necesito|dame|ver|encontrar) (?:las |algunas )?(?:tesis|investigaciones|trabajos) (?:de|sobre|en) (.+)',
    )
    for pattern in patterns:
        match=re.fullmatch(pattern,text)
        if match:
            subject=match[1].strip();break
    if not subject or len(subject)>160: return None
    filters={}
    university=re.search(r' (?:de|en)(?: la)? (?:universidad )?(upt|unjbg)$',subject)
    if university:
        filters['university']=[university[1].upper()];subject=subject[:university.start()].strip()
    # Do not silently drop dates, exclusions, comparisons or other qualifiers.
    if re.search(r'\b(?:sin|excepto|no|entre|desde|hasta|publicadas|implementadas|analizadas|upt|unjbg|(?:19|20)\d{2})\b',subject): return None
    if not hasattr(store,'academic_lookup'):
        lookup={}
        for field in ('program','school','faculty'):
            for row in store.rows.values():
                value=row.get(field) or ''
                if not value:continue
                full=clean(value)
                alias=re.sub(r'^(?:facultad|escuela profesional|escuela|programa|carrera profesional|carrera)(?: de| del| la| los| las)* ', '', full)
                for key in {full,alias}:
                    if len(key)>=3:lookup.setdefault(key,set()).add((field,value))
        store.academic_lookup=lookup
    subject=normalize_academic_name(subject)
    if subject in {'ingenieria','ingenierias'}:
        return {'kind':'guide_specialty','area':'ingenieria','plan':base(filters)}
    matches=store.academic_lookup.get(subject,set())
    if subject in {'ingenieria de sistemas','sistemas','informatica y sistemas','sistemas e informatica'}:
        exact={value for field,value in matches if field=='program'}
        all_names={row['program'] for row in store.rows.values() if re.search(r'\bsistemas\b',clean(row.get('program') or ''))}
        exact_norm={clean(value) for value in exact}
        if exact and any(clean(value) not in exact_norm for value in all_names):
            def option(label,names):
                unique=list({clean(name):name for name in sorted(names)}.values())
                chosen=base({**filters,'program_names':unique});chosen.update(intent='search',limit=5)
                return label,{'kind':'plan','plan':chosen,'metric':'total'}
            result=clarification('En los catálogos hay programas con nombres distintos, como Ingeniería de Sistemas e Informática y Sistemas. ¿Quieres la carrera exacta que indicaste o incluir los programas de Sistemas encontrados?',[
                option('Solo '+sorted(exact,key=len)[0],exact),
                option('Incluir los programas de Sistemas encontrados',all_names)])
            result['academic_ambiguity']=True
            result['all_choice_index']=1
            return result
    if matches:
        priority={'program':0,'school':1,'faculty':2}
        field,value=sorted(matches,key=lambda item:(priority[item[0]],len(item[1]),item[1]))[0]
        filters[field+'_contains']=value
        chosen=base(filters);chosen.update(intent='search',limit=5)
        return {'kind':'plan','plan':chosen,'metric':'total'}
    if subject in {'upt','unjbg'}:
        chosen=base({'university':[subject.upper()]});chosen.update(intent='search',limit=5)
        return {'kind':'plan','plan':chosen,'metric':'total'}
    # A topic is allowed only with an explicit "sobre"; a supposed degree needs clarification.
    chosen=base(filters);chosen.update(intent='search',limit=5,text_query=subject)
    if re.search(r'\bsobre\b',text): return {'kind':'plan','plan':chosen,'metric':'total'}
    return clarification('No identifiqué esa carrera o programa en los metadatos. ¿Quieres buscar el término en títulos y resúmenes?',[
        ('Buscar como tema en títulos y resúmenes',{'kind':'plan','plan':chosen,'metric':'total'})])


def normalize_academic_name(value):
    text=clean(value)
    text=re.sub(r'\bing\b','ingenieria',text)
    text=re.sub(r'\b(?:ingeneria|ingeniera)\b','ingenieria',text)
    text=re.sub(r'^ingenieria (?:en )?sistemas$','ingenieria de sistemas',text)
    return text
