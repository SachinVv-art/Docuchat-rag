import fitz
import pytesseract
from PIL import Image
import os
import tempfile

def ocr_pdf(
    pdf_path: str,
    output_path: str,
    lang: str = 'eng'
) -> dict:
    doc = fitz.open(pdf_path)
    out_doc = fitz.open()
    total_pages = len(doc)

    with tempfile.TemporaryDirectory() as tmpdir:
        for page_num in range(total_pages):
            page = doc[page_num]
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat)
            img_path = f"{tmpdir}/page_{page_num}.png"
            pix.save(img_path)

            img = Image.open(img_path)
            pdf_bytes = pytesseract.image_to_pdf_or_hocr(
                img,
                lang=lang,
                extension='pdf'
            )

            tmp_pdf = fitz.open("pdf", pdf_bytes)
            out_doc.insert_pdf(tmp_pdf)

    out_doc.save(output_path)
    out_doc.close()
    doc.close()

    return {
        'total_pages': total_pages,
        'output_path': output_path,
        'language': lang,
    }
