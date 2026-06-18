"""
DocuChat AI — Documents App: Models
Implements: DOCUMENT + DOCUMENT_CHUNK schemas from gemini.md
Enforces: RULE-001 (document isolation), RULE-002 (processing gate), RULE-006 (self-healing)
"""
import uuid
from django.conf import settings
from django.db import models


class Document(models.Model):
    """A PDF document uploaded by a user."""

    class Status(models.TextChoices):
        UPLOADED = 'UPLOADED', 'Uploaded'
        PROCESSING = 'PROCESSING', 'Processing'
        READY = 'READY', 'Ready'
        ERROR = 'ERROR', 'Error'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='documents',
    )
    title = models.CharField(max_length=500)
    original_filename = models.CharField(max_length=500)
    file = models.FileField(upload_to='uploads/%Y/%m/%d/')
    file_size_bytes = models.BigIntegerField(default=0)
    page_count = models.IntegerField(default=0)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UPLOADED,
    )
    processing_progress = models.IntegerField(
        default=0,
        help_text='Processing progress 0-100',
    )
    faiss_index_path = models.CharField(max_length=1000, blank=True)
    chunk_count = models.IntegerField(default=0)
    language = models.CharField(max_length=100, default='English', help_text='Detected language of the document')
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'documents'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.status})'

    @property
    def is_ready(self):
        """RULE-002: Only READY documents can be chatted with."""
        return self.status == self.Status.READY


class DocumentChunk(models.Model):
    """A text chunk extracted from a document for RAG."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='chunks',
    )
    chunk_index = models.IntegerField()
    content = models.TextField()
    page_number = models.IntegerField()
    faiss_vector_id = models.IntegerField(null=True, blank=True)
    token_count = models.IntegerField(default=0)

    class Meta:
        db_table = 'document_chunks'
        ordering = ['chunk_index']
        unique_together = ['document', 'chunk_index']

    def __str__(self):
        return f'Chunk {self.chunk_index} of {self.document.title}'
