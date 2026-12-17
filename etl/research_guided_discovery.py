"""Session-scoped thesis discovery: one explicit criterion at a time, both universities by default."""
from copy import deepcopy
import re
from research_direct_statistics import base, clean, clarification, academic_request
from research_query_service import ResearchQueryService
from research_choice_resolver import resolve_year_selection
from research_academic_facets import begin_specialties, choose_specialty


def start_plan(question, previous=None, store=None):
    plan=deepcopy(previous) if previous else base()
    plan.update(intent='search',scope='catalog',group_by=None,limit=5)
    text=clean(question)
    universities=[code for code in ('UPT','UNJBG') if re.search(r'\b'+code.lower()+r'\b',text)]
    if universities:plan['filters']['university']=universities
    years=[int(v) for v in re.findall(r'\b(?:19|20)\d{2}\b',text)]
    if ('publica' in text) and 1<=len(years)<=2 and years==sorted(years):
        plan['filters'].update(publication_from=years[0],publication_to=years[-1])
    topic=re.search(r'\b(?:sobre|acerca de|relacionadas con|enfocadas en) (.+?)(?=\s+(?:publicad\w*|entre|desde|con (?:sus |las )?evidencias|para comparar)\b|$)',text)
    if topic and 2<=len(topic[1])<=160:
        plan['text_query']=topic[1].strip()
    if store is not None and question:
        if not hasattr(store,'academic_lookup'):academic_request('Qué tesis de referencia inexistente tienes disponibles',store)
        candidates=[]
        priorities={'program':0,'school':1,'faculty':2}
        for alias,matches in store.academic_lookup.items():
            if len(alias)>=6 and re.search(r'\b(?:de|carrera(?: de)?|programa(?: de)?|escuela(?: de)?|facultad(?: de)?) '+re.escape(alias)+r'\b',text):
                for field,value in matches:candidates.append((-len(alias),priorities[field],field,value))
        if candidates:
            _,_,field,value=sorted(candidates)[0]
            plan['filters'][field+'_contains']=value
    return plan


def question_for(stage, state, store):
    scope='ambas universidades' if not state['plan']['filters'].get('university') else 'la universidad que indicaste'
    if stage=='topic':
        message=f'¿Qué tema, problema o carrera quieres investigar? Mantendré {scope} en la búsqueda. Por ejemplo: salud bucal, gestión del agua o Ingeniería Civil.'
        choices=[('Ya tengo un tema: lo escribiré','Escribir mi tema'),('Ver áreas de investigación','Elegir un área')]
    elif stage=='year':
        plan=state['plan'];lo=plan['filters'].get('publication_from');hi=plan['filters'].get('publication_to')
        current=f' Ya conservé el periodo {lo}–{hi} que indicaste.' if lo is not None and hi is not None else ''
        if plan['filters'].get('publication_years'):current=' Ya conservé los años '+', '.join(map(str,plan['filters']['publication_years']))+' que elegiste.'
        message='¿Qué años de publicación te interesan? Puedes escribir un año o un intervalo, por ejemplo «2020–2024». Mantendré el tema y los demás criterios.'+current
        choices=[]
        if lo is not None or plan['filters'].get('publication_years'):choices.append(('Mantener el periodo indicado','Mantener periodo'))
        available=[r['publication_year'] for r in store.rows.values() if isinstance(r['publication_year'],int)]
        if available:
            high=max(available);choices.append((f'{high-4}–{high}',f'Publicación {high-4} a {high}'))
        choices.append(('Año con más publicaciones','El año con más publicaciones'))
        choices.append(('Sin limitar el año','Sin limitar el año'))
    elif stage=='contribution':
        message='¿Qué tipo de aporte necesitas? Es opcional: esta etiqueta solo existe en parte de las tesis analizadas. Si eliges una, excluiré los trabajos que aún no tienen esa clasificación.'
        choices=[('Software o sistema','Aporte software'),('Prototipo','Aporte prototipo'),('Propuesta de mejora','Aporte propuesta'),('Cualquier aporte, incluso sin clasificar','Cualquier aporte')]
    else:
        message='¿En qué área quieres buscar? También puedes escribir una carrera o un tema específico.'
        choices=[('Facultades de salud','Área salud'),('Facultades de ingeniería','Área ingeniería'),('Facultades de educación','Área educación'),('Facultades empresariales','Área negocios')]
    result=clarification(message,[])
    result['guided_choices']=[{'label':label,'question':prompt} for label,prompt in choices]
    result['stage']=stage
    return result


def guided_request(question, store, previous=None, state=None, force=False):
    text=clean(question)
    if text in {'ingenieria','ingenierias','ing','tipos de ingenieria','que ingenierias hay'} or re.fullmatch(r'(?:que|cuales) (?:tipos|especialidades|ramas) de ingenieria(?: hay| tienes(?: disponibles)?| existen)?',text):
        return begin_specialties(store,start_plan('',state['plan'] if state else previous),'ingenieria')
    commands={'refinar tema':'topic','buscar por tema':'topic','quiero buscar por tema':'topic','quiero buscar por carrera':'topic',
              'acotar por ano de publicacion':'year','quiero filtrar por ano':'year','elegir periodo de publicacion':'year',
              'elegir tipo de aporte':'contribution','elegir un area':'area'}
    command=next((stage for name,stage in commands.items() if text==name or text==name+' de esta seleccion'),None)
    embedded=re.match(r'^guiar por (tema|ano)\s*:\s*(.*)$',question,re.I|re.S)
    if embedded:
        command='topic' if clean(embedded[1])=='tema' else 'year'
        previous=start_plan(embedded[2],previous,store)
    if command:
        state={'plan':start_plan('',previous),'stage':command}
        return question_for(command,state,store),state
    if state and state['stage']=='specialty':
        if re.match(r'^(?:que tesis|cuales tesis|busco tesis|muestrame tesis)\b',text):return None,None
        return choose_specialty(question,state)
    if state is None and re.search(r'\banos?\b',text):
        ranked=rank_year_request(question,{'plan':start_plan('',previous),'stage':'year'},store)
        if ranked is not None:return ranked
    if state and state['stage']=='year' and state.get('year_ranking'):
        selection=resolve_year_selection(question,state['year_ranking']['winners'])
        if selection and selection['kind']=='range':
            plan=deepcopy(state['plan']);plan['filters'].pop('publication_years',None)
            plan['filters'].update(publication_from=selection['from'],publication_to=selection['to'])
            return {'kind':'plan','plan':plan,'metric':'total'},None
        if selection and selection['kind']=='selected':
            plan=deepcopy(state['plan'])
            for key in ('publication_from','publication_to','publication_years'):plan['filters'].pop(key,None)
            years=selection['years']
            if len(years)==1:plan['filters'].update(publication_from=years[0],publication_to=years[0])
            else:plan['filters']['publication_years']=years
            return {'kind':'plan','plan':plan,'metric':'total','year_ranking':state['year_ranking'],'selected_years':years},None
        if selection and selection['kind']=='unclear':return tied_year_question(state,selection['reason']),deepcopy(state)
    if state and state['stage']=='year':
        ranked=rank_year_request(question,state,store)
        if ranked is not None:return ranked
    if state and state.get('year_ranking') and text not in {'sin limitar el ano','mantener periodo'} and not re.match(r'^(?:busco|buscar|quiero buscar|que tesis|muestrame tesis)\b',text):
        return tied_year_question(state,'¿Quieres los años empatados, uno de ellos o algunos? Mantendré el tema y los demás criterios.'),deepcopy(state)
    if state and re.match(r'^(?:que |cuales |cuantas |cuantos |busca |busco |muestrame |ver tesis )',text):
        return None,None
    if state:
        state=deepcopy(state);plan=state['plan'];stage=state['stage']
        if stage=='topic':
            if text=='escribir mi tema':return question_for(stage,state,store),state
            if text=='elegir un area':
                state['stage']='area';return question_for('area',state,store),state
            if len(text)<3 or len(text)>160:
                return clarification('Indica un tema o carrera breve para buscar tesis, por ejemplo «salud bucal».',[]),state
            resolved=academic_request('Qué tesis de '+question+' tienes disponibles',store)
            if resolved and resolved['kind']=='clarification' and (resolved.get('academic_ambiguity') or re.match(r'^(?:ing|ingenieria|facultad|escuela|carrera|programa)\b',text)):
                for choice in resolved['choices']:
                    chosen=deepcopy(plan)
                    for key in ('program_contains','school_contains','faculty_contains','program_names'):chosen['filters'].pop(key,None)
                    chosen['filters'].update(choice['action']['plan']['filters'])
                    chosen['text_query']=choice['action']['plan']['text_query']
                    choice['action']={'kind':'guide_year','plan':chosen}
                return resolved,None
            if resolved and resolved['kind']=='plan' and not resolved['plan']['text_query']:
                for key in ('program_contains','school_contains','faculty_contains','program_names'):plan['filters'].pop(key,None)
                plan['filters'].update(resolved['plan']['filters']);plan['text_query']=''
            else:
                if re.search(r'\b(?:sin|excepto|no|entre|desde|hasta|(?:19|20)\d{2})\b',text):
                    return clarification('Para no mezclar criterios, indica primero solo el tema o carrera; después elegimos el año y otros filtros.',[]),state
                for key in ('program_contains','school_contains','faculty_contains','program_names'):plan['filters'].pop(key,None)
                plan['text_query']=text
            state['stage']='year'
            return question_for('year',state,store),state
        if stage=='area':
            areas={'area salud':'salud','area ingenieria':'ingenieria','area educacion':'educacion','area negocios':'empresariales'}
            if text in areas:
                for key in ('program_contains','school_contains','faculty_contains','program_names'):plan['filters'].pop(key,None)
                area_key=text.removeprefix('area ')
                return begin_specialties(store,plan,area_key)
            state['stage']='topic'
            return guided_request(question,store,state=state)
        if stage=='year':
            if text=='mantener periodo':return {'kind':'plan','plan':plan,'metric':'total'},None
            if text=='sin limitar el ano':
                plan['filters'].pop('publication_from',None);plan['filters'].pop('publication_to',None)
            else:
                match=re.fullmatch(r'(?:publicacion |entre |desde )?((?:19|20)\d{2})(?: (?:a |y |hasta )?((?:19|20)\d{2}))?',text)
                if not match or int(match[1])>int(match[2] or match[1]):
                    return clarification('Escribe el año o intervalo de publicación, por ejemplo «2020–2024», o elige «Sin limitar el año».',[]),state
                plan['filters'].pop('publication_years',None)
                plan['filters'].update(publication_from=int(match[1]),publication_to=int(match[2] or match[1]))
            action={'kind':'plan','plan':plan,'metric':'total'}
            ranking=state.get('year_ranking')
            if ranking and plan['filters'].get('publication_from')==plan['filters'].get('publication_to') and plan['filters'].get('publication_from') in ranking['winners']:
                action['year_ranking']=ranking
            return action,None
        if stage=='contribution':
            contributions={'aporte software':'software','aporte prototipo':'prototype','aporte propuesta':'improvement_proposal'}
            if text=='cualquier aporte':plan['filters'].pop('contribution',None)
            elif text in contributions:plan['filters']['contribution']=[contributions[text]]
            else:return question_for(stage,state,store),state
            return {'kind':'plan','plan':plan,'metric':'total'},None
    if force:
        plan=start_plan(question,previous,store)
        has_topic=bool(plan['text_query'] or any(k in plan['filters'] for k in ('program_contains','school_contains','faculty_contains','program_names')))
        stage='topic' if not has_topic else 'year' if 'publication_from' not in plan['filters'] else 'contribution'
        state={'plan':plan,'stage':stage,'original_question':question[:2000]}
        return question_for(stage,state,store),state
    return None,None


def rank_year_request(question, state, store):
    text=clean(question)
    if not (re.search(r'\b(?:mas|mayor|maximo|maxima)\b',text) and re.search(r'\b(?:publicaciones|publicacion|tesis|investigaciones|produccion|cantidad)\b',text)):
        return None
    remaining=re.sub(r'\b(?:el|la|los|las|un|una|ano|anos|que|cual|cuales|con|de|del|en|a|y|por|tenga|tengan|tiene|tienen|tuvieron|tuvo|haya|hay|hubo|mas|mayor|maximo|maxima|cantidad|numero|publicacion|publicaciones|tesis|investigaciones|produccion|elige|elegir|quiero|dame|muestrame|mostrar|sea|sean|registradas|disponibles|actual|seleccion|publicadas|upt|unjbg)\b',' ',text)
    if remaining.strip():return None
    plan=deepcopy(state['plan'])
    explicit=[code for code in ('UPT','UNJBG') if re.search(r'\b'+code.lower()+r'\b',text)]
    if explicit:plan['filters']['university']=explicit
    grouped=deepcopy(plan);grouped.update(intent='statistics',group_by='publication_year')
    report=ResearchQueryService(store).execute(grouped)
    counts={int(g['label']):g['selected_count'] for g in report['groups'] if str(g['label']).isdigit() and 1900<=int(g['label'])<=2100 and g['selected_count']>0}
    if not counts:
        result=clarification('No hay publicaciones con año identificado dentro de esta selección. Puedes ampliar el periodo o refinar el tema.',[])
        result['guided_choices']=[{'label':'Sin limitar el año','question':'Sin limitar el año'},{'label':'Refinar tema','question':'Refinar tema'}]
        return result,deepcopy(state)
    maximum=max(counts.values());winners=sorted(year for year,count in counts.items() if count==maximum)
    ranking={'counts':counts,'winners':winners,'maximum':maximum,'selection_count':report['selected_count'],'unknown_year_count':report['selected_count']-sum(counts.values()),'filters':deepcopy(plan['filters']),'text_query':plan['text_query']}
    if len(winners)==1:
        plan['filters'].pop('publication_years',None)
        chosen=winners[0];plan['filters'].update(publication_from=chosen,publication_to=chosen)
        return {'kind':'plan','plan':plan,'metric':'total','year_ranking':ranking},None
    next_state=deepcopy(state);next_state['plan']=plan;next_state['year_ranking']=ranking
    return tied_year_question(next_state),next_state


def tied_year_question(state, message=None):
    ranking=state['year_ranking'];winners=ranking['winners'];maximum=ranking['maximum']
    message=message or ('Hay un empate: '+', '.join(map(str,winners))+f' tienen {maximum} publicaciones cada uno dentro de tu selección. Puedes elegir uno, varios o todos.')
    result=clarification(message,[])
    result['guided_choices']=[{'label':f'{year} · {maximum} publicaciones','question':str(year)} for year in winners[:3]]
    result['guided_choices'].append({'label':'Todos los años empatados','question':'Todos los años empatados'})
    return result
