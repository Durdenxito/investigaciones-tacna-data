"""Completa OAI con el listado y las fichas HTML publicas de UPT."""
import re
import time
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlencode, urljoin, urlparse, unquote
import requests
from oai_metadata import collect_oai_records


class RepositoryClient:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = 'Mozilla/5.0'
        self.last = 0

    def get(self, url, **kwargs):
        for attempt in range(3):
            time.sleep(max(0, 1 - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            try:
                response = self.session.get(url, timeout=30, **kwargs)
                response.raise_for_status()
                response.encoding = 'utf-8'
                return response
            except requests.RequestException:
                if attempt == 2:
                    raise
                time.sleep(2 ** (attempt + 1))


class MetadataPageParser(HTMLParser):
    def __init__(self, content):
        super().__init__(convert_charrefs=True)
        self.links, self.item_links, self.cells, self.rows, self.text = [], [], [], [], []
        self.pdf_links = []
        self.title_depth = 0
        self.title_tag = None
        self.cell = None
        self.feed(content)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name') == 'citation_pdf_url' and attrs.get('content'):
            self.pdf_links.append(attrs['content'])
        if tag == 'link' and attrs.get('type') == 'application/pdf' and attrs.get('href'):
            self.pdf_links.append(attrs['href'])
        if not self.title_depth and 'artifact-title' in attrs.get('class', '').split():
            self.title_tag = tag
            self.title_depth = 1
        elif self.title_depth and tag == self.title_tag:
            self.title_depth += 1
        if tag == 'a' and attrs.get('href'):
            self.links.append(attrs['href'])
            if self.title_depth:
                self.item_links.append(attrs['href'])
        if tag == 'tr':
            self.cells = []
        if tag == 'td':
            self.cell = []

    def handle_endtag(self, tag):
        if tag == self.title_tag and self.title_depth:
            self.title_depth -= 1
            if not self.title_depth:
                self.title_tag = None
        if tag == 'td' and self.cell is not None:
            self.cells.append(''.join(self.cell).strip())
            self.cell = None
        if tag == 'tr' and self.cells:
            self.rows.append(self.cells)
            self.cells = []

    def handle_data(self, value):
        self.text.append(value)
        if self.cell is not None:
            self.cell.append(value)


def parse_full_record(content, handle, base):
    fields = {}
    for cells in MetadataPageParser(content).rows:
        if len(cells) >= 2:
            fields.setdefault(cells[0], []).append(cells[1])
    get = lambda key: fields.get(key, [])
    publication = next(iter(get('dc.date.issued')), '')
    result = {'handle': handle, 'titulo': next(iter(get('dc.title')), ''), 'universidad': 'UPT',
        'autores_lista': get('dc.contributor.author'), 'materias_lista': get('dc.subject') + get('dc.subject.ocde'),
        'abstract': next(iter(get('dc.description.abstract')), ''), 'fecha_publicacion': publication,
        'fechas': get('dc.date.accessioned') + get('dc.date.available') + get('dc.date.issued'),
        'anio': publication[:4] if re.match(r'^\d{4}', publication) else None,
        'enlace': next(iter(get('dc.identifier.uri')), f'{base}/handle/{handle}'),
        'academic_metadata': {key: get(key) for key in ('thesis.degree.discipline', 'thesis.degree.grantor', 'thesis.degree.level', 'thesis.degree.name') if get(key)},
        'academic_source': f'{base}/handle/{handle}?show=full',
        'document_types': get('dc.type'),
        'metodo': 'html', 'fuente': f'{base}/handle/{handle}?show=full'}
    if not result['titulo']:
        raise ValueError(f'Ficha incompleta: {handle}')
    return result


def enrich_academic_metadata(record, client=None):
    """Enrich one full-record HTML page without deriving organizational units from its topic."""
    from thesis_document import download_public_file
    handle = record.get('handle') or next(iter(re.findall(r'20\.500\.\d+/\d+', record.get('enlace', ''))), '')
    if record.get('universidad') not in ('UPT', 'UNJBG') or not handle:
        raise ValueError('A supported university and Handle are required for enrichment')
    base = 'https://repositorio.' + record['universidad'].lower() + '.edu.pe'
    url = f'{base}/handle/{handle}?show=full'
    client = client or RepositoryClient()
    content, source = download_public_file(url, max_bytes=5 * 1024 * 1024, get=client.get)
    parsed = parse_full_record(content.decode('utf-8'), handle, base)
    if not parsed['academic_metadata']:
        raise ValueError('No explicit academic metadata found; the repository may require another format')
    return {**{k: v for k, v in record.items() if k != 'academic_enrichment_error'},
            'academic_metadata': parsed['academic_metadata'], 'academic_source': source,
            'document_types': parsed['document_types']}


def resolve_thesis_pdf(record_id, client=None):
    """Reuse the configured HTML scraper; never guess between multiple thesis files."""
    match = re.fullmatch(r'hdl:(20\.500\.(12969|12510)/\d+)', record_id)
    if not match:
        raise ValueError('Automatic PDF discovery requires a UPT or UNJBG Handle')
    host = 'upt' if match[2] == '12969' else 'unjbg'
    page_url = f'https://repositorio.{host}.edu.pe/handle/{match[1]}?show=full'
    client = client or RepositoryClient()
    html = client.get(page_url).text
    page = MetadataPageParser(html)
    try:
        academic = parse_full_record(html, match[1], f'https://repositorio.{host}.edu.pe')
        if not isinstance(getattr(client, 'academic_records', None), dict):
            client.academic_records = {}
        client.academic_records[record_id] = {'academic_metadata': academic['academic_metadata'], 'academic_source': page_url}
    except ValueError:
        pass  # PDF discovery remains possible when the HTML lacks qualified academic fields.
    anchor_links = [link for link in page.links if
        ('/bitstream/' in link and urlparse(link).path.lower().endswith('.pdf')) or
        re.search(r'/bitstreams/[0-9a-f-]+/download$', urlparse(link).path)]
    links = (anchor_links or page.pdf_links) if host == 'upt' else (page.pdf_links or anchor_links)
    links = [urlparse(link)._replace(scheme='https').geturl()
             if link.startswith('http://repositorio.' + host + '.edu.pe/') else link for link in links]
    candidates = sorted({urljoin(page_url, link) for link in links
                         if parse_qs(urlparse(link).query).get('isAllowed', ['y'])[0].lower() != 'n'
                         })
    if len(candidates) > 1 and page.pdf_links:
        cited_names = {unquote(urlparse(link).path).rsplit('/', 1)[-1] for link in page.pdf_links}
        cited = [link for link in candidates if unquote(urlparse(link).path).rsplit('/', 1)[-1] in cited_names]
        if len(cited) == 1:
            candidates = cited
    if len(candidates) != 1:
        raise ValueError(f'Found {len(candidates)} PDF candidates; provide --pdf or --pdf-url explicitly')
    return candidates[0]


def complete_upt_catalog(records, get):
    base = 'https://repositorio.upt.edu.pe'
    offset, handles, seen_offsets = 0, set(), set()
    while True:
        if offset in seen_offsets:
            raise ValueError('Paginacion HTML repetida')
        seen_offsets.add(offset)
        url = base + '/browse?' + urlencode({'type':'dateissued','sort_by':2,'order':'ASC','rpp':100,'offset':offset})
        page = MetadataPageParser(get(url).text)
        total = re.search(r'Mostrando\s+ítems\s+[\d,]+-[\d,]+\s+de\s+([\d,]+)', ' '.join(page.text))
        if not total or not page.item_links:
            raise ValueError('No se pudo verificar el listado UPT')
        expected = int(total.group(1).replace(',', ''))
        for link in page.item_links:
            match = re.search(r'20\.500\.\d+/\d+', link)
            if match:
                handles.add(match.group())
        offsets = [int(parse_qs(urlparse(urljoin(url, link)).query).get('offset', [-1])[0])
                   for link in page.links if urlparse(urljoin(url, link)).path == '/browse']
        next_offsets = [value for value in offsets if value > offset]
        print(f'UPT HTML: {len(handles)}/{expected} identificadores', flush=True)
        if not next_offsets:
            break
        offset = min(next_offsets)
    if len(handles) != expected:
        raise ValueError(f'Cobertura UPT incompleta: {len(handles)}/{expected}')
    recovered = {r['handle'] for r in records}
    result = [r for r in records if r['handle'] in handles]
    for handle in sorted(handles - recovered):
        result.append(parse_full_record(get(f'{base}/handle/{handle}?show=full').text, handle, base))
        print(f'UPT: {len(result)}/{expected} fichas completas', flush=True)
    if {r['handle'] for r in result} != handles:
        raise ValueError('Las fichas no cubren el listado UPT')
    return result


def collect_repository_records(config):
    client = RepositoryClient()
    result, coverage = [], []
    for endpoint in config['oaipmh_endpoints']:
        records = collect_oai_records({'oaipmh_endpoints':[endpoint]}, get=client.get)
        if endpoint.get('completar_html'):
            records = complete_upt_catalog(records, client.get)
        if not records:
            raise ValueError(f'Fuente vacia: {endpoint["name"]}')
        result.extend(records)
        coverage.append({'universidad': endpoint['name'], 'registros': len(records),
                         'alcance': 'catalogo_completo', 'url': endpoint['url']})
    return result, coverage
