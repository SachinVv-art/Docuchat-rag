import fitz
import pypdf
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import io
import os

# ─────────────────────────────────────────
# 1. MERGE PDFs
# ─────────────────────────────────────────
def merge_pdfs(pdf_paths: list[str], output_path: str) -> str:
    writer = PdfWriter()
    for path in pdf_paths:
        reader = PdfReader(path)
        for page in reader.pages:
            writer.add_page(page)
    with open(output_path, 'wb') as f:
        writer.write(f)
    return output_path

# ─────────────────────────────────────────
# 2. SPLIT PDF
# ─────────────────────────────────────────
def split_pdf(
    pdf_path: str,
    output_dir: str,
    page_ranges: list = None
) -> list[str]:
    reader = PdfReader(pdf_path)
    outputs = []
    os.makedirs(output_dir, exist_ok=True)

    if not page_ranges:
        for i, page in enumerate(reader.pages):
            writer = PdfWriter()
            writer.add_page(page)
            out = f"{output_dir}/page_{i+1}.pdf"
            with open(out, 'wb') as f:
                writer.write(f)
            outputs.append(out)
    else:
        for start, end in page_ranges:
            writer = PdfWriter()
            for i in range(start-1, min(end, len(reader.pages))):
                writer.add_page(reader.pages[i])
            out = f"{output_dir}/pages_{start}-{end}.pdf"
            with open(out, 'wb') as f:
                writer.write(f)
            outputs.append(out)
    return outputs

# ─────────────────────────────────────────
# 3. COMPRESS PDF
# ─────────────────────────────────────────
def compress_pdf(
    input_path: str,
    output_path: str,
    level: str = 'medium'
) -> dict:
    original_size = os.path.getsize(input_path)
    doc = fitz.open(input_path)

    garbage_level = {'low': 1, 'medium': 3, 'high': 4}
    g = garbage_level.get(level, 3)

    doc.save(
        output_path,
        garbage=g,
        deflate=True,
        deflate_images=True,
        deflate_fonts=True,
        clean=True,
    )
    doc.close()

    compressed_size = os.path.getsize(output_path)
    savings = round((1 - compressed_size/original_size) * 100, 1)

    return {
        'original_mb': round(original_size / (1024*1024), 2),
        'compressed_mb': round(compressed_size / (1024*1024), 2),
        'savings_percent': savings,
    }

# ─────────────────────────────────────────
# 4. ROTATE PAGES
# ─────────────────────────────────────────
def rotate_pdf(
    pdf_path: str,
    output_path: str,
    degrees: int,
    pages: list = None
) -> str:
    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    for i, page in enumerate(reader.pages):
        if pages is None or (i + 1) in pages:
            page.rotate(degrees)
        writer.add_page(page)
    with open(output_path, 'wb') as f:
        writer.write(f)
    return output_path

# ─────────────────────────────────────────
# 5. ADD WATERMARK
# ─────────────────────────────────────────
def add_watermark(
    pdf_path: str,
    output_path: str,
    text: str = 'CONFIDENTIAL',
    opacity: float = 0.3,
    angle: int = 45,
    font_size: int = 50,
) -> str:
    packet = io.BytesIO()
    c = canvas.Canvas(packet, pagesize=letter)
    c.setFillColorRGB(0.5, 0.5, 0.5, opacity)
    c.setFont("Helvetica", font_size)
    c.saveState()
    c.translate(letter[0]/2, letter[1]/2)
    c.rotate(angle)
    c.drawCentredString(0, 0, text)
    c.restoreState()
    c.save()
    packet.seek(0)

    watermark_reader = PdfReader(packet)
    watermark_page = watermark_reader.pages[0]

    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    for page in reader.pages:
        page.merge_page(watermark_page)
        writer.add_page(page)

    with open(output_path, 'wb') as f:
        writer.write(f)
    return output_path

# ─────────────────────────────────────────
# 6. ENCRYPT PDF
# ─────────────────────────────────────────
def encrypt_pdf(
    pdf_path: str,
    output_path: str,
    password: str
) -> str:
    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)
    with open(output_path, 'wb') as f:
        writer.write(f)
    return output_path

# ─────────────────────────────────────────
# 7. DECRYPT PDF
# ─────────────────────────────────────────
def decrypt_pdf(
    pdf_path: str,
    output_path: str,
    password: str
) -> str:
    reader = PdfReader(pdf_path)
    if reader.is_encrypted:
        reader.decrypt(password)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    with open(output_path, 'wb') as f:
        writer.write(f)
    return output_path

# ─────────────────────────────────────────
# 8. REDACT PDF
# ─────────────────────────────────────────
def redact_pdf(
    pdf_path: str,
    output_path: str,
    search_terms: list[str]
) -> dict:
    doc = fitz.open(pdf_path)
    total_redactions = 0

    for page in doc:
        for term in search_terms:
            rects = page.search_for(term)
            for rect in rects:
                page.add_redact_annot(rect)
                total_redactions += 1
        page.apply_redactions()

    doc.save(output_path)
    doc.close()

    return {
        'total_redactions': total_redactions,
        'output_path': output_path,
    }

# ─────────────────────────────────────────
# 9. ADD TEXT TO PDF
# ─────────────────────────────────────────
def add_text_to_pdf(
    pdf_path: str,
    output_path: str,
    text: str,
    page_number: int = 1,
    x: float = 100,
    y: float = 100,
    font_size: int = 12,
    color: tuple = (0, 0, 0),
) -> str:
    doc = fitz.open(pdf_path)
    page = doc[page_number - 1]
    page.insert_text(
        (x, y),
        text,
        fontsize=font_size,
        color=color,
    )
    doc.save(output_path)
    doc.close()
    return output_path

# ─────────────────────────────────────────
# 10. EXTRACT TEXT
# ─────────────────────────────────────────
def extract_text(pdf_path: str) -> dict:
    import pdfplumber
    pages_text = {}
    full_text = ""

    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages, 1):
            text = page.extract_text() or ""
            pages_text[i] = text
            full_text += f"\n--- Page {i} ---\n{text}"

    return {
        'full_text': full_text,
        'pages': pages_text,
        'total_pages': len(pages_text),
        'total_chars': len(full_text),
    }

# ─────────────────────────────────────────
# 11. EXTRACT IMAGES
# ─────────────────────────────────────────
def extract_images(
    pdf_path: str,
    output_dir: str
) -> list[str]:
    doc = fitz.open(pdf_path)
    saved = []
    os.makedirs(output_dir, exist_ok=True)

    for page_num in range(len(doc)):
        page = doc[page_num]
        for img_index, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            ext = base_image["ext"]
            path = f"{output_dir}/page{page_num+1}_img{img_index+1}.{ext}"
            with open(path, 'wb') as f:
                f.write(image_bytes)
            saved.append(path)

    doc.close()
    return saved
