"""Catalog-backed academic facets. Names and counts come from published metadata."""
from copy import deepcopy
from collections import defaultdict
import re
from research_direct_statistics import clean, clarification, normalize_academic_name
from research_query_service import ResearchQueryService

PAGE_SIZE=6


def engineering_root(program):
    name=clean(program)
    if re.search(r'\bsistemas\b',name):return 'sistemas informatica','Sistemas / Informática'
    match=re.search(r'ingenier[íi]a\b.*?(?=\s+con menci[oó]n\b|$)',program,re.I)
    if not match:return None
    label=match[0].strip();return clean(label),label


def begin_specialties(store, previous, area):
    plan=deepcopy(previous);plan.update(intent='search',scope='catalog',group_by=None,limit=5)
    for key in ('faculty_contains','school_contains','program_contains','program_names'):plan['filters'].pop(key,None)
    plan['text_query']=''
    terms={'salud':'salud','educacion':'educacion','negocios':'empresariales'}
    if area!='ingenieria':plan['filters']['faculty_contains']=terms[area]
    grouped=deepcopy(plan);grouped.update(intent='statistics',group_by='program')
    report=ResearchQueryService(store).execute(grouped)
    buckets=defaultdict(lambda:{'names':set(),'count':0})
    # Use known shorter undergraduate names to group their named postgraduate variants.
    roots=[]
    if area=='ingenieria':
        for group in report['groups']:
            label=str(group['label']);root=engineering_root(label)
            if root and clean(label).startswith('ingenieria'):roots.append(root)
    for group in report['groups']:
        program=str(group['label'])
        if program=='Sin identificar' or not group['selected_count']:continue
        root=engineering_root(program) if area=='ingenieria' else (clean(program),program)
        if root is None:continue
        key,label=root
        candidates=[(k,l) for k,l in roots if key==k or key.startswith(k+' ')]
        if candidates:key,label=max(candidates,key=lambda item:len(item[0]))
        entry=buckets[key];entry['label']=label;entry['names'].add(program);entry['count']+=group['selected_count']
    options=[]
    for key,entry in buckets.items():
        names=list({clean(name):name for name in sorted(entry['names'])}.values())
        options.append({'key':key,'label':entry['label'],'names':names,'count':entry['count']})
    options.sort(key=lambda entry:(-entry['count'],entry['key']))
    state={'plan':plan,'stage':'specialty','area':area,'options':options,'offset':0}
    return specialty_question(state),state


def specialty_question(state, message=None):
    options=state['options'];offset=state['offset'];visible=options[offset:offset+PAGE_SIZE]
    if not options:
        result=clarification('No encontré especialidades con programa identificado para los filtros actuales. Puedes ampliar el periodo o indicar una carrera.',[])
        result['guided_choices']=[{'label':'Cambiar tema o carrera','question':'Refinar tema'}]
        return result
    title='¿Qué especialidad de ingeniería te interesa?' if state['area']=='ingenieria' else '¿Qué carrera o programa de esta área te interesa?'
    scope='UPT y UNJBG' if not state['plan']['filters'].get('university') else ' y '.join(state['plan']['filters']['university'])
    result=clarification(message or title+f' Estas opciones provienen de los programas identificados en {scope}; mantendré los años y demás filtros. Puedes elegir una, escribir su nombre o ver más.',[])
    result['guided_choices']=[{'label':entry['label']+f" · {entry['count']} tesis",'question':'Elegir especialidad '+entry['label']} for entry in visible]
    if offset+PAGE_SIZE<len(options):result['guided_choices'].append({'label':'Ver más especialidades','question':'Ver más especialidades'})
    elif offset:result['guided_choices'].append({'label':'Volver a las primeras especialidades','question':'Primeras especialidades'})
    result['guided_choices'].append({'label':'Todas las especialidades de esta área','question':'Todas las especialidades'})
    result['choice_limit']=8
    return result


def choose_specialty(question,state):
    text=clean(question);next_state=deepcopy(state)
    if text=='ver mas especialidades':
        next_state['offset']=min(state['offset']+PAGE_SIZE,max(0,len(state['options'])-1))
        return specialty_question(next_state),next_state
    if text=='primeras especialidades':next_state['offset']=0;return specialty_question(next_state),next_state
    if text in {'todas','todos','todas las especialidades','cualquier ingenieria','todas las ingenierias'}:
        chosen=state['options']
    else:
        text=re.sub(r'^elegir especialidad ','',text)
        normalized=normalize_academic_name(text)
        chosen=[]
        for entry in state['options']:
            key=entry['key'];short=re.sub(r'^ingenieria (?:de |en )?','',key)
            aliases={key,short,clean(entry['label'])}|{normalize_academic_name(name) for name in entry['names']}
            if key=='sistemas informatica':aliases.update({'sistemas','informatica','ingenieria de sistemas','ing de sistemas'})
            if normalized in aliases or text in aliases:chosen.append(entry)
        if len(chosen)!=1:
            return specialty_question(state,'¿Qué especialidad prefieres? Elige una de las opciones del catálogo, escribe su nombre o indica «todas». Mantendré los demás criterios.'),state
    if not chosen:return specialty_question(state),state
    plan=deepcopy(state['plan'])
    plan['filters']['program_names']=list({clean(name):name for entry in chosen for name in entry['names']}.values())
    return {'kind':'guide_year','plan':plan},None
