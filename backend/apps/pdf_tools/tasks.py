"""
DocuChat AI — PDF Tools App: Celery Tasks
Implements: TOOL-006 tasks for merge, split, compress, OCR, summarize
"""
import logging
import os
import traceback

from celery import shared_task
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)

OUTPUTS_DIR = os.path.join(settings.MEDIA_ROOT, 'outputs')
os.makedirs(OUTPUTS_DIR, exist_ok=True)


def _mark_complete(operation, output_path):
    operation.status = 'COMPLETED'
    operation.output_file_path = output_path
    operation.completed_at = timezone.now()
    operation.save()


def _mark_failed(operation, error):
    operation.status = 'FAILED'
    operation.error_message = str(error)[:2000]
    operation.save()


@shared_task(bind=True)
def run_merge(self, operation_id: str):
    from apps.pdf_tools.models import PDFOperation
    from apps.documents.models import Document

    operation = PDFOperation.objects.get(pk=operation_id)
    operation.status = 'PROCESSING'
    operation.save()

    try:
        doc_ids = operation.parameters.get('document_ids', [])
        documents = Document.objects.filter(pk__in=doc_ids, user=operation.user)
        file_paths = [doc.file.path for doc in documents]

        from services.pdf.manipulator import merge_pdfs
        output_path = os.path.join(OUTPUTS_DIR, f'merged_{operation_id}.pdf')
        merge_pdfs(file_paths, output_path)
        _mark_complete(operation, output_path)

    except Exception as exc:
        logger.error(f'Merge failed: {exc}\n{traceback.format_exc()}')
        _mark_failed(operation, exc)


@shared_task(bind=True)
def run_split(self, operation_id: str):
    from apps.pdf_tools.models import PDFOperation

    operation = PDFOperation.objects.get(pk=operation_id)
    operation.status = 'PROCESSING'
    operation.save()

    try:
        page_ranges = operation.parameters.get('page_ranges', '')
        file_path = operation.document.file.path

        from services.pdf.manipulator import split_pdf
        output_path = os.path.join(OUTPUTS_DIR, f'split_{operation_id}.pdf')
        split_pdf(file_path, page_ranges, output_path)
        _mark_complete(operation, output_path)

    except Exception as exc:
        logger.error(f'Split failed: {exc}\n{traceback.format_exc()}')
        _mark_failed(operation, exc)


@shared_task(bind=True)
def run_compress(self, operation_id: str):
    from apps.pdf_tools.models import PDFOperation

    operation = PDFOperation.objects.get(pk=operation_id)
    operation.status = 'PROCESSING'
    operation.save()

    try:
        quality = operation.parameters.get('quality', 'medium')
        file_path = operation.document.file.path

        from services.pdf.manipulator import compress_pdf
        output_path = os.path.join(OUTPUTS_DIR, f'compressed_{operation_id}.pdf')
        compress_pdf(file_path, output_path, quality)
        _mark_complete(operation, output_path)

    except Exception as exc:
        logger.error(f'Compress failed: {exc}\n{traceback.format_exc()}')
        _mark_failed(operation, exc)


@shared_task(bind=True)
def run_ocr(self, operation_id: str):
    from apps.pdf_tools.models import PDFOperation

    operation = PDFOperation.objects.get(pk=operation_id)
    operation.status = 'PROCESSING'
    operation.save()

    try:
        file_path = operation.document.file.path

        from services.pdf.ocr import ocr_pdf
        output_path = os.path.join(OUTPUTS_DIR, f'ocr_{operation_id}.pdf')
        ocr_pdf(file_path, output_path)
        _mark_complete(operation, output_path)

    except Exception as exc:
        logger.error(f'OCR failed: {exc}\n{traceback.format_exc()}')
        _mark_failed(operation, exc)


@shared_task(bind=True)
def run_summarize(self, operation_id: str):
    from apps.pdf_tools.models import PDFOperation

    operation = PDFOperation.objects.get(pk=operation_id)
    operation.status = 'PROCESSING'
    operation.save()

    try:
        from services.ai.rag_engine import summarize_document
        summary = summarize_document(str(operation.document.id))

        # Save summary as a text file
        output_path = os.path.join(OUTPUTS_DIR, f'summary_{operation_id}.txt')
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(summary)

        operation.parameters['summary'] = summary
        _mark_complete(operation, output_path)

    except Exception as exc:
        logger.error(f'Summarize failed: {exc}\n{traceback.format_exc()}')
        _mark_failed(operation, exc)
