"""
DocuChat AI — RAG Engine
Core retrieve-and-generate pipeline.
Enforces: RULE-003 (answer grounding), RULE-004 (source citations)
Supports: Multi-document sessions, multi-language queries
"""
import logging

from django.conf import settings

from .vector_store import search_faiss_index
from .groq_client import groq_chat_stream, groq_chat_complete

logger = logging.getLogger(__name__)

# System prompt enforcing RULE-003 (language-aware version)
RAG_SYSTEM_PROMPT = """You are DocuChat AI, an advanced document assistant. You MUST follow these rules strictly:

1. ONLY answer based on the provided document context. Do not make assumptions or extrapolate beyond it.
2. If the context does not contain relevant information to answer the question, respond EXACTLY with: "I couldn't find that information in this document."
3. NEVER use your general knowledge, external information, or assumptions to answer questions.
4. Always cite the source page numbers in your response using the format: (Page X) or (Pages X, Y) when referencing information.
5. Provide detailed, well-reasoned, comprehensive, and highly structured answers.
6. Use rich Markdown formatting: write headings (e.g. ##, ###), bold text, bullet points, and tables where appropriate to make your response extremely clear, professional, and visually engaging.
7. When citing multi-document sources, use the format: [Document Title, Page X]."""

RAG_SYSTEM_PROMPT_MULTILINGUAL = """
8. IMPORTANT: Respond in the SAME LANGUAGE as the user's question. If the user asks in Spanish, reply in Spanish. If they ask in English, reply in English. Always maintain the citation format regardless of language."""

NOT_FOUND_RESPONSE = "I couldn't find that information in this document."


def _detect_page_query(query: str) -> int | None:
    """Detect if the query is asking about a specific page number.

    Returns the page number if detected, else None.
    """
    import re
    # Matches: "page 4", "page 4th", "4th page", "4 page", "page no 4", "page number 4"
    patterns = [
        r'\bpage\s+(?:no\.?\s*|number\s*)?(\d+)\b',
        r'\b(\d+)(?:st|nd|rd|th)?\s+page\b',
        r'\bpage\s+(\d+)(?:st|nd|rd|th)?\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            return int(match.group(1))
    return None


def _is_followup_query(query: str) -> bool:
    """Detect if the query is a conversational follow-up that should inherit context.

    Follow-ups are typically short queries or queries starting with common
    elaboration phrases that don't reference the document directly.
    """
    import re
    query_lower = query.strip().lower()
    words = query_lower.split()
    if not words:
        return False

    # 1. Very short queries (< 4 words) are almost always follow-ups (e.g., "tell me more", "why?", "explain")
    if len(words) < 4:
        return True

    # 2. Check for explicit reference pronouns/words (whole words only)
    ref_words = {
        'it', 'its', 'they', 'them', 'their', 'this', 'these', 'those', 'that',
        'he', 'him', 'his', 'she', 'her', 'here', 'there', 'above', 'below',
        'previous', 'former', 'latter', 'which', 'one', 'ones', 'first',
        'second', 'third', 'last', 'other', 'another'
    }
    for rw in ref_words:
        if re.search(r'\b' + re.escape(rw) + r'\b', query_lower):
            return True

    # 3. Check for typical follow-up starters/phrases
    followup_starters = (
        'explain', 'elaborate', 'expand', 'describe', 'summarize', 'simplify',
        'clarify', 'rephrase', 'rewrite', 'detail', 'translate'
    )
    if words[0] in followup_starters:
        return True

    followup_phrases = (
        'point wise', 'point by point', 'in points', 'as bullet', 'as a list',
        'in detail', 'in simple', 'more detail', 'briefly', 'shorter',
        'tell me more', 'explain more', 'elaborate on', 'give examples',
        'in simpler words', 'easy to understand', 'layman terms'
    )
    return any(phrase in query_lower for phrase in followup_phrases)


def _detect_and_translate_query(query: str) -> tuple[str, str]:
    """Detect query language and translate to English if needed.

    Returns:
        (search_query_in_english, detected_language)
    """
    # Quick heuristic: if it's all ASCII, it's likely English
    try:
        query.encode('ascii')
        is_ascii = True
    except UnicodeEncodeError:
        is_ascii = False

    if is_ascii:
        # Likely English, skip translation
        return query, 'English'

    try:
        messages = [
            {
                'role': 'system',
                'content': (
                    'You are a translation assistant. Given a user query, do two things:\n'
                    '1. Detect the language of the query.\n'
                    '2. Translate the query to English.\n'
                    'Respond in EXACTLY this format (no extra text):\n'
                    'LANGUAGE: <detected language>\n'
                    'ENGLISH: <english translation>'
                )
            },
            {'role': 'user', 'content': query}
        ]
        result = groq_chat_complete(messages, model='llama-3.1-8b-instant').strip()

        detected_lang = 'English'
        english_query = query

        for line in result.split('\n'):
            line = line.strip()
            if line.upper().startswith('LANGUAGE:'):
                detected_lang = line.split(':', 1)[1].strip()
            elif line.upper().startswith('ENGLISH:'):
                english_query = line.split(':', 1)[1].strip()

        logger.info(f'Query language detected: {detected_lang}, translated: "{english_query}"')
        return english_query, detected_lang

    except Exception as exc:
        logger.warning(f'Language detection/translation failed: {exc}')
        return query, 'English'


def _rewrite_query(query: str, session=None) -> str:
    """Rewrite conversational user query into a standalone query utilizing conversation history.

    This ensures that semantic search retrieves the most relevant chunks.
    """
    if not session:
        return query

    # Only rewrite query if it actually represents a conversational follow-up
    # containing context-dependent reference pronouns or indicators.
    if not _is_followup_query(query):
        return query

    from apps.chat.models import Message
    # Get last 4 messages to preserve context
    history = Message.objects.filter(session=session).order_by('-created_at')[:4]
    if not history.exists():
        return query

    history = list(reversed(history))
    conversation = []
    for msg in history:
        role = "User" if msg.role == 'user' else "Assistant"
        conversation.append(f"{role}: {msg.content}")
    conversation_text = "\n".join(conversation)

    messages = [
        {
            'role': 'system',
            'content': (
                "You are a search query optimizer. Given the conversational history and the user's latest query, "
                "determine if the latest query refers to previous messages. If it does, rewrite it to be a single "
                "standalone, descriptive search query that contains all necessary terms to search a document. "
                "If it is already standalone, output the original user message exactly. Do NOT add any preamble or quotes."
            )
        },
        {
            'role': 'user',
            'content': f"Conversation History:\n{conversation_text}\n\nNew User Message: {query}\n\nStandalone Query:"
        }
    ]

    try:
        # Use fast model for query rewriting to keep latency low (RULE-005)
        rewritten = groq_chat_complete(messages, model='llama-3.1-8b-instant').strip()
        if (rewritten.startswith('"') and rewritten.endswith('"')) or (rewritten.startswith("'") and rewritten.endswith("'")):
            rewritten = rewritten[1:-1]
        logger.info(f"Query rewrite: '{query}' -> '{rewritten}'")
        return rewritten
    except Exception as exc:
        logger.warning(f"Query rewriting failed: {exc}")
        return query


def _build_context(document_id: str, query: str, session=None) -> tuple[str, list[int], list[int]]:
    """Retrieve relevant chunks and build context string for a SINGLE document.

    Returns:
        (context_text, chunk_ids, page_numbers)
    """
    from apps.documents.models import DocumentChunk

    chunks = None
    
    # 0) Optimize query for semantic search if it's a follow-up
    search_query = _rewrite_query(query, session)

    # 1) Page-specific retrieval: detect explicit page number in query
    page_num = _detect_page_query(search_query)
    if page_num is not None:
        chunks = DocumentChunk.objects.filter(
            document_id=document_id,
            page_number=page_num,
        ).order_by('chunk_index')
        logger.info(f'Page-aware retrieval: fetching chunks from page {page_num}')

    faiss_ids = []

    # 2) Check for conversational follow-up — use inherited context directly
    if not chunks and session and _is_followup_query(search_query):
        from apps.chat.models import Message
        last_msg = Message.objects.filter(session=session, role='assistant').order_by('-created_at').first()
        if last_msg and last_msg.source_chunk_ids:
            faiss_ids = last_msg.source_chunk_ids
            logger.info('Context inheritance: follow-up query detected, reusing previous context')

    # 3) Semantic search if not a follow-up or no previous context available
    if not chunks and not faiss_ids:
        results = search_faiss_index(document_id, search_query)
        if results:
            # RULE-003: If highest score is less than 0.3, return empty context (fallback)
            max_score = max(r['score'] for r in results)
            if max_score < 0.3:
                logger.info(f"FAISS search highest score {max_score} is below 0.3. Rejecting answer grounding.")
                return '', [], []
            
            faiss_ids = [r['faiss_vector_id'] for r in results]
        elif session:
            # Last resort fallback for any query
            from apps.chat.models import Message
            last_msg = Message.objects.filter(session=session, role='assistant').order_by('-created_at').first()
            if last_msg and last_msg.source_chunk_ids:
                faiss_ids = last_msg.source_chunk_ids
                logger.info('Context inheritance: FAISS empty, reusing previous context')

    if not faiss_ids and not chunks:
        return '', [], []

    if not chunks and faiss_ids:
        chunks = DocumentChunk.objects.filter(
            document_id=document_id,
            faiss_vector_id__in=faiss_ids,
        ).order_by('chunk_index')

    if not chunks:
        return '', [], []

    # Build context with page citations
    context_parts = []
    chunk_ids = []
    page_numbers = []

    for chunk in chunks:
        context_parts.append(f'[Page {chunk.page_number}]\n{chunk.content}')
        chunk_ids.append(chunk.faiss_vector_id)
        page_numbers.append(chunk.page_number)

    context = '\n\n---\n\n'.join(context_parts)
    page_numbers = sorted(set(page_numbers))

    return context, chunk_ids, page_numbers


def _build_multi_doc_context(document_ids: list[str], query: str, session=None) -> tuple[str, list[int], list[int], dict]:
    """Retrieve relevant chunks across MULTIPLE documents.

    Returns:
        (context_text, chunk_ids, page_numbers, doc_title_map)
        doc_title_map: {document_id: document_title} for citation formatting
    """
    from apps.documents.models import Document, DocumentChunk

    # Translate query to English for FAISS search if needed
    search_query = _rewrite_query(query, session)

    all_results = []
    doc_title_map = {}

    # Search each document's FAISS index and aggregate results
    for doc_id in document_ids:
        try:
            doc = Document.objects.get(pk=doc_id)
            doc_title_map[str(doc.id)] = doc.title
        except Document.DoesNotExist:
            continue

        results = search_faiss_index(str(doc_id), search_query)
        for r in results:
            r['document_id'] = str(doc_id)
            all_results.append(r)

    if not all_results:
        return '', [], [], doc_title_map

    # Sort by score descending and take top K
    top_k = settings.DOCUCHAT['FAISS_TOP_K']
    all_results.sort(key=lambda x: x['score'], reverse=True)
    top_results = all_results[:top_k]

    # RULE-003: Check minimum score threshold
    max_score = top_results[0]['score']
    if max_score < 0.3:
        logger.info(f"Multi-doc FAISS search max score {max_score} below 0.3. Rejecting.")
        return '', [], [], doc_title_map

    # Fetch chunks grouped by document
    context_parts = []
    chunk_ids = []
    page_numbers = []

    for result in top_results:
        doc_id = result['document_id']
        faiss_id = result['faiss_vector_id']
        doc_title = doc_title_map.get(doc_id, 'Unknown')

        chunk = DocumentChunk.objects.filter(
            document_id=doc_id,
            faiss_vector_id=faiss_id,
        ).first()

        if chunk:
            context_parts.append(f'[{doc_title}, Page {chunk.page_number}]\n{chunk.content}')
            chunk_ids.append(chunk.faiss_vector_id)
            page_numbers.append(chunk.page_number)

    context = '\n\n---\n\n'.join(context_parts)
    page_numbers = sorted(set(page_numbers))

    return context, chunk_ids, page_numbers, doc_title_map


def _build_messages(query: str, context: str, session=None, user_language: str = 'English') -> list[dict]:
    """Build the message list for the LLM."""
    system_prompt = RAG_SYSTEM_PROMPT
    if user_language and user_language.lower() != 'english':
        system_prompt += RAG_SYSTEM_PROMPT_MULTILINGUAL

    messages = [{'role': 'system', 'content': system_prompt}]

    # Include chat history for context continuity
    if session:
        from apps.chat.models import Message
        history = Message.objects.filter(session=session).order_by('-created_at')[:10]
        history = list(reversed(history))
        for msg in history:
            messages.append({'role': msg.role, 'content': msg.content})

    # Add current query with context
    user_content = f"""Based on the following document context, answer the question.

DOCUMENT CONTEXT:
{context}

QUESTION: {query}"""

    messages.append({'role': 'user', 'content': user_content})
    return messages


def rag_generate_stream(document_id: str, query: str, session=None):
    """RAG pipeline with streaming output (single document).

    Yields events:
        {'type': 'sources', 'chunk_ids': [...], 'pages': [...]}
        {'type': 'token', 'content': '...'}
        {'type': 'error', 'content': '...'}
    """
    # Detect language and translate if needed
    english_query, user_language = _detect_and_translate_query(query)

    # Retrieve context using English query for optimal FAISS search
    context, chunk_ids, page_numbers = _build_context(document_id, english_query, session)

    # RULE-003: No relevant chunks found
    if not context:
        yield {'type': 'sources', 'chunk_ids': [], 'pages': []}
        yield {'type': 'token', 'content': NOT_FOUND_RESPONSE}
        return

    # Emit sources first (RULE-004)
    yield {'type': 'sources', 'chunk_ids': chunk_ids, 'pages': page_numbers}

    # Build messages and stream response (use original query to preserve language)
    messages = _build_messages(query, context, session, user_language)

    try:
        for token in groq_chat_stream(messages):
            yield {'type': 'token', 'content': token}
    except Exception as exc:
        logger.error(f'RAG stream error: {exc}')
        yield {'type': 'error', 'content': str(exc)}


def rag_generate_stream_multi(document_ids: list[str], query: str, session=None):
    """RAG pipeline with streaming output for MULTIPLE documents.

    Yields events:
        {'type': 'sources', 'chunk_ids': [...], 'pages': [...], 'documents': {...}}
        {'type': 'token', 'content': '...'}
        {'type': 'error', 'content': '...'}
    """
    # Detect language and translate if needed
    english_query, user_language = _detect_and_translate_query(query)

    # Retrieve context across all documents
    context, chunk_ids, page_numbers, doc_title_map = _build_multi_doc_context(
        document_ids, english_query, session
    )

    # RULE-003: No relevant chunks found
    if not context:
        yield {'type': 'sources', 'chunk_ids': [], 'pages': [], 'documents': {}}
        yield {'type': 'token', 'content': NOT_FOUND_RESPONSE}
        return

    # Emit sources first (RULE-004)
    yield {'type': 'sources', 'chunk_ids': chunk_ids, 'pages': page_numbers, 'documents': doc_title_map}

    # Build messages and stream response
    messages = _build_messages(query, context, session, user_language)

    try:
        for token in groq_chat_stream(messages):
            yield {'type': 'token', 'content': token}
    except Exception as exc:
        logger.error(f'Multi-doc RAG stream error: {exc}')
        yield {'type': 'error', 'content': str(exc)}


def summarize_document(document_id: str) -> str:
    """Generate a summary of the entire document.

    Uses a batched approach to stay within Groq's free tier TPM limits.
    Processes chunks in small batches, creates partial summaries,
    then combines them into a final summary.
    """
    import time
    from apps.documents.models import DocumentChunk

    chunks = DocumentChunk.objects.filter(
        document_id=document_id,
    ).order_by('chunk_index')

    if not chunks:
        return 'No content available to summarize.'

    # Build chunk texts with page citations
    chunk_texts = []
    for chunk in chunks:
        chunk_texts.append(f'[Page {chunk.page_number}]\n{chunk.content}')

    # Process in batches of ~8 chunks to stay well under 6000 TPM
    BATCH_SIZE = 8
    partial_summaries = []

    for i in range(0, len(chunk_texts), BATCH_SIZE):
        batch = chunk_texts[i:i + BATCH_SIZE]
        context = '\n\n'.join(batch)

        messages = [
            {'role': 'system', 'content': 'You are a document summarizer. Summarize the following section concisely. Include key points and cite page numbers using (Page X) format. Keep it under 200 words.'},
            {'role': 'user', 'content': f'Summarize this section:\n\n{context}'},
        ]

        try:
            partial = groq_chat_complete(messages)
            partial_summaries.append(partial)
        except Exception as exc:
            logger.warning(f'Batch {i // BATCH_SIZE + 1} summarization failed: {exc}')
            partial_summaries.append(f'[Section from chunks {i+1}-{min(i+BATCH_SIZE, len(chunk_texts))} could not be summarized]')

        # Rate limit: wait between batches to respect Groq's TPM limit
        if i + BATCH_SIZE < len(chunk_texts):
            time.sleep(3)

    # If only one batch, return it directly
    if len(partial_summaries) == 1:
        return partial_summaries[0]

    # Combine partial summaries into a final comprehensive summary
    combined = '\n\n---\n\n'.join(partial_summaries)

    # Wait for rate limit before final call
    time.sleep(3)

    messages = [
        {'role': 'system', 'content': 'You are a document summarizer. Combine the following section summaries into one coherent, comprehensive summary. Maintain page citations in (Page X) format. Structure it with clear headings and bullet points.'},
        {'role': 'user', 'content': f'Combine these section summaries into one final document summary:\n\n{combined}'},
    ]

    return groq_chat_complete(messages)
