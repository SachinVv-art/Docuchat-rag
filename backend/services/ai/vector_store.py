"""
DocuChat AI — FAISS Vector Store
Build and search FAISS indexes for document chunks.
"""
import logging
import os

import faiss
import numpy as np
from django.conf import settings

from .embeddings import generate_embeddings, generate_single_embedding

logger = logging.getLogger(__name__)

FAISS_DIR = os.path.join(settings.MEDIA_ROOT, 'faiss_indexes')
os.makedirs(FAISS_DIR, exist_ok=True)


def build_faiss_index(document_id: str, chunks: list[str]) -> str:
    """Build a FAISS index from document chunks.

    Args:
        document_id: UUID of the document.
        chunks: List of text chunks.

    Returns:
        Path to the saved FAISS index file.
    """
    logger.info(f'Building FAISS index for document {document_id} ({len(chunks)} chunks)')

    # Generate embeddings
    embeddings = generate_embeddings(chunks)
    dimension = embeddings.shape[1]

    # Create FAISS index (Inner Product for normalized vectors = cosine similarity)
    index = faiss.IndexFlatIP(dimension)
    index.add(embeddings)

    # Save index to disk
    index_path = os.path.join(FAISS_DIR, f'{document_id}.index')
    faiss.write_index(index, index_path)

    logger.info(f'FAISS index saved: {index_path} ({index.ntotal} vectors, dim={dimension})')
    return index_path


def search_faiss_index(document_id: str, query: str, top_k: int = None) -> list[dict]:
    """Search the FAISS index for a document.

    Args:
        document_id: UUID of the document.
        query: Search query text.
        top_k: Number of results to return.

    Returns:
        List of dicts with 'faiss_vector_id' and 'score'.
    """
    if top_k is None:
        top_k = settings.DOCUCHAT['FAISS_TOP_K']

    index_path = os.path.join(FAISS_DIR, f'{document_id}.index')
    if not os.path.exists(index_path):
        logger.error(f'FAISS index not found: {index_path}')
        return []

    # Load index
    index = faiss.read_index(index_path)

    # Generate query embedding
    query_embedding = generate_single_embedding(query)
    query_embedding = query_embedding.reshape(1, -1)

    # Search
    scores, indices = index.search(query_embedding, min(top_k, index.ntotal))

    results = []
    threshold = settings.DOCUCHAT['RELEVANCE_THRESHOLD']
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        if score >= threshold:  # RULE-003: Only include relevant chunks
            results.append({
                'faiss_vector_id': int(idx),
                'score': float(score),
            })

    logger.info(f'FAISS search: {len(results)} results above threshold {threshold}')
    return results
