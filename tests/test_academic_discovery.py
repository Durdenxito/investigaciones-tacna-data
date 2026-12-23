import unittest
from unittest.mock import Mock
from test_research_chat import fixture, ResearchDataStore, ResearchChatService
from research_direct_statistics import academic_request

class AcademicDiscoveryTest(unittest.TestCase):
    def setUp(self):
        model,snapshot,proofs=fixture()
        for record in snapshot['records']:
            record['program']='Odontología'
            record['school']='Escuela Profesional de Odontología'
        self.store=ResearchDataStore(model,snapshot,proofs=proofs)
        self.addCleanup(self.store.close)
        self.http=Mock();self.http.post.side_effect=AssertionError('No model for academic catalog')
        self.chat=ResearchChatService(self.store,http=self.http)
    def test_original_question_and_accents(self):
        for q in ['Que tesis de Odontologia tienes disponibles?','¿Qué tesis de Odontología tienes disponibles?','Muéstrame tesis de Odontología','Cuántas tesis de Odontologia hay']:
            a=self.chat.ask(q)
            self.assertEqual(a['execution'],'direct',q)
            self.assertEqual(a['report']['selected_count'],5,q)
            self.assertEqual(a['report']['plan']['filters'],{'program_contains':'Odontología'},q)
            self.assertEqual(len(a['report']['documents']),5)
        self.http.post.assert_not_called()
    def test_university_qualifier_and_followup(self):
        a=self.chat.ask('Qué tesis de Odontologia de la UPT hay disponibles')
        self.assertEqual(a['report']['selected_count'],3)
        b=self.chat.ask('ahora solo UNJBG')
        self.assertEqual(b['report']['selected_count'],2)
        self.assertEqual(b['report']['plan']['filters']['program_contains'],'Odontología')
    def test_unknown_degree_does_not_become_an_invented_academic_filter(self):
        a=self.chat.ask('Qué tesis de una carrera inventada tienes disponibles')
        self.assertEqual(a['kind'],'clarification')
        self.assertIsNone(a['report']['statistics'])
        self.http.post.assert_not_called()
    def test_hidden_qualifiers_are_not_dropped(self):
        for q in ['Qué tesis de Odontologia sin UPT hay','Qué tesis de Odontologia entre 2020 y 2024 hay']:
            self.assertIsNone(academic_request(q,self.store))

if __name__=='__main__':unittest.main()
