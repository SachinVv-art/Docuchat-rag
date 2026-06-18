"""
DocuChat AI — Embedding Service (Singleton)
Uses sentence-transformers for document chunk embeddings.
"""
import logging
import numpy as np

logger = logging.getLogger(__name__)

import threading

# Singleton instance
_model = None
_model_lock = threading.Lock()


def get_embedding_model():
    """Get or initialize the sentence-transformers model (singleton)."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer
                from django.conf import settings
                model_name = settings.DOCUCHAT['EMBEDDING_MODEL']
                logger.info(f'Loading embedding model: {model_name}')
                _model = SentenceTransformer(model_name)
                logger.info('Embedding model loaded successfully')
    return _model


def generate_embeddings(texts: list[str]) -> np.ndarray:
    """Generate embeddings for a list of texts.

    Args:
        texts: List of text strings to embed.

    Returns:
        numpy array of shape (len(texts), embedding_dim).
    """
    model = get_embedding_model()
    embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)
    return np.array(embeddings, dtype=np.float32)


def generate_single_embedding(text: str) -> np.ndarray:
    """Generate embedding for a single text query."""
    return generate_embeddings([text])[0]
