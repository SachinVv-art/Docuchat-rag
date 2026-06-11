"""
DocuChat AI — PDF Text Extractor
Uses pdfplumber (primary) with PyMuPDF fallback.
"""
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> List[Dict]:
    """Extract text from a PDF file, page by page.

    Args:
        file_path: Path to the PDF file.

    Returns:
        List of dicts: [{'page_number': 1, 'text': '...'}, ...]
    """
    pages = []

    try:
        # Primary: pdfplumber (better for complex layouts)
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ''
                pages.append({
                    'page_number': i,
                    'text': text.strip(),
                })

        # Check if extraction worked
        total_text = sum(len(p['text']) for p in pages)
        if total_text > 100:
            logger.info(f'pdfplumber extracted {len(pages)} pages, {total_text} chars')
            return pages

        # Fallback to PyMuPDF if pdfplumber got little text
        logger.info('pdfplumber got minimal text, falling back to PyMuPDF')

    except Exception as exc:
        logger.warning(f'pdfplumber failed: {exc}, falling back to PyMuPDF')

    # Fallback: PyMuPDF
    try:
        import fitz  # PyMuPDF

        pages = []
        doc = fitz.open(file_path)
        for i, page in enumerate(doc, start=1):
            text = page.get_text()
            pages.append({
                'page_number': i,
                'text': text.strip(),
            })
        doc.close()

        total_text = sum(len(p['text']) for p in pages)
        logger.info(f'PyMuPDF extracted {len(pages)} pages, {total_text} chars')

    except Exception as exc:
        logger.error(f'Both extractors failed for {file_path}: {exc}')
        raise RuntimeError(f'Failed to extract text from PDF: {exc}')

    return pages
