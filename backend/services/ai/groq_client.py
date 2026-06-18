"""
DocuChat AI — Groq LLM Client
Handles Groq API calls with retry logic and rate limiting (RULE-005).
"""
import logging
import time

from django.conf import settings
from groq import Groq

logger = logging.getLogger(__name__)

_client = None


def get_groq_client() -> Groq:
    """Get or initialize the Groq client (singleton)."""
    global _client
    if _client is None:
        api_key = settings.GROQ_API_KEY
        if not api_key:
            raise ValueError('GROQ_API_KEY environment variable not set.')
        _client = Groq(api_key=api_key)
    return _client


def groq_chat_stream(messages: list[dict], max_retries: int = 3):
    """Stream chat completion from Groq with exponential backoff (RULE-005).

    Args:
        messages: List of message dicts with 'role' and 'content'.
        max_retries: Max retry attempts.

    Yields:
        Token strings from the stream.
    """
    client = get_groq_client()
    config = settings.DOCUCHAT

    for attempt in range(max_retries):
        try:
            stream = client.chat.completions.create(
                model=config['GROQ_MODEL'],
                messages=messages,
                max_tokens=config['GROQ_MAX_TOKENS'],
                temperature=config['GROQ_TEMPERATURE'],
                stream=True,
            )

            for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content

            return  # Success — exit retry loop

        except Exception as exc:
            wait_time = (2 ** attempt) * 1  # Exponential backoff: 1s, 2s, 4s
            logger.warning(f'Groq API error (attempt {attempt + 1}/{max_retries}): {exc}. Retrying in {wait_time}s')
            if attempt < max_retries - 1:
                time.sleep(wait_time)
            else:
                logger.error(f'Groq API failed after {max_retries} attempts: {exc}')
                raise


def groq_chat_complete(messages: list[dict], model: str = None) -> str:
    """Non-streaming chat completion from Groq with optional model override.

    Args:
        messages: List of message dicts.
        model: Optional model name to override settings.DOCUCHAT['GROQ_MODEL'].

    Returns:
        Complete response text.
    """
    client = get_groq_client()
    config = settings.DOCUCHAT

    use_model = model or config['GROQ_MODEL']
    max_tokens = 256 if model else config['GROQ_MAX_TOKENS']

    response = client.chat.completions.create(
        model=use_model,
        messages=messages,
        max_tokens=max_tokens,
        temperature=config['GROQ_TEMPERATURE'],
        stream=False,
    )

    return response.choices[0].message.content
