"""
DocuChat AI — PDF Tools App: Models
Implements: PDF_OPERATION schema from gemini.md
"""
import uuid
from django.conf import settings
from django.db import models


class PDFOperation(models.Model):
    """Tracks a PDF operation (merge, split, compress, OCR, summarize)."""

    class OperationType(models.TextChoices):
        MERGE = 'merge', 'Merge'
        SPLIT = 'split', 'Split'
        COMPRESS = 'compress', 'Compress'
        OCR = 'ocr', 'OCR'
        SUMMARIZE = 'summarize', 'Summarize'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='pdf_operations',
    )
    document = models.ForeignKey(
        'documents.Document',
        on_delete=models.CASCADE,
        related_name='operations',
        null=True, blank=True,  # Merge may use multiple docs
    )
    operation_type = models.CharField(max_length=20, choices=OperationType.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    parameters = models.JSONField(default=dict, blank=True)
    output_file_path = models.CharField(max_length=1000, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'pdf_operations'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.operation_type} — {self.status}'
