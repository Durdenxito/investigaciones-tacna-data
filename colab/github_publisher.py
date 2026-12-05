"""Atomic, incremental publication to the existing public data repository."""
import base64
import hashlib
import io
import csv
import json
import re
import requests
from datetime import datetime, timezone
from progressive_analysis import public_result, merge_results, shard_key, json_bytes, SNAPSHOT_FIELDS


class GitHubPublisher:
    def __init__(self, token, repository='Durdenxito/investigaciones-tacna-data', branch='main', session=None):
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', repository) or not re.fullmatch(r'[\w.-]+', branch):
            raise ValueError('Invalid publication repository or branch')
        self.root = 'https://api.github.com/repos/' + repository
        self.branch = branch
        self.http = session or requests.Session()
        self.http.headers.update({'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json'})

    def request(self, method, path, **kwargs):
        response = self.http.request(method, self.root + path, timeout=(10, 90), **kwargs)
        response.raise_for_status()
        return response.json()

    def read(self, path, commit):
        response = self.http.request('GET', self.root + '/contents/' + path, params={'ref': commit}, timeout=(10, 90))
        if response.status_code == 404:
            return None
        response.raise_for_status()
        entry = response.json()
        if entry.get('size', 0) > 20 * 1024**2:
            raise ValueError('Publication file exceeds its bound')
        if entry.get('encoding') == 'base64':
            return json.loads(base64.b64decode(entry['content']))
        blob = self.request('GET', '/git/blobs/' + entry['sha'])
        return json.loads(base64.b64decode(blob['content']))

    def publish(self, incoming, policy, snapshot_rows, errors=None):
        incoming = [public_result(row) for row in incoming]
        if not incoming and not errors:
            return {'status': 'no_changes'}
        for attempt in range(3):
            head = self.request('GET', '/git/ref/heads/' + self.branch)['object']['sha']
            parent = self.request('GET', '/git/commits/' + head)
            previous = self.read('data/analysis_snapshot.json', head) or {'schema_version': 1, 'records': []}
            prior_manifest = self.read('data/analysis_manifest.json', head) or {}
            previous_errors = self.read('data/analysis_errors.json', head) or {}
            merged_errors = {**previous_errors, **{rid:'processing_error' for rid in (errors or {})}}
            for row in incoming: merged_errors.pop(row['record_id'], None)
            records = {r['record_id']: r for r in previous['records']}
            files = {}
            touched = {shard_key(r['record_id']) for r in incoming}
            changed = False
            if previous_errors != merged_errors: changed = True
            if prior_manifest.get('analysis_policy') != policy:
                for rid, old in records.items():
                    if old.get('analysis_policy') != policy and old.get('processing_status') == 'completed':
                        records[rid] = {**old, 'processing_status':'pending', 'application_status':'not_analyzed', 'stale':True}
                        changed = True
            accepted = {}
            for key in touched:
                path = 'data/analysis/records/' + key + '.json'
                old = self.read(path, head) or {}
                merged = merge_results(old, [r for r in incoming if shard_key(r['record_id']) == key])
                if merged != old:
                    files[path] = json_bytes(merged); changed = True
                accepted.update(merged)
            for row in snapshot_rows:
                rid = row['record_id']
                current = records.get(rid)
                if rid in accepted:
                    proof = accepted[rid]
                    if row.get('analyzed_at') == proof['analyzed_at'] and (row.get('categorized_at') or '') == (proof.get('categorized_at') or ''):
                        if current and current.get('catalog_revision') and current['catalog_revision'] != row.get('catalog_revision'):
                            continue
                        if current != row: changed = True
                        records[rid] = row
                elif rid not in records or row.get('processing_status') == 'error' and current.get('processing_status') != 'completed':
                    if records.get(rid) != row: changed = True
                    records[rid] = row
            if not changed:
                return {'status': 'no_changes'}
            payload = {'schema_version': 1, 'records': sorted(records.values(), key=lambda r:r['record_id'])}
            content = json_bytes(payload)
            manifest = {'schema_version': 1, 'revision': hashlib.sha256(content).hexdigest(),
                        'snapshot': 'analysis_snapshot.json', 'generated_at': datetime.now(timezone.utc).isoformat(),
                        'record_count': len(records), 'analysis_policy': policy}
            files.update({'data/analysis_snapshot.json': content, 'data/analysis_manifest.json': json_bytes(manifest)})
            if previous_errors != merged_errors:
                files['data/analysis_errors.json'] = json_bytes(merged_errors)
            stream = io.StringIO(newline='')
            writer = csv.DictWriter(stream, fieldnames=SNAPSHOT_FIELDS, extrasaction='ignore'); writer.writeheader(); writer.writerows(payload['records'])
            files['data/analysis_features.csv'] = stream.getvalue().encode()
            tree = []
            for path, data in files.items():
                blob = self.request('POST', '/git/blobs', json={'encoding':'base64','content':base64.b64encode(data).decode()})
                tree.append({'path':path,'mode':'100644','type':'blob','sha':blob['sha']})
            created = self.request('POST', '/git/trees', json={'base_tree':parent['tree']['sha'], 'tree':tree})
            commit = self.request('POST', '/git/commits', json={'message':'data: publish thesis analysis batch [skip ci]',
                                  'tree':created['sha'], 'parents':[head]})
            response = self.http.request('PATCH', self.root + '/git/refs/heads/' + self.branch,
                                         json={'sha':commit['sha'], 'force':False}, timeout=(10, 90))
            if response.status_code in (409, 422):
                continue
            response.raise_for_status()
            return {'status':'published','commit':commit['sha'],'records':len(records)}
        raise RuntimeError('The data branch changed repeatedly; retry publication on the next batch')
