import unittest
from unittest.mock import Mock
from test_research_chat import fixture, ResearchDataStore, ResearchChatService

class GuidedDiscoveryTest(unittest.TestCase):
    def setUp(self):
        m,s,p=fixture();self.store=ResearchDataStore(m,s,proofs=p)
        self.addCleanup(self.store.close)
        self.http=Mock();self.http.post.side_effect=AssertionError('Guided discovery must not wait on model')
        self.chat=ResearchChatService(self.store,http=self.http)
    def test_complex_request_starts_with_topic_never_university_or_failure(self):
        a=self.chat.ask('Encuentra investigaciones para comparar aportes y metodología con evidencias')
        self.assertEqual(a['kind'],'clarification')
        self.assertIn('tema',a['statements'][0]['text'])
        self.assertIn('ambas universidades',a['statements'][0]['text'])
        self.assertNotIn('tiempo',a['statements'][0]['text'])
        self.assertFalse(any('universidad' in c['label'].lower() or 'UPT' in c['label'] for c in a['choices']))
        self.http.post.assert_not_called()
    def test_topic_then_year_yields_theses_from_both_catalogs(self):
        self.chat.ask('Quiero buscar por tema')
        a=self.chat.ask('riego')
        self.assertIn('años de publicación',a['statements'][0]['text'])
        a=self.chat.ask('2020–2024')
        self.assertEqual(a['report']['selected_count'],5)
        self.assertEqual(a['report']['plan']['text_query'],'riego')
        self.assertNotIn('university',a['report']['plan']['filters'])
        self.assertEqual({d['university'] for d in a['report']['documents']},{'UPT','UNJBG'})
        self.assertEqual(len(a['report']['documents']),5)
        self.http.post.assert_not_called()
    def test_existing_university_and_period_are_preserved_when_refining_topic(self):
        self.chat.ask('Cuántas tesis de UPT publicadas entre 2020 y 2022')
        self.chat.ask('Refinar tema')
        a=self.chat.ask('riego')
        self.assertIn('2020–2022',a['statements'][0]['text'])
        a=self.chat.ask('Mantener periodo')
        self.assertEqual(a['report']['plan']['filters'],{'university':['UPT'],'publication_from':2020,'publication_to':2022})
        self.assertEqual(a['report']['plan']['text_query'],'riego')
    def test_year_refinement_does_not_reset_academic_field(self):
        self.chat.ask('Qué tesis de Sistemas tienes disponibles')
        self.chat.ask('Acotar por año de publicación')
        a=self.chat.ask('2021')
        self.assertEqual(a['report']['plan']['filters']['program_contains'],'Sistemas')
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2021)
    def test_contribution_is_optional_and_warns_about_unclassified_records(self):
        self.chat.ask('Busco tesis sobre riego')
        a=self.chat.ask('Elegir tipo de aporte')
        self.assertIn('excluiré',a['statements'][0]['text'])
        a=self.chat.ask('Cualquier aporte')
        self.assertNotIn('contribution',a['report']['plan']['filters'])
        self.assertEqual(a['report']['selected_count'],5)
    def test_no_year_limit_is_explicit_and_does_not_limit_university(self):
        self.chat.ask('Quiero buscar por tema');self.chat.ask('riego')
        a=self.chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['plan']['filters'],{})
    def test_browser_recovery_command_retains_explicit_constraints(self):
        self.chat.ask('Guiar por tema: Busco antecedentes en UPT publicados entre 2020 y 2022')
        self.chat.ask('riego')
        a=self.chat.ask('Mantener periodo')
        self.assertEqual(a['report']['plan']['filters']['university'],['UPT'])
        self.assertEqual(a['report']['plan']['filters']['publication_to'],2022)
    def test_original_academic_field_and_publication_years_are_not_asked_again(self):
        a=self.chat.ask('Necesito investigaciones de Sistemas publicadas entre 2020 y 2022 para comparar sus aportes')
        self.assertIn('tipo de aporte',a['statements'][0]['text'])
        a=self.chat.ask('Cualquier aporte')
        self.assertEqual(a['report']['plan']['filters']['program_contains'],'Sistemas')
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2020)
        self.assertEqual(a['report']['plan']['filters']['publication_to'],2022)
        self.assertNotIn('university',a['report']['plan']['filters'])
        self.assertEqual(a['report']['selected_count'],3)

    def test_explicit_topic_and_publication_years_skip_redundant_questions(self):
        a=self.chat.ask('Quiero comparar investigaciones sobre riego publicadas entre 2020 y 2024 con sus evidencias')
        self.assertIn('tipo de aporte',a['statements'][0]['text'])
        a=self.chat.ask('Cualquier aporte')
        self.assertEqual(a['report']['plan']['text_query'],'riego')
        self.assertEqual(a['report']['selected_count'],5)
        self.assertNotIn('university',a['report']['plan']['filters'])

    def test_recovery_command_preserves_previous_selection(self):
        self.chat.ask('Busco tesis de UPT sobre riego')
        # A phrase not handled by the direct route can return through a guided recovery.
        self.assertIsNone(self.chat.try_direct('Profundiza'))
        a=self.chat.ask('Guiar por ano: Profundiza')
        a=self.chat.ask('2020–2022')
        self.assertEqual(a['report']['plan']['filters']['university'],['UPT'])
        self.assertEqual(a['report']['plan']['text_query'],'riego')

    def test_reset_and_session_isolation(self):
        self.chat.ask('Quiero buscar por tema');self.chat.ask('riego');self.chat.reset()
        self.assertIsNone(self.chat.guide_state)
        other=ResearchChatService(self.store,http=self.http)
        self.assertIsNone(other.guide_state)
    def test_known_academic_query_can_replace_an_unfinished_wizard(self):
        self.chat.ask('Quiero buscar por tema')
        a=self.chat.ask('Qué tesis de Sistemas tienes disponibles')
        self.assertTrue(a['report']['documents'])
        self.assertIsNone(self.chat.guide_state)

if __name__=='__main__':unittest.main()
