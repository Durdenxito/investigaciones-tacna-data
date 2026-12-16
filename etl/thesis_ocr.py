"""Spanish local OCR for raster pages; blank pages are not missing thesis text."""
import os
from pathlib import Path
import sys


def recover_document_text(document, pdf_path, enable_ocr=True):
    import fitz
    from PIL import Image

    os.environ.setdefault('OMP_THREAD_LIMIT', '2')
    reader = fitz.open(pdf_path)
    api = None
    missing = []
    blank = []
    try:
        for row in document['pages']:
            if len(''.join(row['text'].split())) >= 40:
                row['needs_ocr'] = False
                continue
            page = reader[row['page'] - 1]
            rectangles = [fitz.Rect(info['bbox']) for info in page.get_image_info()]
            large_image = any(rect.get_area() >= page.rect.get_area() * 0.20 for rect in rectangles)
            if not large_image:
                row['needs_ocr'] = False
                row['text_status'] = 'blank_or_nontext'
                blank.append(row['page'])
                continue
            if not enable_ocr:
                row['needs_ocr'] = True
                missing.append(row['page'])
                continue
            if api is None:
                if os.name == 'nt':
                    sys.path.insert(0, 'D:/Ollama/ocr/python')
                try:
                    import tesserocr
                except ImportError as error:
                    raise RuntimeError('Spanish OCR is not installed; see scripts/setup_thesis_ocr.ps1') from error
                api = tesserocr.PyTessBaseAPI(path=os.environ.get('THESIS_OCR_DATA', 'D:/Ollama/ocr/tessdata'), lang='spa+eng')
            scale = min(200 / 72, (20_000_000 / max(1, page.rect.get_area())) ** 0.5)
            pix = page.get_pixmap(matrix=fitz.Matrix(scale, scale), colorspace=fitz.csRGB, alpha=False)
            api.SetImage(Image.frombytes('RGB', [pix.width, pix.height], pix.samples))
            if not api.Recognize(timeout=15000):
                row.update({'needs_ocr': True, 'text_status': 'ocr_timeout'})
                missing.append(row['page'])
                continue
            text = api.GetUTF8Text()
            confidence = api.MeanTextConf()
            if len(''.join(text.split())) >= 40 and confidence >= 40:
                row.update({'text': text, 'needs_ocr': False, 'text_status': 'ocr', 'ocr_confidence': confidence})
            else:
                row.update({'needs_ocr': True, 'text_status': 'ocr_unresolved', 'ocr_confidence': confidence})
                missing.append(row['page'])
    finally:
        if api is not None:
            api.End()
        reader.close()
    document.update({'needs_ocr': bool(missing), 'unresolved_ocr_pages': missing, 'blank_or_nontext_pages': blank,
                     'ocr_engine': 'tesseract-spa+eng', 'text_quality_version': 2})
    return document
