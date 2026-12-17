import unittest
from unittest.mock import Mock
from test_research_chat import fixture, ResearchDataStore, ResearchChatService
from research_direct_statistics import interpret

class ThesisNavigationTest(unittest.TestCase):
    def setUp(self):
        m,s,p=fixture()
        # Add enough records for actual pagination, preserving independent IDs.
        import copy
        for i in range(6,14):
            rid='hdl:20.500.12969/'+str(i)
            record=copy.deepcopy(m['registros'][0]);record['registro_id']=rid;record['enlace']='https://hdl.handle.net/20.500.12969/'+str(i);record['titulo']='Riego en Tacna '+str(i)
            m['registros'].append(record)
            fact=copy.deepcopy(m['hechos'][0]);fact['registro_id']=rid;m['hechos'].append(fact)
        self.store=ResearchDataStore(m,s,proofs=p)
        self.addCleanup(self.store.close)
        self.http=Mock();self.http.post.side_effect=AssertionError('No inference in thesis navigation')
        self.chat=ResearchChatService(self.store,http=self.http)
    def test_count_already_returns_real_theses_and_more_has_no_duplicates(self):
        first=self.chat.ask('Total del catálogo')
        docs=first['report']['documents'];self.assertEqual(len(docs),5)
        self.assertTrue(all(d['title'] and d['url'].startswith('https://hdl.handle.net/') for d in docs))
        choice=next(c for c in first['suggestions'] if c['label']=='Ver más tesis')
        second=self.chat.ask(choice['question'])
        self.assertEqual(second['report']['page']['offset'],5)
        self.assertFalse({d['record_id'] for d in docs}&{d['record_id'] for d in second['report']['documents']})
        self.http.post.assert_not_called()
    def test_analysed_suggestion_preserves_university_and_returns_evidence(self):
        first=self.chat.ask('Cuántas tesis de UPT')
        result=self.chat.ask('solo analizadas')
        self.assertEqual(result['report']['plan']['filters'],{'university':['UPT'],'processing_status':['completed']})
        self.assertEqual(result['report']['selected_count'],2)
        self.assertTrue(result['report']['evidence'])
        self.assertTrue(all(d['university']=='UPT' for d in result['report']['documents']))
    def test_topic_discovery_returns_theses_without_model(self):
        result=self.chat.ask('Busco tesis de UPT sobre riego')
        self.assertTrue(result['report']['documents'])
        self.assertEqual(result['report']['plan']['text_query'],'riego')
        self.http.post.assert_not_called()
    def test_single_thesis_can_be_opened_as_details(self):
        result=self.chat.ask('Ver tesis hdl:20.500.12969/1')
        self.assertEqual(len(result['report']['documents']),1)
        self.assertEqual(result['report']['documents'][0]['record_id'],'hdl:20.500.12969/1')
        self.assertTrue(result['report']['evidence'])
    def test_execution_without_known_period_is_not_offered_as_available(self):
        result=self.chat.ask('Cuántas tesis de UPT entre 2020 y 2024')
        self.assertEqual(len(result['choices']),1)
        self.assertIn('No hay periodos completos',result['statements'][0]['text'])
    def test_empty_execution_explains_and_offers_publication(self):
        result=self.chat.ask('Cuántas tesis de UPT con ejecución entre 2020 y 2024')
        self.assertEqual(result['report']['selected_count'],0)
        self.assertIn('no prueba',result['statements'][0]['text'])
        self.assertTrue(any(c['label']=='Buscar por publicación' for c in result['suggestions']))
    def test_details_never_accept_unvalidated_ids_or_hidden_conditions(self):
        self.assertIsNone(interpret('Ver tesis ../../etc/passwd'))
        self.assertIsNone(interpret('Busco tesis sobre agua sin UPT'))

if __name__=='__main__':unittest.main()
