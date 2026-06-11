import fitz
import subprocess
import os
import shutil
import zipfile
from pathlib import Path
import pymupdf4llm
import pdfplumber

def pdf_to_images(
    pdf_path: str,
    output_dir: str,
    fmt: str = 'png',
    dpi: int = 150
) -> list[str]:
    doc = fitz.open(pdf_path)
    os.makedirs(output_dir, exist_ok=True)
    saved = []

    for i, page in enumerate(doc):
        mat = fitz.Matrix(dpi/72, dpi/72)
        pix = page.get_pixmap(matrix=mat)
        path = f"{output_dir}/page_{i+1}.{fmt}"
        pix.save(path)
        saved.append(path)

    doc.close()
    return saved

def pdf_to_markdown(pdf_path: str) -> str:
    return pymupdf4llm.to_markdown(pdf_path)

def pdf_to_text(pdf_path: str) -> str:
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text += f"\n--- Page {i} ---\n"
            text += page.extract_text() or ""
    return text


def _is_libreoffice_available() -> bool:
    """Check if LibreOffice is installed and accessible."""
    return shutil.which('libreoffice') is not None or shutil.which('soffice') is not None


def _libreoffice_convert(
    input_path: str,
    output_dir: str,
    fmt: str
) -> str:
    lo_bin = shutil.which('libreoffice') or shutil.which('soffice')
    if not lo_bin:
        raise FileNotFoundError(
            "LibreOffice is not installed. "
            "Install it or use Docker (which includes it)."
        )
    cmd = [
        lo_bin,
        '--headless',
        '--convert-to', fmt,
        '--outdir', output_dir,
        input_path,
    ]
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=120
    )
    if result.returncode != 0:
        raise Exception(f"LibreOffice error: {result.stderr}")

    stem = Path(input_path).stem
    return f"{output_dir}/{stem}.{fmt}"


def pdf_to_word(pdf_path: str, output_dir: str) -> str:
    """Convert PDF to Word. Uses pdf2docx (Python) first, falls back to LibreOffice."""
    try:
        from pdf2docx import Converter
        os.makedirs(output_dir, exist_ok=True)
        stem = Path(pdf_path).stem
        output_path = os.path.join(output_dir, f"{stem}.docx")
        cv = Converter(pdf_path)
        cv.convert(output_path)
        cv.close()
        return output_path
    except ImportError:
        # pdf2docx not installed, try LibreOffice
        return _libreoffice_convert(pdf_path, output_dir, 'docx')


def pdf_to_excel(pdf_path: str, output_dir: str) -> str:
    """Convert PDF to Excel using pdfplumber to extract tables and xlsxwriter to write the sheet, avoiding Java/tabula dependencies."""
    import xlsxwriter
    os.makedirs(output_dir, exist_ok=True)
    stem = Path(pdf_path).stem
    output_path = os.path.join(output_dir, f"{stem}.xlsx")

    workbook = xlsxwriter.Workbook(output_path)
    
    with pdfplumber.open(pdf_path) as pdf:
        table_count = 0
        for page_num, page in enumerate(pdf.pages, 1):
            tables = page.extract_tables()
            for table in tables:
                if not table:
                    continue
                table_count += 1
                sheet_name = f"Page{page_num}_Table{table_count}"
                # Limit sheet name to 31 chars (Excel limit)
                if len(sheet_name) > 31:
                    sheet_name = sheet_name[:31]
                
                worksheet = workbook.add_worksheet(sheet_name)
                for row_idx, row in enumerate(table):
                    for col_idx, val in enumerate(row):
                        worksheet.write(row_idx, col_idx, str(val) if val is not None else "")
        
        # If no tables were found, export the text lines as a single sheet
        if table_count == 0:
            worksheet = workbook.add_worksheet("Text Content")
            text_data = pdf_to_text(pdf_path)
            row_idx = 0
            for line in text_data.split('\n'):
                if line.strip():
                    worksheet.write(row_idx, 0, line.strip())
                    row_idx += 1
                    
    workbook.close()
    return output_path


def pdf_to_ppt(pdf_path: str, output_dir: str) -> str:
    """Convert PDF to PowerPoint. Uses python-pptx, falls back to LibreOffice."""
    try:
        from pptx import Presentation
        from pptx.util import Inches
        os.makedirs(output_dir, exist_ok=True)
        stem = Path(pdf_path).stem
        output_path = os.path.join(output_dir, f"{stem}.pptx")

        doc = fitz.open(pdf_path)
        prs = Presentation()

        for i, page in enumerate(doc):
            # Render page as image
            pix = page.get_pixmap(dpi=150)
            img_path = os.path.join(output_dir, f"_slide_{i}.png")
            pix.save(img_path)

            # Add slide with the page image
            slide_layout = prs.slide_layouts[6]  # Blank layout
            slide = prs.slides.add_slide(slide_layout)
            slide.shapes.add_picture(
                img_path, Inches(0), Inches(0),
                width=Inches(10), height=Inches(7.5)
            )
            # Cleanup temp image
            os.remove(img_path)

        doc.close()
        prs.save(output_path)
        return output_path
    except ImportError:
        return _libreoffice_convert(pdf_path, output_dir, 'pptx')


def word_to_pdf(docx_path: str, output_dir: str) -> str:
    """Convert Word to PDF. Uses LibreOffice, docx2pdf, or pure Python fallback."""
    # 1. Try LibreOffice (most accurate, will be available in rebuilt Docker container)
    try:
        return _libreoffice_convert(docx_path, output_dir, 'pdf')
    except Exception as lo_err:
        # 2. Try docx2pdf (works on Windows/macOS if MS Word is installed)
        try:
            from docx2pdf import convert
            os.makedirs(output_dir, exist_ok=True)
            stem = Path(docx_path).stem
            output_path = os.path.join(output_dir, f"{stem}.pdf")
            convert(docx_path, output_path)
            return output_path
        except (ImportError, Exception) as docx2pdf_err:
            # 3. Pure Python fallback: parse using python-docx and write using reportlab
            try:
                from docx import Document as DocxDocument
                from reportlab.lib.pagesizes import A4
                from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
                from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
                
                os.makedirs(output_dir, exist_ok=True)
                stem = Path(docx_path).stem
                output_path = os.path.join(output_dir, f"{stem}.pdf")
                
                doc = SimpleDocTemplate(output_path, pagesize=A4)
                styles = getSampleStyleSheet()
                
                story = []
                docx_doc = DocxDocument(docx_path)
                
                for para in docx_doc.paragraphs:
                    text = para.text.strip()
                    if text:
                        if para.style.name.startswith('Heading'):
                            heading_style = ParagraphStyle(
                                'Heading',
                                parent=styles['Heading1'],
                                fontSize=16,
                                leading=20,
                                spaceAfter=10
                            )
                            story.append(Paragraph(text, heading_style))
                        else:
                            story.append(Paragraph(text, styles['Normal']))
                        story.append(Spacer(1, 6))
                
                # Check tables too
                for table in docx_doc.tables:
                    for row in table.rows:
                        row_text = " | ".join([cell.text.strip() for cell in row.cells if cell.text.strip()])
                        if row_text:
                            story.append(Paragraph(row_text, styles['Normal']))
                            story.append(Spacer(1, 4))
                
                if not story:
                    story.append(Paragraph("Empty Word Document", styles['Normal']))
                
                doc.build(story)
                return output_path
            except Exception as final_err:
                raise Exception(
                    f"All conversion methods failed. "
                    f"LibreOffice error: {str(lo_err)}. "
                    f"docx2pdf error: {str(docx2pdf_err)}. "
                    f"Fallback error: {str(final_err)}"
                )


def images_to_pdf(
    image_paths: list[str],
    output_path: str
) -> str:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4
    from PIL import Image

    c = canvas.Canvas(output_path, pagesize=A4)
    page_width, page_height = A4

    for img_path in image_paths:
        img = Image.open(img_path)
        img_width, img_height = img.size

        # Scale to fit page
        scale = min(
            page_width / img_width,
            page_height / img_height
        )
        new_width = img_width * scale
        new_height = img_height * scale

        x = (page_width - new_width) / 2
        y = (page_height - new_height) / 2

        c.drawImage(img_path, x, y, new_width, new_height)
        c.showPage()

    c.save()
    return output_path

def html_to_pdf(html_path: str, output_path: str) -> str:
    import weasyprint
    weasyprint.HTML(filename=html_path).write_pdf(output_path)
    return output_path

