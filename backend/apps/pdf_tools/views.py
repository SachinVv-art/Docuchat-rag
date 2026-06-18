import os
import uuid
import zipfile
import tempfile
from django.http import FileResponse, JsonResponse
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.documents.models import Document
from services.pdf.manipulator import (
    merge_pdfs, split_pdf, compress_pdf,
    rotate_pdf, add_watermark, encrypt_pdf,
    decrypt_pdf, redact_pdf, add_text_to_pdf,
    extract_text, extract_images,
)
from services.pdf.ocr import ocr_pdf
from services.pdf.converter import (
    pdf_to_images, pdf_to_markdown, pdf_to_text,
    pdf_to_word, pdf_to_excel, pdf_to_ppt,
    word_to_pdf, images_to_pdf,
)

OUTPUT_DIR = "media/outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_output_path(ext: str) -> str:
    return f"{OUTPUT_DIR}/{uuid.uuid4()}.{ext}"

def file_response(path: str, filename: str):
    return FileResponse(
        open(path, 'rb'),
        as_attachment=True,
        filename=filename
    )

def zip_files(file_paths: list, zip_name: str) -> str:
    zip_path = get_output_path('zip')
    with zipfile.ZipFile(zip_path, 'w') as zf:
        for path in file_paths:
            zf.write(path, os.path.basename(path))
    return zip_path

# ─────────────────────────────────────────
# 1. MERGE PDFs
# ─────────────────────────────────────────
class MergePDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        doc_ids = request.data.get('document_ids', [])
        if len(doc_ids) < 2:
            return Response(
                {'error': 'Provide at least 2 document IDs'},
                status=400
            )

        docs = Document.objects.filter(
            id__in=doc_ids,
            user=request.user
        )
        if docs.count() < 2:
            return Response(
                {'error': 'Documents not found'},
                status=404
            )

        paths = [d.file.path for d in docs]
        output = get_output_path('pdf')

        try:
            merge_pdfs(paths, output)
            return file_response(output, 'merged.pdf')
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 2. SPLIT PDF
# ─────────────────────────────────────────
class SplitPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        ranges = request.data.get('page_ranges', None)

        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                paths = split_pdf(doc.file.path, tmpdir, ranges)
                zip_path = zip_files(paths, 'split_pages.zip')
                return file_response(zip_path, 'split_pages.zip')
            except Exception as e:
                return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 3. COMPRESS PDF
# ─────────────────────────────────────────
class CompressPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        level = request.data.get('level', 'medium')
        output = get_output_path('pdf')

        try:
            result = compress_pdf(doc.file.path, output, level)
            response = file_response(
                output,
                f"compressed_{doc.original_filename}"
            )
            response['X-Original-MB'] = str(result['original_mb'])
            response['X-Compressed-MB'] = str(result['compressed_mb'])
            response['X-Savings'] = str(result['savings_percent'])
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 4. ROTATE PDF
# ─────────────────────────────────────────
class RotatePDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        degrees = int(request.data.get('degrees', 90))
        pages = request.data.get('pages', None)
        output = get_output_path('pdf')

        if degrees not in [90, 180, 270]:
            return Response(
                {'error': 'Degrees must be 90, 180, or 270'},
                status=400
            )

        try:
            rotate_pdf(doc.file.path, output, degrees, pages)
            return file_response(
                output,
                f"rotated_{doc.original_filename}"
            )
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 5. ADD WATERMARK
# ─────────────────────────────────────────
class WatermarkPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        text = request.data.get('text', 'CONFIDENTIAL')
        opacity = float(request.data.get('opacity', 0.3))
        angle = int(request.data.get('angle', 45))
        font_size = int(request.data.get('font_size', 50))
        output = get_output_path('pdf')

        try:
            add_watermark(
                doc.file.path, output,
                text, opacity, angle, font_size
            )
            return file_response(
                output,
                f"watermarked_{doc.original_filename}"
            )
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 6. ENCRYPT PDF
# ─────────────────────────────────────────
class EncryptPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        password = request.data.get('password', '')
        if not password:
            return Response(
                {'error': 'Password is required'},
                status=400
            )
        output = get_output_path('pdf')

        try:
            encrypt_pdf(doc.file.path, output, password)
            return file_response(
                output,
                f"encrypted_{doc.original_filename}"
            )
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 7. DECRYPT PDF
# ─────────────────────────────────────────
class DecryptPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        password = request.data.get('password', '')
        output = get_output_path('pdf')

        try:
            decrypt_pdf(doc.file.path, output, password)
            return file_response(
                output,
                f"decrypted_{doc.original_filename}"
            )
        except Exception as e:
            return Response(
                {'error': 'Wrong password or not encrypted'},
                status=400
            )

# ─────────────────────────────────────────
# 8. REDACT PDF
# ─────────────────────────────────────────
class RedactPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        terms = request.data.get('terms', [])
        if not terms:
            return Response(
                {'error': 'Provide terms to redact'},
                status=400
            )
        output = get_output_path('pdf')

        try:
            result = redact_pdf(doc.file.path, output, terms)
            response = file_response(
                output,
                f"redacted_{doc.original_filename}"
            )
            response['X-Redactions'] = str(
                result['total_redactions']
            )
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 9. ADD TEXT TO PDF
# ─────────────────────────────────────────
class AddTextPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        text = request.data.get('text', '')
        page_number = int(request.data.get('page', 1))
        x = float(request.data.get('x', 100))
        y = float(request.data.get('y', 100))
        font_size = int(request.data.get('font_size', 12))
        output = get_output_path('pdf')

        if not text:
            return Response(
                {'error': 'Text is required'},
                status=400
            )

        try:
            add_text_to_pdf(
                doc.file.path, output,
                text, page_number, x, y, font_size
            )
            return file_response(
                output,
                f"edited_{doc.original_filename}"
            )
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 10. EXTRACT TEXT
# ─────────────────────────────────────────
class ExtractTextView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        download = request.data.get('download', False)

        try:
            result = extract_text(doc.file.path)

            if download:
                output = get_output_path('txt')
                with open(output, 'w', encoding='utf-8') as f:
                    f.write(result['full_text'])
                return file_response(output, 'extracted_text.txt')

            return Response(result)
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 11. EXTRACT IMAGES
# ─────────────────────────────────────────
class ExtractImagesView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            try:
                paths = extract_images(doc.file.path, tmpdir)
                if not paths:
                    return Response(
                        {'error': 'No images found in PDF'},
                        status=404
                    )
                zip_path = zip_files(paths, 'images.zip')
                return file_response(zip_path, 'extracted_images.zip')
            except Exception as e:
                return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 12. OCR PDF
# ─────────────────────────────────────────
class OCRPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        lang = request.data.get('language', 'eng')
        output = get_output_path('pdf')

        try:
            result = ocr_pdf(doc.file.path, output, lang)
            response = file_response(
                output,
                f"ocr_{doc.original_filename}"
            )
            response['X-Total-Pages'] = str(result['total_pages'])
            return response
        except Exception as e:
            return Response({'error': str(e)}, status=500)

# ─────────────────────────────────────────
# 13-20. CONVERSION VIEWS
# ─────────────────────────────────────────
class ConvertPDFView(APIView):
    permission_classes = [IsAuthenticated]

    FORMATS = {
        'word':     ('docx', pdf_to_word),
        'excel':    ('xlsx', pdf_to_excel),
        'ppt':      ('pptx', pdf_to_ppt),
        'markdown': ('md',   None),
        'text':     ('txt',  None),
    }

    def post(self, request, pk):
        doc = get_object_or_404(
            Document, pk=pk, user=request.user
        )
        fmt = request.data.get('format', '')

        if fmt not in self.FORMATS and fmt != 'images':
            return Response(
                {'error': f'Format must be one of: '
                 f'{", ".join(list(self.FORMATS.keys()) + ["images"])}'},
                status=400
            )

        try:
            if fmt == 'images':
                with tempfile.TemporaryDirectory() as tmpdir:
                    paths = pdf_to_images(doc.file.path, tmpdir)
                    zip_path = zip_files(paths, 'pages.zip')
                    return file_response(zip_path, 'pdf_images.zip')

            elif fmt == 'markdown':
                text = pdf_to_markdown(doc.file.path)
                output = get_output_path('md')
                with open(output, 'w') as f:
                    f.write(text)
                return file_response(output, 'document.md')

            elif fmt == 'text':
                text = pdf_to_text(doc.file.path)
                output = get_output_path('txt')
                with open(output, 'w') as f:
                    f.write(text)
                return file_response(output, 'document.txt')

            else:
                ext, converter = self.FORMATS[fmt]
                with tempfile.TemporaryDirectory() as tmpdir:
                    out = converter(doc.file.path, tmpdir)
                    return file_response(
                        out,
                        f"converted.{ext}"
                    )

        except Exception as e:
            return Response({'error': str(e)}, status=500)

class WordToPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        file = request.FILES.get('file')
        if not file:
            return Response(
                {'error': 'Upload a Word file'},
                status=400
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = f"{tmpdir}/input.docx"
            with open(input_path, 'wb') as f:
                for chunk in file.chunks():
                    f.write(chunk)

            try:
                out = word_to_pdf(input_path, tmpdir)
                return file_response(out, 'converted.pdf')
            except Exception as e:
                return Response({'error': str(e)}, status=500)

class ImagesToPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        files = request.FILES.getlist('images')
        if not files:
            return Response(
                {'error': 'Upload at least one image'},
                status=400
            )

        with tempfile.TemporaryDirectory() as tmpdir:
            image_paths = []
            for i, file in enumerate(files):
                path = f"{tmpdir}/image_{i}.{file.name.split('.')[-1]}"
                with open(path, 'wb') as f:
                    for chunk in file.chunks():
                        f.write(chunk)
                image_paths.append(path)

            output = get_output_path('pdf')
            try:
                images_to_pdf(image_paths, output)
                return file_response(output, 'images.pdf')
            except Exception as e:
                return Response({'error': str(e)}, status=500)
