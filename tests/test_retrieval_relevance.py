import unittest, copy
from unittest.mock import Mock
from test_research_chat import fixture, ResearchDataStore, ResearchChatService, plan
from research_query_service import ResearchQueryService, meaningful_terms, validate_plan

class RetrievalRelevanceTest(unittest.TestCase):
    def setUp(self):
        model,snapshot,proofs=fixture()
        programs=['Ingeniería de Sistemas','Ingeniería de sistemas','Informática y Sistemas','Ingeniería Civil','Odontología']
        abstracts=['Software para sistemas de riego','Gestión del agua y sistemas','Informática y sistemas de control','Gestión de salud y agua','Salud bucal preventiva']
        for i,(record,analysis) in enumerate(zip(model['registros'],snapshot['records'])):
            analysis['program']=programs[i];analysis['school']='Escuela Profesional de '+programs[i]
            record['abstract']=abstracts[i]
        self.store=ResearchDataStore(model,snapshot,proofs=proofs);self.addCleanup(self.store.close)
        self.http=Mock();self.http.post.side_effect=AssertionError('No model in catalog retrieval')
        self.chat=ResearchChatService(self.store,http=self.http)
        self.query=ResearchQueryService(self.store)
    def test_abbreviated_career_is_confirmed_not_used_as_keywords(self):
        self.chat.ask('Quiero buscar por tema')
        a=self.chat.ask('Ing de sistemas')
        self.assertEqual(a['kind'],'clarification')
        self.assertIn('nombres distintos',a['statements'][0]['text'])
        self.assertEqual(len(a['choices']),2)
        a=self.chat.ask(a['choices'][0]['question'])
        self.assertIn('años de publicación',a['statements'][0]['text'])
        a=self.chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],2)
        self.assertEqual(a['report']['plan']['text_query'],'')
        self.assertEqual({d['program'].lower() for d in a['report']['documents']},{'ingeniería de sistemas'})
        self.assertNotIn('university',a['report']['plan']['filters'])
        self.http.post.assert_not_called()
    def test_including_related_programs_requires_choice_and_excludes_other_careers(self):
        self.chat.ask('Quiero buscar por tema')
        a=self.chat.ask('Ing. Sistemas')
        a=self.chat.ask(a['choices'][1]['question'])
        a=self.chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],3)
        self.assertTrue(all('sistemas' in d['program'].lower() for d in a['report']['documents']))
        self.assertEqual({d['university'] for d in a['report']['documents']},{'UPT','UNJBG'})
    def test_stopwords_never_create_matches(self):
        result=self.query.execute(plan(intent='search',scope='catalog',text_query='de la y'))
        self.assertEqual(result['selected_count'],0)
        self.assertEqual(result['search']['terms'],[])
    def test_all_topic_terms_are_required_not_any_one(self):
        result=self.query.execute(plan(intent='search',scope='catalog',text_query='salud bucal'))
        self.assertEqual(result['selected_count'],1)
        self.assertEqual(result['documents'][0]['record_id'],'hdl:20.500.12969/5')
        self.assertEqual(result['search']['terms'],['salud','bucal'])
    def test_connectors_do_not_turn_topic_into_everything(self):
        result=self.query.execute(plan(intent='search',scope='catalog',text_query='gestión del agua'))
        self.assertEqual({d['record_id'] for d in result['documents']},{'hdl:20.500.12969/2','hdl:20.500.12969/4'})
        self.assertEqual(result['search']['terms'],['gestion','agua'])
    def test_program_filter_is_parameterized_and_validated(self):
        with self.assertRaises(ValueError):validate_plan(plan(filters={'program_names':'Sistemas'}))
        result=self.query.execute(plan(scope='catalog',filters={'program_names':["%' OR 1=1 --"]}))
        self.assertEqual(result['selected_count'],0)
    def test_refining_topic_does_not_keep_a_year_automatically_chosen_for_old_topic(self):
        self.chat.ask('Quiero buscar por tema');self.chat.ask('riego')
        a=self.chat.ask('El año con más publicaciones')
        # The fixture has ties; select one of the tied years.
        if a['kind']=='clarification':a=self.chat.ask(a['choices'][0]['question'])
        self.assertIsNotNone(self.chat.last_year_selection)
        self.chat.ask('Refinar tema')
        a=self.chat.ask('salud bucal')
        self.assertNotIn('publication_from',self.chat.guide_state['plan']['filters'])
        self.assertNotIn('publication_to',self.chat.guide_state['plan']['filters'])
        a=self.chat.ask('El año con más publicaciones')
        self.assertEqual(a['report']['selected_count'],1)
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2024)
    def test_both_academic_options_use_the_confirmed_union_without_resetting_topic(self):
        self.chat.ask('Quiero buscar por tema')
        a=self.chat.ask('Ing de sistemas')
        a=self.chat.ask('las dos')
        self.assertIn('años de publicación',a['statements'][0]['text'])
        a=self.chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],3)
        self.assertTrue(all('sistemas' in d['program'].lower() for d in a['report']['documents']))

    def test_negation_words_are_not_removed_as_connectors(self):
        self.assertIn('sin',meaningful_terms('sin caries'))
        self.assertIn('no',meaningful_terms('no aplica'))

if __name__=='__main__':unittest.main()
