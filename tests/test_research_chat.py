"""Chat tests use synthetic data and mocked Ollama; no model is started."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'etl'))
from progressive_analysis import source_revision
from research_chat_service import ResearchChatService
from research_data_store import ResearchDataStore
from research_query_service import ResearchQueryService, validate_plan


def fixture():
    records, facts, analyses, proofs = [], [], [], {}
    outcomes = ['real_application_documented', 'no_real_application_documented',
                'insufficient_evidence', 'not_analyzed', 'not_analyzed']
    for index, outcome in enumerate(outcomes, 1):
        rid = f'hdl:20.500.12969/{index}'
        record = {'registro_id': rid, 'titulo': f'Sistema de riego en Tacna {index}',
                  'abstract': 'Evaluación de cultivos y recursos hídricos.', 'enlace': 'https://hdl.handle.net/20.500.12969/' + str(index),
                  'fecha_publicacion': str(2019 + index), 'precision_fecha': 'anio'}
        records.append(record)
        facts.append({'registro_id': rid, 'universidad_id': 'upt' if index in (1, 2, 5) else 'unjbg',
                      'anio_id': 2019 + index, 'menciona_tacna': True})
        analyses.append({'record_id': rid, 'application_status': outcome,
                         'processing_status': 'completed' if index <= 3 else 'error' if index == 5 else 'pending',
                         'categorization_status': 'completed' if index == 1 else 'not_attempted',
                         'purpose': 'applied' if index == 1 else 'not_identified',
                         'approach': 'quantitative' if index == 1 else 'not_identified',
                         'contribution': 'software' if index == 1 else 'not_identified',
                         'faculty': 'Facultad de Ingeniería' if index != 3 else 'Facultad de Salud',
                         'school': 'Ingeniería de Sistemas', 'program': 'Sistemas',
                         'catalog_revision': source_revision(record), 'pdf_sha256': 'a' * 64,
                         'analyzed_at': '2026-12-05T00:00:00+00:00', 'review_status': 'pending'})
    rid = records[0]['registro_id']
    proofs[rid] = {'record_id': rid, 'pdf_sha256': 'a' * 64, 'pdf_pages': 15, 'analyzed_at': '2026-12-05T00:00:00+00:00',
                   'claims': [{'page': 8, 'dimension': 'application_stage', 'label': outcomes[0],
                               'quote': 'El sistema se implementó en la parcela de Tacna.', 'section': 'results'}]}
    model = {'schema_version': 1, 'registros': records, 'hechos': facts,
             'universidades': [{'universidad_id': 'upt', 'sigla': 'UPT'}, {'universidad_id': 'unjbg', 'sigla': 'UNJBG'}]}
    snapshot = {'records': analyses, 'generated_at': '2026-12-05T00:00:00+00:00'}
    return model, snapshot, proofs


def plan(**changes):
    return {'intent': 'explain', 'scope': 'analyzed', 'filters': {}, 'group_by': 'university',
            'text_query': '', 'limit': 6, **changes}


def model_response(payload):
    if isinstance(payload, dict) and 'intent' in payload:
        payload = {'decision': 'research', 'topic': None, 'query': payload}
    response = Mock()
    response.json.return_value = {'done_reason': 'stop', 'message': {'content': json.dumps(payload)}}
    return response


class ResearchChatTest(unittest.TestCase):
    def setUp(self):
        self.model, self.snapshot, self.proofs = fixture()
        self.store = ResearchDataStore(self.model, self.snapshot, proofs=self.proofs, policy='policy')
        self.addCleanup(self.store.close)
        self.query = ResearchQueryService(self.store)

    def test_rates_use_all_conclusive_analyses_and_exclude_pending_errors_insufficient(self):
        report = self.query.execute(plan(limit=1))
        self.assertEqual(report['statistics']['analyzed'], 3)
        self.assertEqual(report['statistics']['conclusive'], 2)
        self.assertEqual(report['statistics']['application_rate_pct'], 50)
        self.assertEqual(report['statistics']['analysis_coverage_pct'], 60)
        self.assertEqual(report['statistics']['pending'], 1)
        self.assertEqual(report['statistics']['errors'], 1)
        self.assertEqual(report['selected_count'], 3)
        self.assertEqual(len(report['documents']), 1)
        self.assertTrue(any('1 de 3' in warning for warning in report['warnings']))
        upt = next(row for row in report['groups'] if row['label'] == 'UPT')
        self.assertEqual(upt['application_rate_pct'], 50)
        unjbg = next(row for row in report['groups'] if row['label'] == 'UNJBG')
        self.assertIsNone(unjbg['application_rate_pct'])

    def test_positive_selection_does_not_turn_the_population_rate_into_100_percent(self):
        report = self.query.execute(plan(filters={'application_status': ['real_application_documented']}))
        self.assertEqual(report['selected_count'], 1)
        self.assertEqual(report['statistics']['application_rate_pct'], 50)
        self.assertEqual(report['statistics']['total_catalog'], 5)

    def test_statistical_questions_calculate_all_rows_without_loading_pdf_quotes(self):
        with patch.object(self.store, 'evidence') as evidence:
            report = self.query.execute(plan(intent='statistics'))
        evidence.assert_not_called()
        self.assertEqual(report['statistics']['analyzed'], 3)
        self.assertEqual(report['selected_count'], 3)
        self.assertEqual(len(report['groups']), 2)
        self.assertEqual(report['evidence'], {})
        self.assertEqual(report['documents'], [])

    def test_numeric_comparison_is_rendered_by_python_without_a_second_model_call(self):
        http = Mock(); http.post.side_effect = [model_response(plan(intent='compare'))]
        result = ResearchChatService(self.store, http=http).ask('Compara las tasas entre universidades')
        self.assertEqual(http.post.call_count, 1)
        self.assertEqual(len(result['statements']), 2)
        upt = next(row for row in result['statements'] if row['text'].startswith('UPT:'))
        self.assertIn('1 con aplicación documentada entre 2 análisis concluyentes (50.0 %)', upt['text'])
        self.assertEqual(upt['source_ids'], ['G2'])

    def test_methodological_distribution_names_unknowns_without_inventing_a_method(self):
        http = Mock(); http.post.side_effect = [model_response(plan(intent='statistics', group_by='approach'))]
        result = ResearchChatService(self.store, http=http).ask('Distribuye las tesis por enfoque')
        unknown = next(row for row in result['statements'] if 'Sin identificar' in row['text'])
        self.assertIn('2 coincidencias', unknown['text'])
        self.assertIn('4 investigaciones', unknown['text'])
        self.assertEqual(http.post.call_count, 1)

    def test_faculty_and_time_filters_use_actual_fields_and_normalize_accents(self):
        report = self.query.execute(plan(filters={'faculty_contains': 'ingenieria', 'publication_from': 2021, 'publication_to': 2021}))
        self.assertEqual(report['selected_count'], 1)
        self.assertEqual(report['documents'][0]['record_id'], 'hdl:20.500.12969/2')
        self.assertEqual(report['statistics']['application_rate_pct'], 0)

    def test_application_purpose_does_not_replace_real_application_status(self):
        report = self.query.execute(plan(filters={'purpose': ['applied']}))
        self.assertEqual(report['selected_count'], 1)
        self.assertTrue(any('subconjunto' in value for value in report['warnings']))

    def test_catalog_scope_can_list_pending_records(self):
        report = self.query.execute(plan(scope='catalog', filters={'application_status': ['not_analyzed']}))
        self.assertEqual(report['selected_count'], 2)

    def test_lexical_search_reports_its_limited_scope(self):
        report = self.query.execute(plan(text_query='hídricos'))
        self.assertEqual(report['selected_count'], 3)
        self.assertTrue(any('no es una revision exhaustiva' in value for value in report['warnings']))

    def test_literal_filter_cannot_inject_sql(self):
        report = self.query.execute(plan(filters={'faculty_contains': "%' OR 1=1; DROP TABLE research; --"}))
        self.assertEqual(report['selected_count'], 0)
        self.assertEqual(self.query.execute(plan())['statistics']['total_catalog'], 5)

    def test_unknown_tools_sql_fields_and_bad_year_ranges_are_rejected(self):
        for invalid in (plan(sql='DELETE FROM research'), plan(group_by='sqlite_master'),
                        plan(filters={'sql': 'SELECT 1'}), plan(limit=True),
                        plan(filters={'publication_from': 2025, 'publication_to': 2020}),
                        plan(filters={'record_ids': ['https://attacker.example/']})):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_plan(invalid)

    def test_empty_population_has_no_fabricated_rate(self):
        report = self.query.execute(plan(filters={'publication_from': 2099}))
        self.assertEqual(report['selected_count'], 0)
        self.assertIsNone(report['statistics']['application_rate_pct'])

    def test_stale_result_is_not_presented_as_analyzed(self):
        self.snapshot['records'][0]['catalog_revision'] = 'changed'
        store = ResearchDataStore(self.model, self.snapshot, proofs=self.proofs)
        self.addCleanup(store.close)
        self.assertEqual(ResearchQueryService(store).execute(plan())['statistics']['analyzed'], 2)
        self.assertIsNone(store.evidence('hdl:20.500.12969/1'))

    def test_proof_with_a_different_pdf_or_categorization_revision_is_rejected(self):
        rid = 'hdl:20.500.12969/1'
        self.store.proofs[rid]['pdf_sha256'] = 'b' * 64
        self.assertIsNone(self.store.evidence(rid))
        self.store.proofs[rid]['pdf_sha256'] = 'a' * 64
        self.store.proofs[rid]['categorized_at'] = '2026-12-06T00:00:00+00:00'
        self.assertIsNone(self.store.evidence(rid))

    def test_read_only_projection_rejects_writes(self):
        with self.assertRaises(Exception):
            self.store.connection.execute('DELETE FROM research')

    def test_snapshot_hash_is_verified_before_reading_data(self):
        with tempfile.TemporaryDirectory() as folder:
            data = Path(folder) / 'data'; data.mkdir()
            (data / 'analysis_snapshot.json').write_text(json.dumps(self.snapshot), encoding='utf-8')
            (data / 'analysis_manifest.json').write_text(json.dumps({'revision': 'incorrect'}), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'manifiesto'):
                ResearchDataStore.from_project(folder, refresh_public=False)

    def test_public_refresh_downloads_one_pinned_revision_without_model_calls(self):
        http = Mock()
        commit = 'c' * 40
        raw_snapshot = json.dumps(self.snapshot).encode()
        files = {'modelo_web.json': json.dumps(self.model).encode(),
                 'academic_dimensions.json': b'{"records": {}}',
                 'analysis_manifest.json': json.dumps({'revision': hashlib.sha256(raw_snapshot).hexdigest(),
                     'generated_at': '2026-12-05T00:00:00+00:00', 'analysis_policy': 'policy'}).encode(),
                 'analysis_snapshot.json': raw_snapshot}
        def response_for(url, **kwargs):
            response = Mock()
            if '/commits/main' in url:
                response.json.return_value = {'sha': commit}
            else:
                self.assertIn('/' + commit + '/data/', url)
                response.iter_content.return_value = [files[url.rsplit('/', 1)[-1]]]
            return response
        http.get.side_effect = response_for
        with tempfile.TemporaryDirectory() as folder:
            store = ResearchDataStore.from_project(folder, http=http)
            self.addCleanup(store.close)
            self.assertEqual(len(store.rows), 5)
            self.assertFalse((Path(folder) / 'data').exists())
            self.assertEqual(http.get.call_count, 5)
            http.post.assert_not_called()

    def test_public_refresh_can_resolve_revision_when_anonymous_api_is_limited(self):
        http = Mock(); http.get.side_effect = requests.HTTPError('429 rate limit')
        with tempfile.TemporaryDirectory() as folder, patch('research_data_store.subprocess.run') as run:
            run.return_value.stdout = 'c' * 40 + '\trefs/heads/main\n'
            target = Path(folder) / 'chat_cache' / ('c' * 40); target.mkdir(parents=True)
            raw = json.dumps(self.snapshot).encode()
            (target / 'analysis_snapshot.json').write_bytes(raw)
            (target / 'analysis_manifest.json').write_text(json.dumps({'revision': hashlib.sha256(raw).hexdigest(),
                'generated_at': '2026-12-05T00:00:00+00:00'}), encoding='utf-8')
            (target / 'modelo_web.json').write_text(json.dumps(self.model), encoding='utf-8')
            (target / 'academic_dimensions.json').write_text('{"records": {}}', encoding='utf-8')
            store = ResearchDataStore.from_project(folder, http=http)
            self.addCleanup(store.close)
            self.assertEqual(len(store.rows), 5)
            self.assertEqual(run.call_args.args[0][0:2], ['git', 'ls-remote'])

    def test_chat_constructor_does_not_contact_or_activate_ollama(self):
        http = Mock()
        ResearchChatService(self.store, http=http)
        http.post.assert_not_called()

    def test_greetings_and_help_reply_without_querying_ollama_or_pdf_evidence(self):
        http = Mock()
        chat = ResearchChatService(self.store, http=http)
        for question in ('¡Hola!', 'Buenos días', 'Hola, ¿qué tal?', '¿Qué puedes hacer?', 'Gracias'):
            with self.subTest(question=question), patch.object(chat.query, 'execute') as execute:
                result = chat.ask(question)
                self.assertEqual(result['kind'], 'conversation')
                self.assertTrue(result['statements'][0]['text'])
                self.assertEqual(result['sources'], {})
                self.assertIsNone(result['report']['statistics'])
                execute.assert_not_called()
        http.post.assert_not_called()

    def test_greeting_prefix_does_not_hide_a_research_question(self):
        http = Mock()
        http.post.side_effect = [model_response(plan()), model_response({
            'answerability': 'supported', 'reason': 'none', 'source_ids': ['E1']})]
        chat = ResearchChatService(self.store, http=http)
        chat.ask('Hola, compara las universidades')
        self.assertEqual(http.post.call_count, 2)

    def test_thanking_the_assistant_preserves_previous_research_context(self):
        chat = ResearchChatService(self.store, http=Mock())
        chat.last_plan = plan(filters={'university': ['UPT']})
        chat.last_ids = ['hdl:20.500.12969/1']
        chat.ask('Muchas gracias')
        self.assertEqual(chat.last_plan['filters'], {'university': ['UPT']})
        self.assertEqual(chat.last_ids, ['hdl:20.500.12969/1'])

    def test_chat_runs_validated_query_and_references_original_pdf_page(self):
        http = Mock()
        http.post.side_effect = [model_response(plan(filters={'application_status': ['real_application_documented']})),
                                 model_response({'answerability': 'supported', 'reason': 'none', 'source_ids': ['E1']})]
        chat = ResearchChatService(self.store, http=http)
        result = chat.ask('¿Dónde se implementó?')
        self.assertEqual(result['sources']['E1']['page'], 8)
        self.assertIn('página PDF **8**', result['markdown'])
        self.assertEqual(http.post.call_count, 2)
        self.assertEqual(chat.last_ids, ['hdl:20.500.12969/1'])

    def test_invalid_query_is_retried_before_any_database_execution(self):
        http = Mock(); http.post.side_effect = [model_response(plan(group_by='DROP TABLE research'))] * 2
        chat = ResearchChatService(self.store, http=http)
        with patch.object(chat.query, 'execute') as execute, self.assertRaisesRegex(ValueError, 'consulta valida'):
            chat.ask('Compara universidades')
        execute.assert_not_called()

    def test_answer_with_invented_sources_is_never_displayed(self):
        http = Mock(); http.post.side_effect = [model_response(plan()), *[model_response({
            'answerability': 'supported', 'reason': 'none', 'source_ids': ['E999']
        })] * 2]
        chat = ResearchChatService(self.store, http=http)
        with self.assertRaisesRegex(ValueError, 'referencias validas'):
            chat.ask('Compara')
        self.assertEqual(chat.history, [])

    def test_follow_up_receives_previous_filters_and_reset_clears_them(self):
        http = Mock()
        answer = {'answerability': 'supported', 'reason': 'none', 'source_ids': ['E1']}
        previous = plan(filters={'publication_from': 2020})
        http.post.side_effect = [model_response(previous), model_response(answer), model_response(previous), model_response(answer)]
        chat = ResearchChatService(self.store, http=http)
        chat.ask('Desde 2020'); chat.ask('¿Y en UPT?')
        sent = json.loads(http.post.call_args_list[2].kwargs['json']['messages'][1]['content'])
        self.assertEqual(sent['last_plan']['filters'], {'publication_from': 2020})
        self.assertTrue(sent['previous_record_ids'])
        chat.reset()
        self.assertIsNone(chat.last_plan)
        self.assertEqual(chat.history, [])

    def test_drive_overlay_reuses_compatible_result_and_keeps_checkpoint_unchanged(self):
        rid = 'hdl:20.500.12969/2'
        result = {'record_id': rid, 'application_status': 'no_real_application_documented', 'analysis_status': 'completed',
                  'pdf_sha256': 'a' * 64, 'pdf_pages': 15, 'model': 'qwen2.5:7b-instruct',
                  'analyzed_at': '2026-12-05T01:00:00+00:00', 'analysis_policy': 'policy',
                  'source_revision': source_revision(self.model['registros'][1]), 'claims': [],
                  'categorization_status': 'completed', 'categorized_at': '2026-12-06T00:00:00+00:00'}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); target = root / '00' / 'result.json'; target.parent.mkdir()
            original = json.dumps(result).encode(); target.write_bytes(original)
            self.store.rows[rid]['purpose'] = 'basic'
            self.store.include_checkpoints(root)
            self.assertEqual(self.store.drive_results, 1)
            self.assertEqual(self.store.rows[rid]['categorization_status'], 'completed')
            self.assertEqual(self.store.rows[rid]['purpose'], 'not_identified')
            self.assertEqual(target.read_bytes(), original)
            result['analysis_policy'] = 'different'; target.write_text(json.dumps(result), encoding='utf-8')
            self.store.include_checkpoints(root)
            self.assertEqual(self.store.drive_results, 0)
            self.assertTrue(self.store.warnings)


if __name__ == '__main__':
    unittest.main()
