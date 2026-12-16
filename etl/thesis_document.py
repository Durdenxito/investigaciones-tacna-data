"""Bounded downloads and page-preserving extraction of public thesis PDFs."""
import hashlib
import io
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import requests
from repository_metadata import RepositoryClient

REPOSITORY_HOSTS = {'repositorio.upt.edu.pe', 'repositorio.unjbg.edu.pe', 'hdl.handle.net'}
MAX_BYTES = 60 * 1024 * 1024


def download_public_file(url, max_bytes=MAX_BYTES, get=None):
    get = get or RepositoryClient().get
    for _ in range(6):
        parts = urlsplit(url)
        if parts.scheme != 'https' or parts.hostname not in REPOSITORY_HOSTS or parts.port not in (None, 443) or parts.username or parts.password:
            raise ValueError('Only HTTPS URLs from the university repositories are allowed')
        with get(url, stream=True, allow_redirects=False) as response:
            if response.status_code in (301, 302, 303, 307, 308):
                url = urljoin(url, response.headers['Location'])
                continue
            response.raise_for_status()
            content = bytearray()
            for block in response.iter_content(65536):
                content.extend(block)
                if len(content) > max_bytes:
                    raise ValueError('Repository response exceeds the size limit')
            return bytes(content), url
    raise ValueError('Too many repository redirects')


def extract_page_text(page, content, index, alternative=None):
    try:
        resources = page.get('/Resources')
        resources = resources.get_object() if resources else {}
        fonts = resources.get('/Font') if isinstance(resources, dict) else None
        if fonts and any(font.get_object().get('/Encoding') == '/SymbolSetEncoding'
                         for font in fonts.get_object().values()):
            raise LookupError('unknown encoding: /SymbolSetEncoding')
        return page.extract_text() or '', 'pdf_text_layer'
    except LookupError as error:
        if 'unknown encoding' not in str(error).lower():
            raise
        import fitz
        if alternative is None:
            with fitz.open(stream=content, filetype='pdf') as document:
                return document[index].get_text('text') or '', 'pymupdf_text_layer'
        if 'document' not in alternative:
            alternative['document'] = fitz.open(stream=content, filetype='pdf')
        return alternative['document'][index].get_text('text') or '', 'pymupdf_text_layer'


def extract_pdf(content):
    from pypdf import PdfReader

    if len(content) > MAX_BYTES or not content.startswith(b'%PDF-'):
        raise ValueError('Invalid PDF or PDF larger than 60 MiB')
    reader = PdfReader(io.BytesIO(content))
    if reader.is_encrypted:
        raise ValueError('Encrypted PDFs require manual handling')
    if not 1 <= len(reader.pages) <= 1000:
        raise ValueError('Unsupported page count')
    pages = []
    alternative = {}
    try:
        for number, page in enumerate(reader.pages, 1):
            stream = page.get_contents()
            if stream and len(stream.get_data()) > 8 * 1024 * 1024:
                raise ValueError(f'Page {number} has an oversized content stream')
            text, text_method = extract_page_text(page, content, number - 1, alternative)
            pages.append({'page': number, 'text': text, 'text_status': text_method,
                          'needs_ocr': len(''.join(text.split())) < 40})
    finally:
        if 'document' in alternative:
            alternative['document'].close()
    return {'sha256': hashlib.sha256(content).hexdigest(), 'page_count': len(pages), 'pages': pages,
            'needs_ocr': any(p['needs_ocr'] for p in pages),
            'extractor': 'pypdf+pymupdf' if any(p['text_status'] == 'pymupdf_text_layer' for p in pages) else 'pypdf'}


def read_pdf(path):
    path = Path(path)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('PDF larger than 60 MiB')
    return extract_pdf(path.read_bytes())
