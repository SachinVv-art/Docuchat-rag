"""
DocuChat AI — Documents App: Celery Tasks
Implements: TOOL-004 (PDF processing pipeline)
Enforces: RULE-006 (self-healing — error handling + status tracking)
"""
import logging
import os
import traceback

from celery import shared_task
from django.conf import settings

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=2, default_retry_delay=30)
def process_document(self, document_id: str):
    """
    Full PDF processing pipeline:
    1. Extract text from PDF
    2. Chunk text into segments
    3. Generate embeddings
    4. Build FAISS index
    """
    from apps.documents.models import Document, DocumentChunk

    try:
        document = Document.objects.get(pk=document_id)
        document.status = Document.Status.PROCESSING
        document.processing_progress = 0
        document.save(update_fields=['status', 'processing_progress'])

        file_path = document.file.path
        logger.info(f'Processing document: {document.title} ({document_id})')

        # ─── Step 1: Extract text (20%) ───
        from services.pdf.extractor import extract_text_from_pdf
        pages = extract_text_from_pdf(file_path)
        document.page_count = len(pages)
        document.processing_progress = 20
        document.save(update_fields=['page_count', 'processing_progress'])
        logger.info(f'Extracted {len(pages)} pages')

        # ─── Step 1.5: Detect language ───
        try:
            from services.ai.groq_client import groq_chat_complete
            # Take first 500 chars from page 1 for language detection
            sample_text = (pages[0] if pages else '')[:500]
            if sample_text.strip():
                detect_messages = [
                    {'role': 'system', 'content': 'You are a language detector. Given a text sample, respond with ONLY the language name in English (e.g. "English", "Spanish", "French", "Hindi", "Chinese"). No explanation.'},
                    {'role': 'user', 'content': f'Detect the language:\n\n{sample_text}'},
                ]
                detected = groq_chat_complete(detect_messages, model='llama-3.1-8b-instant').strip()
                # Clean up the response
                detected = detected.strip('"\'., ')
                if detected and len(detected) < 50:
                    document.language = detected
                    document.save(update_fields=['language'])
                    logger.info(f'Detected document language: {detected}')
        except Exception as lang_exc:
            logger.warning(f'Language detection failed, defaulting to English: {lang_exc}')

        # ─── Step 2: Chunk text (40%) ───
        from services.pdf.chunker import chunk_pages
        chunks = chunk_pages(
            pages,
            chunk_size=settings.DOCUCHAT['CHUNK_SIZE'],
            overlap=settings.DOCUCHAT['CHUNK_OVERLAP'],
        )
        document.processing_progress = 40
        document.save(update_fields=['processing_progress'])
        logger.info(f'Created {len(chunks)} chunks')

        # ─── Step 3: Save chunks to DB (60%) ───
        # Delete old chunks if retrying
        DocumentChunk.objects.filter(document=document).delete()
        chunk_objects = []
        for i, chunk in enumerate(chunks):
            chunk_objects.append(
                DocumentChunk(
                    document=document,
                    chunk_index=i,
                    content=chunk['content'],
                    page_number=chunk['page_number'],
                    token_count=chunk['token_count'],
                )
            )
        DocumentChunk.objects.bulk_create(chunk_objects)
        document.chunk_count = len(chunk_objects)
        document.processing_progress = 60
        document.save(update_fields=['chunk_count', 'processing_progress'])

        # ─── Step 4: Generate embeddings & build FAISS index (90%) ───
        from services.ai.vector_store import build_faiss_index
        index_path = build_faiss_index(
            document_id=str(document.id),
            chunks=[c['content'] for c in chunks],
        )

        # Update chunk faiss_vector_ids
        for i, chunk_obj in enumerate(chunk_objects):
            chunk_obj.faiss_vector_id = i
        DocumentChunk.objects.bulk_update(chunk_objects, ['faiss_vector_id'])

        document.faiss_index_path = index_path
        document.processing_progress = 90
        document.save(update_fields=['faiss_index_path', 'processing_progress'])

        # ─── Step 5: Mark as READY (100%) ───
        document.status = Document.Status.READY
        document.processing_progress = 100
        document.error_message = ''
        document.save(update_fields=['status', 'processing_progress', 'error_message'])
        logger.info(f'Document {document_id} is now READY')

    except Document.DoesNotExist:
        logger.error(f'Document {document_id} not found')

    except Exception as exc:
        # RULE-006: Self-healing — set status to ERROR
        logger.error(f'Document processing failed: {exc}\n{traceback.format_exc()}')
        try:
            document = Document.objects.get(pk=document_id)
            document.status = Document.Status.ERROR
            document.error_message = str(exc)[:2000]
            document.save(update_fields=['status', 'error_message'])
        except Document.DoesNotExist:
            pass
        raise self.retry(exc=exc)
