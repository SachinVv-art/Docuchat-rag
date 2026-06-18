"""
DocuChat AI — Text Chunker
Sliding window chunker for document text.
"""
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def _estimate_tokens(text: str) -> int:
    """Rough token count estimation (1 token ≈ 4 chars for English)."""
    return max(1, len(text) // 4)


def chunk_pages(
    pages: List[Dict],
    chunk_size: int = 500,
    overlap: int = 50,
) -> List[Dict]:
    """Chunk extracted pages into overlapping segments.

    Args:
        pages: List of {'page_number': int, 'text': str}.
        chunk_size: Target tokens per chunk.
        overlap: Token overlap between chunks.

    Returns:
        List of {'content': str, 'page_number': int, 'token_count': int}.
    """
    chunks = []
    char_chunk_size = chunk_size * 4  # Convert tokens to approx chars
    char_overlap = overlap * 4

    for page in pages:
        text = page['text']
        page_num = page['page_number']

        if not text.strip():
            continue

        # Split into sentences for better chunk boundaries
        sentences = _split_into_sentences(text)

        current_chunk = ''
        for sentence in sentences:
            if len(current_chunk) + len(sentence) > char_chunk_size and current_chunk:
                # Save current chunk
                chunks.append({
                    'content': current_chunk.strip(),
                    'page_number': page_num,
                    'token_count': _estimate_tokens(current_chunk),
                })

                # Start new chunk with overlap
                overlap_text = current_chunk[-char_overlap:] if len(current_chunk) > char_overlap else current_chunk
                current_chunk = overlap_text + ' ' + sentence
            else:
                current_chunk += ' ' + sentence if current_chunk else sentence

        # Don't forget the last chunk
        if current_chunk.strip():
            chunks.append({
                'content': current_chunk.strip(),
                'page_number': page_num,
                'token_count': _estimate_tokens(current_chunk),
            })

    logger.info(f'Created {len(chunks)} chunks from {len(pages)} pages')
    return chunks


def _split_into_sentences(text: str) -> List[str]:
    """Split text into sentences using simple heuristics."""
    import re
    # Split on sentence-ending punctuation followed by whitespace
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]
