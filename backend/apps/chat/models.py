"""
DocuChat AI — Chat App: Models
Implements: CHAT_SESSION + MESSAGE schemas from gemini.md
Enforces: RULE-001 (isolation), RULE-008 (streaming integrity — is_complete field)
"""
import uuid
from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models


class ChatSession(models.Model):
    """A conversation session tied to a specific document."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    document = models.ForeignKey(
        'documents.Document',
        on_delete=models.CASCADE,
        related_name='chat_sessions',
        null=True,
        blank=True,
    )
    documents = models.ManyToManyField(
        'documents.Document',
        related_name='chat_sessions_multi',
        blank=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='chat_sessions',
    )
    title = models.CharField(max_length=500, default='New Chat')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'chat_sessions'
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.title} — {self.document.title}'


class Message(models.Model):
    """A single message in a chat session."""

    class Role(models.TextChoices):
        USER = 'user', 'User'
        ASSISTANT = 'assistant', 'Assistant'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    role = models.CharField(max_length=10, choices=Role.choices)
    content = models.TextField()
    source_chunk_ids = ArrayField(
        models.IntegerField(),
        default=list,
        blank=True,
        help_text='FAISS vector IDs of source chunks (RULE-004)',
    )
    tokens_used = models.IntegerField(default=0)
    is_complete = models.BooleanField(
        default=True,
        help_text='RULE-008: False if stream broke mid-response',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.role}: {self.content[:50]}...'
