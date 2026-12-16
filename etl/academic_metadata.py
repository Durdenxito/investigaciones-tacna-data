"""Harvest qualified academic fields without downloading theses or running models."""
import argparse
import json
import gzip
import re
import time
from pathlib import Path
from urllib.parse import urlencode
import xml.etree.ElementTree as ET

from repository_metadata import RepositoryClient

OAI = '{http://www.openarchives.org/OAI/2.0/}'
ACADEMIC_FIELDS = {'thesis.degree.discipline', 'thesis.degree.grantor', 'thesis.degree.level', 'thesis.degree.name'}


def add_dimensions(payload):
    from research_features import academic_dimensions
    mappings=json.loads(Path(__file__).with_name('academic_units.json').read_text(encoding='utf-8'))
    for row in payload['records'].values():
        row['dimensions']=academic_dimensions({**row,'universidad':row['university']},mappings)
    return payload


def publish_dimensions(output):
    output=Path(output)
    payload=add_dimensions(json.loads(output.read_text(encoding='utf-8')))
    records={rid:{'dimensions':row['dimensions'],'document_types':row.get('document_types',[])} for rid,row in payload['records'].items()}
    content=json.dumps({'schema_version':1,'updated_at':payload.get('updated_at',{}),'records':records},ensure_ascii=False,separators=(',',':')).encode()
    target=output.with_name('academic_dimensions.json')
    for path,data in ((target,content),(target.with_suffix('.json.gz'),gzip.compress(content,mtime=0))):
        temporary=path.with_suffix(path.suffix+'.tmp');temporary.write_bytes(data);temporary.replace(path)


def parse_academic_page(content, university, base):
    root = ET.fromstring(content)
    if root.tag != OAI + 'OAI-PMH':
        raise ValueError('Expected qualified OAI metadata')
    error = root.find(OAI + 'error')
    if error is not None:
        raise ValueError('OAI error: ' + (error.text or 'unknown'))
    rows = {}
    for record in root.findall('.//' + OAI + 'record'):
        header = record.find(OAI + 'header')
        if header is None or header.get('status') == 'deleted': continue
        identifier = header.findtext(OAI + 'identifier', '')
        handle = re.search(r'20\.500\.(12510|12969)/\d+', identifier)
        if not handle: continue
        expected = '12510' if university == 'UNJBG' else '12969'
        if handle[1] != expected: raise ValueError('Academic metadata belongs to another repository')
        fields, types = {}, []
        metadata = record.find(OAI + 'metadata')
        if metadata is None: continue
        for node in metadata.iter():
            if node.tag.split('}')[-1] != 'field' or not node.text: continue
            key = '.'.join(node.get(part) for part in ('mdschema', 'element', 'qualifier') if node.get(part))
            value = node.text.strip()
            if key in ACADEMIC_FIELDS and value: fields.setdefault(key, []).append(value)
            if key == 'dc.type' and value: types.append(value)
        if fields:
            rows['hdl:' + handle[0]] = {'university':university, 'academic_metadata':fields,
                'academic_source':base + '?' + urlencode({'verb':'GetRecord', 'metadataPrefix':'dim', 'identifier':identifier}),
                'document_types':types}
    token = root.find('.//' + OAI + 'resumptionToken')
    return rows, token.text.strip() if token is not None and token.text else None


def harvest(output, university):
    output = Path(output)
    payload = json.loads(output.read_text(encoding='utf-8')) if output.exists() else {'schema_version':1,'records':{}}
    base = 'https://repositorio.' + university.lower() + '.edu.pe/' + ('server/' if university == 'UNJBG' else '') + 'oai/request'
    client = RepositoryClient(); token = None; seen = set(); collected = {}
    for page in range(250):
        parameters = {'verb':'ListRecords', 'resumptionToken':token} if token else {'verb':'ListRecords', 'metadataPrefix':'dim'}
        response = client.get(base + '?' + urlencode(parameters))
        if len(response.content) > 8 * 1024**2: raise ValueError('Metadata page exceeds bound')
        rows, token = parse_academic_page(response.content, university, base)
        collected.update(rows)
        if page % 10 == 0 or not token: print(university, 'page', page + 1, 'academic records', len(collected), flush=True)
        if not token: break
        if token in seen: raise ValueError('Repeated OAI continuation')
        seen.add(token)
    else: raise ValueError('Academic harvest did not finish')
    if not collected: raise ValueError('Empty academic harvest; previous cache preserved')
    payload['records'].update(collected)
    add_dimensions(payload)
    payload.setdefault('updated_at', {})[university] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    output.parent.mkdir(parents=True,exist_ok=True)
    temporary=output.with_suffix('.tmp');temporary.write_text(json.dumps(payload,ensure_ascii=False,separators=(',',':')),encoding='utf-8');temporary.replace(output)
    publish_dimensions(output)


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',default='data/academic_metadata.json');parser.add_argument('--university',choices=['UPT','UNJBG']);parser.add_argument('--publish-only',action='store_true')
    args=parser.parse_args()
    if args.publish_only: publish_dimensions(args.output)
    elif args.university: harvest(args.output,args.university)
    else: parser.error('--university or --publish-only is required')
