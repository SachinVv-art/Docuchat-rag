"""
DocuChat AI — Watchdog Service (RULE-006)
Auto-heals documents stuck in PROCESSING for >10 minutes.
Registered as Celery Beat periodic task.
"""
import logging

from celery import shared_task
from django.conf import settings
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


@shared_task
def watchdog_heal_stuck_documents():
    """Find and heal documents stuck in PROCESSING state.

    RULE-006: Any document stuck in PROCESSING for >10 minutes
    is automatically set to ERROR status.
    """
    from apps.documents.models import Document

    timeout_minutes = settings.DOCUCHAT['WATCHDOG_TIMEOUT_MINUTES']
    cutoff = timezone.now() - timedelta(minutes=timeout_minutes)

    stuck_docs = Document.objects.filter(
        status=Document.Status.PROCESSING,
        updated_at__lt=cutoff,
    )

    count = stuck_docs.count()
    if count > 0:
        logger.warning(f'Watchdog: Found {count} stuck documents, setting to ERROR')

        for doc in stuck_docs:
            doc.status = Document.Status.ERROR
            doc.error_message = f'Processing timed out after {timeout_minutes} minutes. Please retry.'
            doc.save(update_fields=['status', 'error_message'])
            logger.info(f'Watchdog healed: {doc.id} ({doc.title})')

    return f'Watchdog: healed {count} stuck documents'
