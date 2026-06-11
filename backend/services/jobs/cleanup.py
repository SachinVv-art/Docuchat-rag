"""
DocuChat AI — Cleanup Service (RULE-007)
Auto-deletes PDF operation output files older than 24 hours.
Registered as Celery Beat periodic task.
"""
import logging
import os

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


@shared_task
def cleanup_expired_outputs():
    """Delete PDF operation output files older than 24 hours.

    RULE-007: All generated PDF operation output files MUST be
    auto-deleted after 24 hours.
    """
    from apps.pdf_tools.models import PDFOperation

    ttl_hours = settings.DOCUCHAT['OUTPUT_FILE_TTL_HOURS']
    cutoff = timezone.now() - timedelta(hours=ttl_hours)

    expired_ops = PDFOperation.objects.filter(
        status='COMPLETED',
        completed_at__lt=cutoff,
        output_file_path__gt='',  # Has an output file
    )

    deleted_count = 0
    for op in expired_ops:
        if op.output_file_path and os.path.exists(op.output_file_path):
            try:
                os.remove(op.output_file_path)
                deleted_count += 1
                logger.info(f'Cleanup: Deleted {op.output_file_path}')
            except OSError as exc:
                logger.error(f'Cleanup: Failed to delete {op.output_file_path}: {exc}')

        # Clear the path regardless
        op.output_file_path = ''
        op.save(update_fields=['output_file_path'])

    return f'Cleanup: deleted {deleted_count} expired output files'
