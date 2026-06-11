import sys
import threading
from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.documents'
    verbose_name = 'Documents'

    def ready(self):
        # Prevent loading during database migrations or administrative commands
        ignored_cmds = {'makemigrations', 'migrate', 'collectstatic', 'showmigrations', 'test', 'check'}
        if any(arg in ignored_cmds for arg in sys.argv):
            return

        # Warm up the model in a background thread so it doesn't block server start
        def warm_up():
            try:
                from services.ai.embeddings import get_embedding_model
                import logging
                logging.getLogger(__name__).info("Background warm-up: Pre-loading embedding model...")
                get_embedding_model()
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Failed to pre-load embedding model: {e}")

        # Start the background warming thread
        threading.Thread(target=warm_up, daemon=True).start()
