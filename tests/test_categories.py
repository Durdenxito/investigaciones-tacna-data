import json
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'etl'))
from academic_metadata import parse_academic_page
from research_features import academic_dimensions
from research_dimensions import classify_dimensions, DIMENSIONS, select_methodology_passages
from thesis_analysis import ollama_claims
from progressive_analysis import public_result


class CategoriesTest(unittest.TestCase):
    def test_qualified_metadata_preserves_sources_and_skips_deleted_items(self):
        xml=b'''<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListRecords><record><header><identifier>oai:repo:20.500.12969/1</identifier></header><metadata><dim xmlns="http://www.dspace.org/xmlns/dspace/dim"><field mdschema="thesis" element="degree" qualifier="discipline">Engineering</field><field mdschema="dc" element="type">info:eu-repo/semantics/bachelorThesis</field></dim></metadata></record><record><header status="deleted"><identifier>oai:repo:20.500.12969/2</identifier></header></record><resumptionToken>next</resumptionToken></ListRecords></OAI-PMH>'''
        rows,token=parse_academic_page(xml,'UPT','https://repositorio.upt.edu.pe/oai/request')
        self.assertEqual(token,'next');self.assertEqual(len(rows),1)
        row=rows['hdl:20.500.12969/1'];self.assertIn('metadataPrefix=dim',row['academic_source'])
        self.assertEqual(row['academic_metadata']['thesis.degree.discipline'],['Engineering'])
        self.assertEqual(academic_dimensions(row)['degree_level'],'undergraduate')
        with self.assertRaisesRegex(ValueError,'another repository'):parse_academic_page(xml,'UNJBG','https://example.test')

    def test_faculty_mapping_requires_academic_program_and_degree_not_topic(self):
        mappings=json.loads((ROOT/'etl/academic_units.json').read_text(encoding='utf-8'))
        row={'universidad':'UNJBG','academic_metadata':{'thesis.degree.discipline':['Ingeniería de Minas'],'thesis.degree.level':['Título Profesional']}}
        result=academic_dimensions(row,mappings);self.assertEqual(result['faculty'],'Facultad de Ingeniería')
        row['academic_metadata']['thesis.degree.level']=['Doctorado']
        self.assertEqual(academic_dimensions(row,mappings)['faculty'],'')
        self.assertEqual(academic_dimensions({'universidad':'UNJBG','titulo':'Ingeniería de Minas en Tacna'},mappings)['faculty'],'')
        row={'universidad':'UNJBG','academic_metadata':{'thesis.degree.discipline':['Informática y Sistemas'],'thesis.degree.grantor':['Universidad Nacional Jorge Basadre Grohmann. Escuela Profesional de Ingeniería en Informática y Sistemas'],'thesis.degree.level':['Título Profesional']}}
        self.assertEqual(academic_dimensions(row,mappings)['faculty'],'Facultad de Ingeniería')

    def test_document_type_can_supply_degree_and_explicit_school_is_normalized(self):
        row={'academic_metadata':{'thesis.degree.discipline':['Escuela Profesional de Ingeniería Civil']},'document_types':['info:eu-repo/semantics/bachelorThesis']}
        result=academic_dimensions(row)
        self.assertEqual(result['program'],'Ingeniería Civil');self.assertEqual(result['school'],'Escuela Profesional de Ingeniería Civil');self.assertEqual(result['degree_level'],'undergraduate')

    def test_semantic_dimensions_use_only_cited_passages_and_preserve_unknowns(self):
        text='La investigación fue de tipo aplicada y utilizó un enfoque cuantitativo en su metodología.'
        pages=[{'page':12,'text':text,'section':'methodology'}]
        payload={'claims':[{'dimension':'purpose','label':'applied','page':12,'quote':text,'section':'methodology'}]}
        with patch('research_dimensions.ollama_claims',return_value=payload) as model:
            dimensions,claims=classify_dimensions(pages,'test-model')
        self.assertEqual(model.call_args.kwargs['dimensions'],DIMENSIONS)
        self.assertEqual(dimensions['purpose'],'applied');self.assertEqual(dimensions['approach'],'not_identified')
        self.assertEqual(dimensions['execution_start_year'],'');self.assertEqual(claims[0]['page'],12)
        payload['claims'][0]['quote']='Texto inventado sin respaldo en las páginas originales.'
        with patch('research_dimensions.ollama_claims',return_value=payload),self.assertRaisesRegex(ValueError,'not present'):classify_dimensions(pages,'test-model')

    def test_unknown_category_is_not_published_as_a_documented_label(self):
        result={'record_id':'hdl:20.500.12969/1','application_status':'no_real_application_documented','analysis_status':'completed','pdf_sha256':'a'*64,'pdf_pages':2,'analyzed_at':'2026-12-05T10:00:00+00:00','claims':[],'research_dimensions':{'purpose':'applied'}}
        with self.assertRaisesRegex(ValueError,'supporting citation'):public_result(result)

    def test_dimension_adapter_sends_only_requested_fields_and_gpu_configuration(self):
        text='El enfoque metodológico es cuantitativo y utiliza mediciones realizadas en el estudio.'
        payload=dict.fromkeys(DIMENSIONS);payload['approach']={'label':'quantitative','source_id':'p2_1','section':'methodology'}
        response=Mock();response.json.return_value={'message':{'content':json.dumps(payload)}}
        with patch('thesis_analysis.requests.post',return_value=response) as post,patch.dict('os.environ',{'THESIS_NUM_GPU':'999'}):
            report=ollama_claims([{'page':2,'text':text,'section':'methodology'}],'qwen2.5:7b-instruct',dimensions=DIMENSIONS)
        sent=post.call_args.kwargs['json']
        self.assertEqual(set(sent['format']['properties']),set(DIMENSIONS))
        self.assertEqual(sent['options']['num_gpu'],999)
        self.assertEqual(report['claims'][0]['quote'],text)
        self.assertNotIn('think',sent)

    def test_methodology_context_is_taken_from_document_even_if_application_retrieval_misses_it(self):
        document={'pages':[{'page':1,'text':'MARCO TEÓRICO\nAntecedentes que no describen el trabajo propio.'},{'page':2,'text':'METODOLOGÍA\nLa presente investigación es de tipo básica y enfoque cualitativo.'},{'page':3,'text':'RESULTADOS\nSe identificaron varias categorías de percepción.'}]}
        selected=select_methodology_passages(document,[{'page':3,'text':'Solo resultados de entrevistas anteriores.','section':'results'}])
        self.assertEqual(selected[0]['page'],2);self.assertEqual(selected[0]['section'],'methodology')
        self.assertFalse(any(p['page']==1 for p in selected))


if __name__=='__main__':unittest.main()
