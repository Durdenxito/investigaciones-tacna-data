import unittest
from unittest.mock import Mock
from test_research_chat import fixture, ResearchDataStore, ResearchChatService

class PeakPublicationYearTest(unittest.TestCase):
    def make_chat(self,years):
        model,snapshot,proofs=fixture()
        for fact,year in zip(model['hechos'],years):fact['anio_id']=year
        store=ResearchDataStore(model,snapshot,proofs=proofs);self.addCleanup(store.close)
        http=Mock();http.post.side_effect=AssertionError('Ranking must not call model')
        chat=ResearchChatService(store,http=http)
        return chat,http
    def test_original_phrase_calculates_peak_and_returns_theses(self):
        chat,http=self.make_chat([2022,2022,2022,2023,2024])
        chat.ask('Quiero buscar por tema');chat.ask('riego')
        a=chat.ask('el año que tenga mas publicaciones')
        self.assertEqual(a['report']['plan']['filters'],{'publication_from':2022,'publication_to':2022})
        self.assertEqual(a['report']['plan']['text_query'],'riego')
        self.assertNotIn('university',a['report']['plan']['filters'])
        self.assertEqual(a['report']['selected_count'],3)
        self.assertEqual(len(a['report']['documents']),3)
        self.assertIn('2022',a['statements'][0]['text'])
        self.assertEqual(a['sources']['Y0']['counts'],{2022:3,2023:1,2024:1})
        http.post.assert_not_called()
    def test_university_topic_and_existing_period_are_respected(self):
        chat,http=self.make_chat([2022,2022,2022,2023,2024])
        chat.ask('Cuántas tesis de UPT publicadas entre 2023 y 2024')
        chat.ask('Acotar por año de publicación')
        a=chat.ask('El año con más tesis')
        self.assertEqual(a['report']['plan']['filters']['university'],['UPT'])
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2024)
        self.assertEqual(a['report']['selected_count'],1)
        http.post.assert_not_called()
    def test_ties_are_clarified_without_arbitrary_selection(self):
        chat,http=self.make_chat([2020,2020,2021,2021,2022])
        chat.ask('Quiero buscar por tema');chat.ask('riego')
        a=chat.ask('el año de mayor producción')
        self.assertEqual(a['kind'],'clarification')
        self.assertIn('empate',a['statements'][0]['text'])
        self.assertEqual(len(a['choices']),3)
        a=chat.ask(a['choices'][1]['question'])
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2021)
        self.assertEqual(a['report']['selected_count'],2)
        self.assertEqual(a['sources']['Y0']['winners'],[2020,2021])
        http.post.assert_not_called()
    def test_unknown_dates_are_excluded_not_invented(self):
        chat,http=self.make_chat([None,None,2022,2023,2023])
        chat.ask('Quiero buscar por tema');chat.ask('riego')
        a=chat.ask('el año con más publicaciones')
        self.assertEqual(a['sources']['Y0']['unknown_year_count'],2)
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2023)
    def test_empty_selection_keeps_guidance_and_scope(self):
        chat,http=self.make_chat([2022]*5)
        chat.ask('Quiero buscar por tema');chat.ask('tema_inexistente_123')
        a=chat.ask('el año con más publicaciones')
        self.assertEqual(a['kind'],'clarification')
        self.assertIn('No hay publicaciones con año identificado',a['statements'][0]['text'])
        self.assertIsNotNone(chat.guide_state)
        http.post.assert_not_called()
    def test_peak_year_can_be_requested_after_results_without_restarting_wizard(self):
        chat,http=self.make_chat([2022,2022,2022,2023,2024])
        chat.ask('Busco tesis sobre riego')
        a=chat.ask('El año con más publicaciones')
        self.assertEqual(a['report']['selected_count'],3)
        self.assertEqual(a['report']['plan']['text_query'],'riego')
        http.post.assert_not_called()

    def test_new_university_in_ranking_is_explicitly_applied(self):
        chat,http=self.make_chat([2022,2022,2023,2023,2024])
        chat.ask('Quiero buscar por tema');chat.ask('riego')
        a=chat.ask('El año con más publicaciones de UPT')
        self.assertEqual(a['report']['plan']['filters']['university'],['UPT'])
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2022)

if __name__=='__main__':unittest.main()
