"""Read-only chat projection of the public catalog and compatible Drive analyses."""
import hashlib
import json
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import unicodedata

import requests

from progressive_analysis import public_result, source_revision

REPOSITORY = 'Durdenxito/investigaciones-tacna-data'
RAW_BASE = 'https://raw.githubusercontent.com/' + REPOSITORY + '/'
APPLICATION_STATES = ('real_application_documented', 'no_real_application_documented', 'insufficient_evidence')
FIELDS = ('record_id', 'title', 'abstract', 'subjects', 'university', 'publication_year', 'url',
          'faculty', 'school', 'program', 'degree_level', 'purpose', 'approach', 'contribution',
          'execution_start_year', 'execution_end_year', 'application_status', 'processing_status',
          'categorization_status', 'review_status')


def normalize(value):
    return ''.join(c for c in unicodedata.normalize('NFD', str(value or '').casefold())
                   if unicodedata.category(c) != 'Mn')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def download(path, url, http):
    response = http.get(url, stream=True, timeout=(10, 90))
    try:
        response.raise_for_status()
        content = bytearray()
        for chunk in response.iter_content(65536):
            content.extend(chunk)
            if len(content) > 64 * 1024**2:
                raise ValueError('Archivo de chat demasiado grande')
        json.loads(content)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix('.tmp')
        temporary.write_bytes(content)
        temporary.replace(path)
    finally:
        response.close()


class ResearchDataStore:
    def __init__(self, model, snapshot, academics=None, proofs=None, proof_loader=None, policy=''):
        if model.get('schema_version') != 1 or not isinstance(snapshot.get('records'), list):
            raise ValueError('Formato de catalogo o snapshot incompatible')
        self.warnings = []
        self.proofs = dict(proofs or {})
        self.proof_loader = proof_loader
        self.policy = policy
        self.updated_at = snapshot.get('generated_at', model.get('generated_at', ''))
        self.rows = {}
        self.analyses = {row['record_id']: row for row in snapshot['records']}
        universities = {row['universidad_id']: row['sigla'] for row in model['universidades']}
        catalog = {row['registro_id']: row for row in model['registros']}
        subjects = {row['materia_id']: row['nombre'] for row in model.get('materias', [])}
        subject_names = {}
        for link in model.get('registro_materia', []):
            subject_names.setdefault(link['registro_id'], []).append(subjects[link['materia_id']])
        academic_rows = (academics or {}).get('records', {})
        for fact in model['hechos']:
            if fact.get('menciona_tacna') is not True:
                continue
            rid = fact['registro_id']
            record = catalog[rid]
            analysis = self.analyses.get(rid, {})
            row = dict.fromkeys(FIELDS, '')
            row.update(record_id=rid, title=record['titulo'], abstract=record.get('abstract', ''),
                       subjects='; '.join(subject_names.get(rid, [])),
                       university=universities[fact['universidad_id']], publication_year=fact['anio_id'] or None,
                       url=record.get('enlace', ''), application_status='not_analyzed', processing_status='pending',
                       categorization_status='not_attempted', purpose='not_identified',
                       approach='not_identified', contribution='not_identified')
            row.update({key: value for key, value in analysis.items() if key in FIELDS})
            row.update({key: value for key, value in academic_rows.get(rid, {}).get('dimensions', {}).items()
                        if key in ('faculty', 'school', 'program', 'degree_level') and value})
            if analysis.get('stale') or (analysis.get('catalog_revision') and
                                         analysis['catalog_revision'] != source_revision(record)):
                row.update(application_status='not_analyzed', processing_status='pending',
                           categorization_status='not_attempted', purpose='not_identified',
                           approach='not_identified', contribution='not_identified',
                           execution_start_year='', execution_end_year='')
            row['_source_revision'] = source_revision(record)
            self.rows[rid] = row
        self.connection = sqlite3.connect(':memory:')
        self.connection.row_factory = sqlite3.Row
        self.connection.create_function('normalized', 1, normalize)
        self.connection.execute('CREATE TABLE research (' + ','.join(
            name + (' INTEGER' if name.endswith('_year') else ' TEXT') for name in FIELDS) + ')')
        self.rebuild()

    def rebuild(self):
        self.connection.execute('DELETE FROM research')
        self.connection.executemany('INSERT INTO research VALUES (' + ','.join('?' for _ in FIELDS) + ')',
                                    [tuple(row[key] or None for key in FIELDS) for row in self.rows.values()])
        self.connection.commit()
        self.connection.execute('PRAGMA query_only = ON')

    @classmethod
    def from_project(cls, project, persistent=None, refresh_public=True, http=None):
        """Pin public files to one Git commit; never edit ETL files or Drive checkpoints."""
        project = Path(project)
        http = http or requests.Session()
        data = project / 'data'
        base = RAW_BASE + 'main/data/'
        if refresh_public:
            try:
                response = http.get('https://api.github.com/repos/' + REPOSITORY + '/commits/main', timeout=(10, 30))
                response.raise_for_status()
                commit = response.json()['sha']
            except requests.RequestException:
                # Colab shares anonymous API quotas; git discovery does not need an API token.
                try:
                    result = subprocess.run(['git', 'ls-remote', 'https://github.com/' + REPOSITORY + '.git',
                                             'refs/heads/main'], check=True, capture_output=True, text=True,
                                            timeout=45, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'})
                    commit = result.stdout.split()[0]
                except (OSError, subprocess.SubprocessError, IndexError) as error:
                    raise RuntimeError('No se pudo consultar GitHub. Reintenta la carga del chat cuando vuelva la conexión.') from error
            if not re.fullmatch('[a-f0-9]{40}', commit):
                raise ValueError('Revision publica invalida')
            data = project / 'chat_cache' / commit
            base = RAW_BASE + commit + '/data/'
            for name in ('modelo_web.json', 'academic_dimensions.json', 'analysis_manifest.json', 'analysis_snapshot.json'):
                if not (data / name).exists():
                    download(data / name, base + name, http)
        manifest = read_json(data / 'analysis_manifest.json')
        raw_snapshot = (data / 'analysis_snapshot.json').read_bytes()
        if hashlib.sha256(raw_snapshot).hexdigest() != manifest['revision']:
            raise ValueError('El snapshot no coincide con su manifiesto')

        def load_shard(key):
            path = data / 'analysis' / 'records' / (key + '.json')
            if not path.exists():
                download(path, base + 'analysis/records/' + key + '.json', http)
            return read_json(path)

        store = cls(read_json(data / 'modelo_web.json'), json.loads(raw_snapshot),
                    read_json(data / 'academic_dimensions.json') if (data / 'academic_dimensions.json').exists() else {},
                    proof_loader=load_shard, policy=manifest.get('analysis_policy', ''))
        store.data_directory = data
        store.updated_at = manifest['generated_at']
        if persistent:
            store.include_checkpoints(Path(persistent) / 'checkpoints')
        return store

    def include_checkpoints(self, folder):
        added = skipped = 0
        for path in Path(folder).glob('*/*.json'):
            try:
                result = public_result(read_json(path))
                rid = result['record_id']
                row = self.rows.get(rid)
                if not row or result['source_revision'] != row['_source_revision'] or (
                        self.policy and result.get('analysis_policy') != self.policy):
                    skipped += 1
                    continue
                old = self.analyses.get(rid, {})
                def stamp(value):
                    def parsed(key):
                        return datetime.fromisoformat(value[key].replace('Z', '+00:00')) if value.get(key) else datetime.min.replace(tzinfo=timezone.utc)
                    return parsed('analyzed_at'), parsed('categorized_at')
                if stamp(result) < stamp(old):
                    continue
                self.proofs[rid] = result
                self.analyses[rid] = result
                row.update(application_status=result['application_status'], processing_status='completed',
                           categorization_status=result['categorization_status'], review_status=result['review_status'],
                           purpose='not_identified', approach='not_identified', contribution='not_identified',
                           execution_start_year='', execution_end_year='')
                row.update({key: value for key, value in result.get('research_dimensions', {}).items() if key in FIELDS})
                added += 1
            except (ValueError, KeyError, TypeError):
                skipped += 1
        if added:
            self.connection.execute('PRAGMA query_only = OFF')
            self.rebuild()
        if skipped:
            self.warnings.append(f'{skipped} checkpoints omitidos por incompatibilidad o formato invalido.')
        self.drive_results = added

    def evidence(self, record_id):
        expected = self.analyses.get(record_id, {})
        if self.rows[record_id]['processing_status'] != 'completed':
            return None
        proof = self.proofs.get(record_id)
        if proof is None and self.proof_loader:
            key = hashlib.sha256(record_id.encode()).hexdigest()[:2]
            try:
                batch = self.proof_loader(key)
                self.proofs.update(batch)
                proof = batch.get(record_id)
            except (requests.RequestException, ValueError, OSError):
                return None
        if not proof or proof.get('record_id') != record_id:
            return None
        if any(proof.get(key, '') != expected.get(key, '') for key in ('pdf_sha256', 'analyzed_at', 'categorized_at')):
            return None
        claims = proof.get('claims')
        if not isinstance(claims, list) or len(claims) > 16 or type(proof.get('pdf_pages')) is not int:
            return None
        if any(not isinstance(claim, dict) or type(claim.get('page')) is not int
               or not 1 <= claim['page'] <= proof['pdf_pages'] or not isinstance(claim.get('quote'), str)
               or not 1 <= len(claim['quote']) <= 6200 for claim in claims):
            return None
        return proof

    def options(self):
        return {key: sorted({str(row[key]) for row in self.rows.values() if row[key]})
                for key in ('university', 'faculty', 'degree_level', 'purpose', 'approach', 'contribution')}

    def close(self):
        self.connection.close()
