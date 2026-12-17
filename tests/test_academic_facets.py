import unittest, copy
from unittest.mock import Mock
from test_research_chat import fixture,ResearchDataStore,ResearchChatService

class AcademicFacetsTest(unittest.TestCase):
    def chat(self,programs=None):
        model,snapshot,proofs=fixture()
        programs=programs or ['Ingeniería Civil','Ingeniería Civil','Ingeniería Ambiental','Informática y Sistemas','Odontología']
        for i in range(len(model['registros']),len(programs)):
            rid='hdl:20.500.12969/'+str(9000+i)
            record=copy.deepcopy(model['registros'][0]);record.update(registro_id=rid,titulo='Investigación en Tacna '+str(i),enlace='https://hdl.handle.net/20.500.12969/'+str(9000+i))
            fact=copy.deepcopy(model['hechos'][0]);fact.update(registro_id=rid,universidad_id='upt' if i%2 else 'unjbg',anio_id=2020+i%5)
            model['registros'].append(record);model['hechos'].append(fact)
        cache={'records':{}}
        for i,record in enumerate(model['registros']):
            cache['records'][record['registro_id']]={'dimensions':{'program':programs[i],'faculty':'Facultad de Ciencias de la Salud' if i==4 else 'Facultad de Ingeniería','school':'Escuela Profesional de '+programs[i]}}
        store=ResearchDataStore(model,{'records':[]},cache,proofs={});self.addCleanup(store.close)
        http=Mock();http.post.side_effect=AssertionError('No model for academic facets')
        return ResearchChatService(store,http=http),http
    def engineering_menu(self,chat):
        chat.ask('Quiero buscar por tema');chat.ask('Elegir un área')
        return chat.ask('Área ingeniería')
    def test_engineering_is_expanded_before_asking_years(self):
        chat,http=self.chat();a=self.engineering_menu(chat)
        self.assertEqual(a['kind'],'clarification')
        self.assertIn('especialidad de ingeniería',a['statements'][0]['text'])
        self.assertFalse('años de publicación te interesan' in a['statements'][0]['text'])
        labels=[c['label'] for c in a['choices']]
        self.assertTrue(any('Civil' in label for label in labels))
        self.assertTrue(any('Ambiental' in label for label in labels))
        self.assertTrue(any('Sistemas' in label for label in labels))
        self.assertFalse(any('Industrial' in label for label in labels))
        http.post.assert_not_called()
    def test_selecting_specialty_then_year_filters_actual_programs(self):
        chat,http=self.chat();a=self.engineering_menu(chat)
        selected=next(c for c in a['choices'] if c['label'].startswith('Ingeniería Civil'))
        a=chat.ask(selected['question']);self.assertIn('años de publicación',a['statements'][0]['text'])
        a=chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],2)
        self.assertTrue(all(d['program']=='Ingeniería Civil' for d in a['report']['documents']))
        self.assertNotIn('university',a['report']['plan']['filters'])
    def test_typed_engineering_also_opens_specialties(self):
        chat,http=self.chat();chat.ask('Quiero buscar por carrera')
        a=chat.ask('Ingeniería')
        self.assertIn('especialidad de ingeniería',a['statements'][0]['text'])
        a=chat.ask('Civil');self.assertIn('años de publicación',a['statements'][0]['text'])
    def test_full_broad_question_and_specialty_request_also_expand(self):
        for question in ['Qué tesis de Ingeniería tienes disponibles','Qué tipos de ingeniería tienes','Cuáles especialidades de ingeniería hay']:
            chat,http=self.chat()
            a=chat.ask(question)
            self.assertIn('especialidad de ingeniería',a['statements'][0]['text'])
            self.assertEqual(chat.guide_state['stage'],'specialty')
            http.post.assert_not_called()
    def test_all_specialties_still_exclude_unrelated_program(self):
        chat,http=self.chat();self.engineering_menu(chat)
        chat.ask('Todas las especialidades');a=chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],4)
        self.assertFalse(any(d['program']=='Odontología' for d in a['report']['documents']))
    def test_existing_university_and_manual_period_are_preserved(self):
        chat,http=self.chat();chat.ask('Cuántas tesis de UPT publicadas entre 2020 y 2024')
        self.engineering_menu(chat);chat.ask('Civil');a=chat.ask('Mantener periodo')
        self.assertEqual(a['report']['plan']['filters']['university'],['UPT'])
        self.assertEqual(a['report']['plan']['filters']['publication_from'],2020)
        self.assertEqual(a['report']['plan']['filters']['publication_to'],2024)
        self.assertEqual(a['report']['selected_count'],2)
    def test_health_also_lists_real_programs(self):
        chat,http=self.chat();chat.ask('Quiero buscar por tema');chat.ask('Elegir un área')
        a=chat.ask('Área salud')
        self.assertTrue(any('Odontología' in c['label'] for c in a['choices']))
        self.assertFalse(any('Ingeniería Civil' in c['label'] for c in a['choices']))
    def test_unclear_specialty_keeps_the_current_options(self):
        chat,http=self.chat();self.engineering_menu(chat)
        a=chat.ask('no sé cuál elegir')
        self.assertEqual(a['kind'],'clarification')
        self.assertEqual(chat.guide_state['stage'],'specialty')
        self.assertTrue(a['choices'])
    def test_pagination_preserves_all_available_options(self):
        programs=['Ingeniería Civil','Ingeniería Ambiental','Ingeniería Comercial','Ingeniería Mecánica','Ingeniería Industrial','Ingeniería Química','Ingeniería de Minas','Ingeniería Electrónica','Ingeniería Agroindustrial','Ingeniería Metalúrgica']
        chat,http=self.chat(programs)
        first=self.engineering_menu(chat)
        first_names={c['question'] for c in first['choices'] if c['question'].startswith('Elegir especialidad ')}
        self.assertEqual(len(first_names),6)
        self.assertTrue(any(c['question']=='Ver más especialidades' for c in first['choices']))
        second=chat.ask('Ver más especialidades')
        second_names={c['question'] for c in second['choices'] if c['question'].startswith('Elegir especialidad ')}
        self.assertEqual(len(second_names),4)
        self.assertFalse(first_names & second_names)
        self.assertEqual(len(first_names|second_names),len(programs))
        self.assertLessEqual(len(second['choices']),8)
        self.assertEqual(second['choice_limit'],8)
        http.post.assert_not_called()
    def test_user_can_change_area_or_topic_without_being_trapped_in_specialties(self):
        chat,http=self.chat();self.engineering_menu(chat)
        a=chat.ask('Elegir un área')
        self.assertEqual(chat.guide_state['stage'],'area')
        chat.ask('Área ingeniería')
        a=chat.ask('Refinar tema')
        self.assertEqual(chat.guide_state['stage'],'topic')
        self.assertIn('tema',a['statements'][0]['text'])
    def test_postgraduate_variants_are_grouped_under_the_same_specialty(self):
        chat,http=self.chat(['Ingeniería Civil','Maestría en Ingeniería Civil con mención en Estructuras','Ingeniería Ambiental','Informática y Sistemas','Odontología'])
        a=self.engineering_menu(chat);civil=next(c for c in a['choices'] if c['label'].startswith('Ingeniería Civil'))
        self.assertIn('2 tesis',civil['label'])
        chat.ask(civil['question']);a=chat.ask('Sin limitar el año')
        self.assertEqual(a['report']['selected_count'],2)

if __name__=='__main__':unittest.main()
