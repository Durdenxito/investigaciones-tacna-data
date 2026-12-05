import importlib.util
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'etl'))
from thesis_document import extract_pdf, extract_page_text


class PdfRecoveryTest(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('fitz'), 'Optional PyMuPDF dependency')
    def test_known_unsupported_font_is_detected_before_pypdf_attempts_decoding(self):
        import fitz
        import io
        from pypdf import PdfReader
        from pypdf.generic import NameObject
        pdf = fitz.open(); page = pdf.new_page()
        page.insert_text((50, 50), 'Text that must be recovered using the alternative reader.')
        content = pdf.tobytes(); pdf.close()
        page = PdfReader(io.BytesIO(content)).pages[0]
        font = next(iter(page['/Resources']['/Font'].values())).get_object()
        font[NameObject('/Encoding')] = NameObject('/SymbolSetEncoding')
        with patch.object(page, 'extract_text') as unsupported_reader:
            text, method = extract_page_text(page, content, 0)
        unsupported_reader.assert_not_called()
        self.assertIn('must be recovered', text)
        self.assertEqual(method, 'pymupdf_text_layer')

    @unittest.skipUnless(importlib.util.find_spec('fitz'), 'Optional PyMuPDF dependency')
    def test_only_failed_page_uses_alternative_reader_and_keeps_page_numbers(self):
        import fitz
        from pypdf._page import PageObject
        pdf = fitz.open()
        for text in ('Methodology: the treatment was delivered to real participants.',
                     'Results: the observed measurements were recorded after delivery.'):
            page = pdf.new_page(); page.insert_text((50, 50), text)
        content = pdf.tobytes(); pdf.close()
        original = PageObject.extract_text
        calls = []
        def extract(page, *args, **kwargs):
            calls.append(page)
            if len(calls) == 1:
                raise LookupError('unknown encoding: /SymbolSetEncoding')
            return original(page, *args, **kwargs)
        with patch.object(PageObject, 'extract_text', autospec=True, side_effect=extract):
            result = extract_pdf(content)
        self.assertEqual([p['page'] for p in result['pages']], [1, 2])
        self.assertEqual([p['text_status'] for p in result['pages']], ['pymupdf_text_layer', 'pdf_text_layer'])
        self.assertIn('treatment was delivered', result['pages'][0]['text'])
        self.assertIn('observed measurements', result['pages'][1]['text'])
        self.assertEqual(result['extractor'], 'pypdf+pymupdf')
        self.assertFalse(result['needs_ocr'])

    def test_unrelated_lookup_errors_are_not_hidden(self):
        page = Mock()
        page.extract_text.side_effect = LookupError('unrelated resource failure')
        with self.assertRaisesRegex(LookupError, 'unrelated resource'):
            extract_page_text(page, b'', 0)

    def test_encryption_remains_rejected_before_any_page_fallback(self):
        import io
        from pypdf import PdfWriter
        pdf = PdfWriter(); pdf.add_blank_page(width=100, height=100); pdf.encrypt('secret')
        stream = io.BytesIO(); pdf.write(stream)
        with patch('thesis_document.extract_page_text') as reader, self.assertRaisesRegex(ValueError, 'Encrypted'):
            extract_pdf(stream.getvalue())
        reader.assert_not_called()


if __name__ == '__main__':
    unittest.main()
