import sys, unittest
sys.path.insert(0,'tests')
from test_research_chat import fixture, plan, model_response, Mock, ResearchDataStore, ResearchChatService
class GroundingTest(unittest.TestCase):
    def test_unrequested_faculty_is_rejected_and_retried(self):
        model,snapshot,proofs=fixture()
        store=ResearchDataStore(model,snapshot,proofs=proofs,policy='policy')
        self.addCleanup(store.close)
        http=Mock()
        http.post.side_effect=[model_response(plan(intent='statistics',scope='catalog',filters={'faculty_contains':'Facultad de'})),model_response(plan(intent='statistics',scope='catalog'))]
        answer=ResearchChatService(store,http=http).ask('Distribuye por enfoque')
        self.assertEqual(answer['report']['statistics']['total_catalog'],5)
        self.assertEqual(answer['report']['plan']['filters'],{})
        self.assertEqual(http.post.call_count,2)
        schema=http.post.call_args_list[0].kwargs['json']['format']
        filters=schema['properties']['query']['anyOf'][1]['properties']['filters']['properties']
        self.assertNotIn('faculty_contains',filters)
        self.assertNotIn('program_contains',filters)
        self.assertNotIn('school_contains',filters)
        self.assertEqual(set(filters), {'approach'})
if __name__ == '__main__': unittest.main()
