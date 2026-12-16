import csv
import base64
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'etl'), str(ROOT / 'colab')]
from progressive_analysis import public_result, snapshot, merge_results, source_revision, shard_key, preserve_feature_analyses
from thesis_processing import analysis_policy_signature, process_document
from thesis_catalog import write_json
from github_publisher import GitHubPublisher
from checkpoint_compatibility import migrate_legacy
from session_runner import run_session, save_checkpoint
from research_dimensions import categorization_signature


def result(rid='hdl:20.500.12969/1'):
    return {'record_id':rid, 'application_status':'no_real_application_documented', 'analysis_status':'completed',
            'pdf_sha256':'a'*64, 'pdf_pages':3, 'model':'qwen2.5:7b-instruct', 'analyzed_at':'2026-12-05T10:00:00+00:00',
            'processing_signature':'runtime', 'analysis_policy':'policy', 'claims':[]}


def model():
    return {'registros':[{'registro_id':'hdl:20.500.12969/1','titulo':'Study','abstract':'Tacna','enlace':'https://example.test'}],
            'hechos':[{'registro_id':'hdl:20.500.12969/1','menciona_tacna':True}]}


class ProgressiveTest(unittest.TestCase):
    def test_pending_error_and_stale_are_never_negative_applications(self):
        m = model(); rid = m['registros'][0]['registro_id']
        self.assertEqual(snapshot(m,{})['records'][0]['application_status'],'not_analyzed')
        self.assertEqual(snapshot(m,{},errors={rid:'failure'})['records'][0]['processing_status'],'error')
        row = result(); row['source_revision'] = source_revision(m['registros'][0])
        self.assertEqual(snapshot(m,{rid:row})['records'][0]['processing_status'],'completed')
        m['registros'][0]['abstract'] = 'Changed source'
        stale = snapshot(m,{rid:row})['records'][0]
        self.assertTrue(stale['stale']); self.assertEqual(stale['application_status'],'not_analyzed')

    def test_old_batches_do_not_overwrite_newer_results_and_internal_text_is_removed(self):
        new = result(); new['analyzed_at'] = '2026-12-06T10:00:00+00:00'
        old = result(); old['source_passages'] = {'private':'full PDF content'}
        merged = merge_results({new['record_id']:public_result(new)},[old])
        self.assertEqual(merged[new['record_id']]['analyzed_at'],new['analyzed_at'])
        self.assertNotIn('source_passages',public_result(old))

    def test_invented_pages_and_unsupported_positive_claims_cannot_be_published(self):
        bad = result(); bad['claims'] = [{'page':4,'quote':'outside PDF'}]
        with self.assertRaises(ValueError): public_result(bad)
        bad = result(); bad['application_status'] = 'real_application_documented'
        with self.assertRaisesRegex(ValueError,'evidence'): public_result(bad)

    def test_weekly_metadata_refresh_preserves_analysis_results(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder); m = model(); row = result(); row['source_revision']=source_revision(m['registros'][0])
            row['claims']=[{'dimension':'application_stage','label':'no_real_application_documented','page':1,'quote':'The study documents a proposal only.','section':'conclusions','evidence_role':'limitation'}]
            write_json(path/'modelo_web.json',m)
            write_json(path/'analysis/records'/(shard_key(row['record_id'])+'.json'),{row['record_id']:public_result(row)})
            with (path/'research_features.csv').open('w',newline='',encoding='utf-8') as stream:
                fields=['record_id','application_status','analysis_status','review_status','analyzed_at','analysis_model']
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerow({'record_id':row['record_id'],'application_status':'not_analyzed'})
            preserve_feature_analyses(path)
            with (path/'research_features.csv').open(encoding='utf-8',newline='') as stream:
                restored = next(csv.DictReader(stream))
            self.assertEqual(restored['application_status'],'no_real_application_documented')
            manifest=json.loads((path/'analysis_manifest.json').read_text())
            self.assertEqual(manifest['revision'],hashlib.sha256((path/'analysis_snapshot.json').read_bytes()).hexdigest())
            with (path/'research_evidence.csv').open(encoding='utf-8',newline='') as stream:
                self.assertEqual(next(csv.DictReader(stream))['quote'],row['claims'][0]['quote'])
            write_json(path/'analysis_manifest.json',{**manifest,'analysis_policy':'changed-policy'})
            preserve_feature_analyses(path)
            with (path/'research_features.csv').open(encoding='utf-8',newline='') as stream:
                self.assertEqual(next(csv.DictReader(stream))['analysis_status'],'stale_requires_reanalysis')

    def test_hardware_changes_do_not_change_classifier_policy(self):
        response=Mock();response.json.return_value={'models':[{'name':'qwen2.5:7b-instruct','digest':'q'},{'name':'embeddinggemma:latest','digest':'e'}]}
        with patch('thesis_processing.requests.get',return_value=response):
            with patch.dict('os.environ',{'THESIS_NUM_GPU':'0','THESIS_RUNTIME_ID':'CPU'}): a=analysis_policy_signature()
            with patch.dict('os.environ',{'THESIS_NUM_GPU':'999','THESIS_RUNTIME_ID':'T4'}): b=analysis_policy_signature()
        self.assertEqual(a,b)

    def test_same_pdf_with_changed_metadata_keeps_compatible_analysis(self):
        row=result();row['source_revision']='old'
        row.update(categorization_status='completed',categorization_signature=categorization_signature(row['model'],'policy'))
        with tempfile.TemporaryDirectory() as folder:
            from thesis_catalog import record_key
            write_json(Path(folder)/record_key(row['record_id'])/'assessment.json',row)
            with patch('thesis_processing.acquire',return_value={'sha256':'a'*64}) as acquire, patch('thesis_processing.audit_delivery') as classify:
                updated=process_document(row['record_id'],'Updated title',folder,signature='new-runtime',source_revision='new',policy='policy')
            self.assertEqual(updated['source_revision'],'new');classify.assert_not_called()
            self.assertTrue(acquire.call_args.kwargs['refresh'])

    def test_validated_runtime_cache_gets_policy_without_reclassification(self):
        row=result();row.pop('analysis_policy');row['source_revision']='current'
        row.update(categorization_status='completed',categorization_signature=categorization_signature(row['model'],'policy'))
        from thesis_catalog import record_key
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/record_key(row['record_id'])/'assessment.json';write_json(path,row)
            with patch('thesis_processing.acquire') as acquire:
                updated=process_document(row['record_id'],'Study',folder,signature='runtime',source_revision='current',policy='policy')
            acquire.assert_not_called()
            self.assertEqual(updated['analysis_policy'],'policy')
            self.assertEqual(json.loads(path.read_text())['processing_signature'],'runtime')

    def test_missing_methodology_is_backfilled_without_repeating_application_analysis(self):
        from thesis_catalog import record_key
        row=result();row['source_revision']='current'
        row['claims']=[{'dimension':'application_stage','label':row['application_status'],'page':1,'quote':'The work proposes a future improvement.','section':'conclusions'}]
        text='La investigación fue aplicada y de enfoque cuantitativo según el diseño metodológico.'
        document={'sha256':'a'*64,'page_count':3,'text_quality_version':2,'pages':[{'page':1,'text':'CONCLUSIONES\nThe work proposes a future improvement.'},{'page':2,'text':'METODOLOGÍA\n'+text}]}
        claims=[{'dimension':dimension,'label':label,'page':2,'quote':text,'section':'methodology'} for dimension,label in [('purpose','applied'),('approach','quantitative')]]
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/record_key(row['record_id'])/'assessment.json';write_json(path,row)
            with patch('thesis_processing.acquire',return_value=document),patch('thesis_processing.audit_delivery') as application,patch('thesis_processing.retrieve_evidence') as retrieval,patch('thesis_processing.classify_dimensions',return_value=({'purpose':'applied','approach':'quantitative'},claims)):
                updated=process_document(row['record_id'],'Study',folder,signature='new-runtime',source_revision='current',policy='policy')
            application.assert_not_called();retrieval.assert_not_called()
            self.assertEqual(updated['application_status'],row['application_status'])
            self.assertEqual(updated['processing_signature'],'runtime');self.assertEqual(updated['analyzed_at'],row['analyzed_at'])
            self.assertEqual(updated['categorization_processing_signature'],'new-runtime')
            self.assertEqual(public_result(updated)['research_dimensions']['approach'],'quantitative')
            self.assertEqual(updated['claims'][0],row['claims'][0])
            with patch('thesis_processing.acquire') as acquire:
                again=process_document(row['record_id'],'Study',folder,signature='another-runtime',source_revision='current',policy='policy')
            acquire.assert_not_called();self.assertEqual(again['categorized_at'],updated['categorized_at'])

    def test_methodology_failure_is_persisted_without_discarding_application(self):
        from thesis_processing import complete_categorization
        row=result();document={'sha256':'a'*64,'text_quality_version':2,'pages':[]}
        with tempfile.TemporaryDirectory() as folder,patch('thesis_processing.classify_dimensions',side_effect=ValueError('Invalid model schema')):
            value=complete_categorization(row,document,Path(folder),Path(folder)/'assessment.json',row['model'],'runtime','policy')
        self.assertEqual(value['application_status'],'no_real_application_documented')
        public=public_result(value);self.assertEqual(public['categorization_status'],'error')
        self.assertEqual(public['categorization_error_type'],'ValueError')

    def test_older_batch_cannot_remove_newer_methodology_enrichment(self):
        old=result();new=copy.deepcopy(old);new.update(categorized_at='2026-12-05T12:00:00+00:00',categorization_status='completed')
        merged=merge_results({new['record_id']:public_result(new)},[old])
        self.assertEqual(merged[new['record_id']]['categorization_status'],'completed')

    def test_source_change_keeps_checkpoint_available_for_pdf_verification(self):
        from session_runner import restore_checkpoints
        from thesis_catalog import record_key
        row=result();row['source_revision']='old';key=record_key(row['record_id'])
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);save_checkpoint(root/'drive'/key[:2]/(key+'.json'),row)
            count=restore_checkpoints(root/'drive',root/'cache','another-runtime','policy',{row['record_id']:'new'})
            self.assertEqual(count,1)
            restored=json.loads((root/'cache'/key/'assessment.json').read_text())
            self.assertEqual(restored['source_revision'],'old')
            m=model();self.assertEqual(snapshot(m,{row['record_id']:restored})['records'][0]['processing_status'],'pending')

    def test_older_snapshot_cannot_remove_newer_methodology(self):
        old=result();new=copy.deepcopy(old);new.update(categorized_at='2026-12-05T12:00:00+00:00',categorization_status='completed')
        remote=snapshot(model(),{new['record_id']:public_result(new)})
        publisher=GitHubPublisher('test-token',session=Mock(headers={}))
        def read(path,commit):
            if path=='data/analysis_snapshot.json':return remote
            if path=='data/analysis_manifest.json':return {'analysis_policy':'policy'}
            if path.startswith('data/analysis/records/'):return {new['record_id']:public_result(new)}
            return None
        def request(method,path,**kwargs):
            if path.startswith('/git/ref/'):return {'object':{'sha':'head'}}
            if path=='/git/commits/head':return {'tree':{'sha':'tree'}}
            raise AssertionError('An older category snapshot must not be published')
        publisher.read=Mock(side_effect=read);publisher.request=Mock(side_effect=request)
        self.assertEqual(publisher.publish([old],'policy',snapshot(model(),{old['record_id']:old})['records'])['status'],'no_changes')

    def test_legacy_migration_requires_exact_prior_runtime_policy_and_source(self):
        from progressive_analysis import POLICY_FILES
        from thesis_catalog import record_key
        response=Mock();response.json.return_value={'models':[{'name':'qwen2.5:7b-instruct','digest':'q'},{'name':'embeddinggemma:latest','digest':'e'}]}
        with tempfile.TemporaryDirectory() as folder:
            project=Path(folder)/'project';drive=Path(folder)/'drive';drive.mkdir()
            m=model();write_json(project/'data/modelo_web.json',m)
            sources={name:(ROOT/'etl'/name).read_bytes() for name in POLICY_FILES}
            sources['thesis_processing.py']=b'legacy processor'
            for name,content in sources.items():
                path=project/'etl'/name;path.parent.mkdir(exist_ok=True);path.write_bytes(content)
            with zipfile.ZipFile(drive/'previous_bundle.zip','w') as archive:
                for name,content in sources.items():archive.writestr('etl/'+name,content)
                archive.writestr('data/modelo_web.json',json.dumps(m))
            digest=hashlib.sha256()
            for name in ('application_assessment.py','thesis_sections.py','thesis_retrieval.py','thesis_ocr.py','thesis_processing.py','quality_gate.py','local_model.json'):digest.update(sources[name])
            digest.update(json.dumps({'num_gpu':999,'num_threads':2,'runtime':'T4'},sort_keys=True).encode())
            digest.update(json.dumps({'model':'qwen2.5:7b-instruct','digest':'q','embedding_digest':'e'},sort_keys=True).encode())
            old=result();old.pop('analysis_policy');old['processing_signature']=digest.hexdigest()
            key=record_key(old['record_id']);checkpoint=drive/'checkpoints'/key[:2]/(key+'.json')
            save_checkpoint(checkpoint,old)
            gate={'passed':True,'model':old['model'],'processing_signature':'new-gate'}
            write_json(drive/'previous_quality_gate.json',{**gate,'processing_signature':digest.hexdigest()})
            with patch('checkpoint_compatibility.requests.get',return_value=response),patch.dict('os.environ',{'THESIS_NUM_GPU':'999','THESIS_NUM_THREADS':'2','THESIS_RUNTIME_ID':'T4'}):
                self.assertEqual(migrate_legacy(project,drive,gate,'policy'),1)
                migrated=json.loads(checkpoint.read_text())
                self.assertEqual(migrated['processing_signature'],old['processing_signature'])
                self.assertEqual(migrated['compatibility_validated_by'],'new-gate')
                save_checkpoint(checkpoint,old)
                with patch.dict('os.environ',{'THESIS_RUNTIME_ID':'different GPU'}):
                    self.assertEqual(migrate_legacy(project,drive,gate,'policy'),0)
                (project/'etl/application_assessment.py').write_text('different rules')
                self.assertEqual(migrate_legacy(project,drive,gate,'policy'),0)
                self.assertNotIn('analysis_policy',json.loads(checkpoint.read_text()))

    def test_prefetch_and_failed_publication_preserve_drive_results(self):
        from thesis_catalog import record_key
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);project=root/'project';drive=root/'drive';drive.mkdir();store=root/'store';store.mkdir()
            m=model();second=copy.deepcopy(m['registros'][0]);second['registro_id']='hdl:20.500.12969/2'
            m['registros'].append(second);m['hechos'].append({'registro_id':second['registro_id'],'menciona_tacna':True})
            write_json(project/'data/modelo_web.json',m)
            queue=[{'record_id':r['registro_id'],'title':'Study','university':'UPT','publication_year':2024,'source_revision':source_revision(r)} for r in m['registros']]
            write_json(project/'data/catalog_queue.json',queue)
            with (project/'data/research_features.csv').open('w',encoding='utf-8',newline='') as stream:
                writer=csv.DictWriter(stream,fieldnames=['record_id','application_status','analysis_status','review_status','analyzed_at','analysis_model']);writer.writeheader()
                writer.writerows({'record_id':r['record_id'],'application_status':'not_analyzed'} for r in queue)
            gate={'model':'qwen2.5:7b-instruct','processing_signature':'runtime'}
            def process(rid,title,**kwargs):
                value=result(rid);value.update(source_revision=kwargs['source_revision'],analysis_policy=kwargs['policy'])
                write_json(store/record_key(rid)/'assessment.json',value);return value
            publisher=Mock();publisher.publish.side_effect=ConnectionError('offline')
            with patch('session_runner.shutil.disk_usage',return_value=Mock(free=10*1024**3)),patch('thesis_catalog.STORE',store),patch('quality_gate.require_gate',return_value=gate),patch('thesis_processing.analysis_policy_signature',return_value='policy'),patch('thesis_processing.process_document',side_effect=process),patch('thesis_catalog.acquire',return_value={}) as acquire:
                run_session(project,drive,publisher=publisher,prefetch=True)
            self.assertEqual(acquire.call_count,1)
            self.assertEqual(len(list((drive/'checkpoints').glob('*/*.json'))),2)
            self.assertEqual(json.loads((drive/'publication_status.json').read_text())['status'],'retry_pending')
            view=json.loads((drive/'analysis_snapshot.json').read_text())['records']
            self.assertTrue(all(r['processing_status']=='completed' for r in view))
            self.assertTrue((drive/'research_evidence.csv').exists())

    def test_publication_is_atomic_and_retries_a_branch_conflict(self):
        http=Mock();http.headers={}
        conflict=Mock(status_code=422);ok=Mock(status_code=200)
        http.request.side_effect=[conflict,ok]
        publisher=GitHubPublisher('test-token',session=http)
        publisher.read=Mock(return_value=None)
        counter={'value':0}
        def request(method,path,**kwargs):
            if '/git/ref/heads/' in path:return {'object':{'sha':'head'}}
            if path=='/git/commits/head':return {'tree':{'sha':'base'}}
            counter['value']+=1
            return {'sha':'object-'+str(counter['value'])}
        publisher.request=Mock(side_effect=request)
        row=result();view=snapshot(model(),{row['record_id']:public_result(row)})['records']
        outcome=publisher.publish([row],'policy',view)
        self.assertEqual(outcome['status'],'published')
        self.assertEqual(http.request.call_count,2)
        self.assertTrue(all(call.kwargs['json']['force'] is False for call in http.request.call_args_list))
        trees=[call for call in publisher.request.call_args_list if call.args[1]=='/git/trees']
        self.assertTrue(all(call.kwargs['json']['base_tree']=='base' for call in trees))
        self.assertTrue(all(all(entry['path'].startswith('data/analysis') for entry in call.kwargs['json']['tree']) for call in trees))

    def test_old_colab_catalog_cannot_replace_new_remote_metadata(self):
        http=Mock();http.headers={};http.request.return_value=Mock(status_code=200)
        publisher=GitHubPublisher('test-token',session=http)
        row=result();local=snapshot(model(),{row['record_id']:row})['records']
        remote=copy.deepcopy(local[0]);remote.update(catalog_revision='newer-catalog',processing_status='pending',application_status='not_analyzed')
        other={'record_id':'hdl:20.500.12969/2','processing_status':'pending','application_status':'not_analyzed'}
        def read(path,commit):
            if path=='data/analysis_snapshot.json':return {'schema_version':1,'records':[remote,other]}
            if path=='data/analysis_manifest.json':return {'analysis_policy':'policy'}
            return None
        blobs={};trees=[]
        def request(method,path,**kwargs):
            if '/git/ref/heads/' in path:return {'object':{'sha':'head'}}
            if path=='/git/commits/head':return {'tree':{'sha':'base'}}
            if path=='/git/blobs':
                key=str(len(blobs));blobs[key]=base64.b64decode(kwargs['json']['content']);return {'sha':key}
            if path=='/git/trees':trees.extend(kwargs['json']['tree'])
            return {'sha':'created'}
        publisher.read=Mock(side_effect=read);publisher.request=Mock(side_effect=request)
        publisher.publish([row],'policy',local)
        contents=json.loads(blobs[next(entry['sha'] for entry in trees if entry['path']=='data/analysis_snapshot.json')])
        records={r['record_id']:r for r in contents['records']}
        self.assertEqual(records[row['record_id']]['catalog_revision'],'newer-catalog')
        self.assertEqual(records[row['record_id']]['processing_status'],'pending')
        self.assertIn(other['record_id'],records)


if __name__=='__main__':unittest.main()
