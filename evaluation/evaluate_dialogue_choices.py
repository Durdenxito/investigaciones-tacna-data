"""Evaluate complete held-out dialogues and persist their expected/observed scopes."""
from pathlib import Path
import sys,json,copy,time
from unittest.mock import Mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'));sys.path.insert(0,str(ROOT/'etl'))
from test_research_chat import fixture,ResearchDataStore,ResearchChatService


def make_chat():
    model,snapshot,proofs=fixture();template=copy.deepcopy(model['registros'][0]);fact=copy.deepcopy(model['hechos'][0])
    model['registros']=[];model['hechos']=[]
    years=[2015]*3+[2017]*3+[2019]*3+[2016,2018]
    for i,year in enumerate(years,1):
        rid='hdl:20.500.12969/'+str(100+i)
        record=copy.deepcopy(template);record.update(registro_id=rid,titulo='Sistema de riego en Tacna '+str(i),enlace='https://hdl.handle.net/20.500.12969/'+str(100+i))
        f=copy.deepcopy(fact);f.update(registro_id=rid,anio_id=year,universidad_id='upt' if i%2 else 'unjbg')
        model['registros'].append(record);model['hechos'].append(f)
    store=ResearchDataStore(model,{'records':[]},proofs={})
    http=Mock();http.post.side_effect=AssertionError('Unexpected inference')
    return ResearchChatService(store,http=http),store,http

CASES=[
('Muestrame el de los 3 años',[2015,2017,2019]),('Todos',[2015,2017,2019]),('Los tres',[2015,2017,2019]),('Quiero los tres años',[2015,2017,2019]),('Incluye los años empatados',[2015,2017,2019]),('Las tesis de todos esos años',[2015,2017,2019]),('Todos los años empatados',[2015,2017,2019]),
('2015 y 2019',[2015,2019]),('Los dos primeros',[2015,2017]),('Los dos últimos',[2017,2019]),('El más reciente',[2019]),('El más antiguo',[2015]),('El primero',[2015]),('La segunda opción',[2017]),('Todos menos 2017',[2015,2019]),('Excepto 2015',[2017,2019]),
('Entre 2015 y 2019',[2015,2016,2017,2018,2019]),('2015–2019',[2015,2016,2017,2018,2019]),('No incluyas 2017',None),('Los dos últimos años',[2017,2019]),('El más reciente de los tres años',[2019]),('El más antiguo de los 3 años',[2015]),('La segunda de las tres opciones',[2017]),('La última de las 3 opciones',[2019]),('El primer año de los tres',[2015]),('Los dos más recientes',[2017,2019]),('Muéstrame dos',None),('No todos',None),('Ninguno',None),('No sé cuál elegir',None),('2015 y 2025',None),('los cuatro años',None),('Que significan las opciones',None)]
PREFIXES=['','Por favor, ','Entonces ','Me interesa: ']

def run():
    results=[]
    for phrase,expected in CASES:
      for prefix in PREFIXES:
        chat,store,http=make_chat();turns=['Quiero buscar por tema','riego','El año con más publicaciones',prefix+phrase]
        started=time.perf_counter();error='';answer={}
        try:
          for turn in turns:answer=chat.ask(turn)
          if expected is None:
            passed=answer['kind']=='clarification' and chat.guide_state is not None and chat.guide_state.get('year_ranking',{}).get('winners')==[2015,2017,2019]
            observed=None
          else:
            filters=answer['report']['plan']['filters'];observed=filters.get('publication_years') or list(range(filters.get('publication_from'),filters.get('publication_to')+1))
            passed=observed==expected and answer['report']['selected_count']==sum(3 if y in (2015,2017,2019) else 1 for y in expected) and answer['report']['plan']['text_query']=='riego' and 'university' not in filters
            passed=passed and all(d['publication_year'] in expected for d in answer['report']['documents'])
          passed=passed and not http.post.called
        except Exception as exc:passed=False;observed=None;error=str(exc)
        finally:store.close()
        results.append({'turns':turns,'expected_years':expected,'observed_years':observed,'passed':passed,'error':error,'elapsed_ms':round((time.perf_counter()-started)*1000,2)})
    report={'scenario_count':len(results),'passed':sum(r['passed'] for r in results),'failed':sum(not r['passed'] for r in results),'results':results}
    (ROOT/'evaluation/dialogue_choice_cases.json').write_text(json.dumps([{'turns':r['turns'],'expected_years':r['expected_years']} for r in results],ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'evaluation/dialogue_choice_results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'scenario_count':len(results),'passed':report['passed'],'failed':[r for r in results if not r['passed']]},ensure_ascii=False))
    return report

if __name__=='__main__':sys.exit(0 if run()['failed']==0 else 1)
