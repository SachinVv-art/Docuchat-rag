"""
DocuChat AI — Chat App: Views
Implements: TOOL-005 (RAG chat endpoint with SSE streaming)
Supports: Multi-document sessions, multi-language queries
Enforces: RULE-001, RULE-002, RULE-003, RULE-004, RULE-005, RULE-008
"""
import json
import logging

from django.db import models
from django.http import StreamingHttpResponse
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.documents.models import Document
from .models import ChatSession, Message
from .serializers import (
    ChatSessionSerializer,
    ChatSessionDetailSerializer,
    ChatMessageInputSerializer,
    MessageSerializer,
)

logger = logging.getLogger(__name__)


class ChatSessionListView(generics.ListCreateAPIView):
    """GET/POST /api/chat/sessions/ — List or create chat sessions.

    Supports creating multi-document sessions by passing 'document_ids' (list).
    Falls back to single 'document' field for backward compatibility.
    """
    serializer_class = ChatSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Filter by user_id
        queryset = ChatSession.objects.filter(user=self.request.user)
        document_id = self.request.query_params.get('document_id')
        if document_id:
            queryset = queryset.filter(
                models.Q(document_id=document_id) | models.Q(documents__id=document_id)
            ).distinct()
        return queryset

    def create(self, request, *args, **kwargs):
        document_ids = request.data.get('document_ids', [])
        single_doc_id = request.data.get('document')

        if document_ids:
            # Multi-document session
            docs = Document.objects.filter(pk__in=document_ids, user=request.user)
            if docs.count() != len(document_ids):
                return Response(
                    {'error': 'One or more documents not found or access denied.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            # Create session with first doc as primary (backward compat)
            session = ChatSession.objects.create(
                user=request.user,
                document=docs.first(),
                title=request.data.get('title', f'Chat with {docs.count()} documents'),
            )
            session.documents.set(docs)
            serializer = self.get_serializer(session)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        elif single_doc_id:
            # Single document session (backward compatible)
            try:
                document = Document.objects.get(pk=single_doc_id, user=request.user)
            except Document.DoesNotExist:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Document not found or access denied.')
            session = ChatSession.objects.create(
                user=request.user,
                document=document,
                title=request.data.get('title', 'New Chat'),
            )
            session.documents.add(document)
            serializer = self.get_serializer(session)
            return Response(serializer.data, status=status.HTTP_201_CREATED)

        return Response(
            {'error': 'Provide "document" or "document_ids".'},
            status=status.HTTP_400_BAD_REQUEST,
        )


class ChatSessionDetailView(generics.RetrieveDestroyAPIView):
    """GET/DELETE /api/chat/sessions/<id>/ — Get session with messages."""
    serializer_class = ChatSessionDetailSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Filter by user_id
        return ChatSession.objects.filter(user=self.request.user)


class ChatStreamView(APIView):
    """POST /api/chat/<document_id>/stream/ — Stream AI response via SSE.

    Supports both single-document and multi-document sessions.
    """
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, document_id):
        # ─── Validate input ───
        serializer = ChatMessageInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_message = serializer.validated_data['message']
        session_id = serializer.validated_data.get('session_id')

        # ─── RULE-001: Document isolation ───
        try:
            document = Document.objects.get(pk=document_id, user=request.user)
        except Document.DoesNotExist:
            return Response({'error': 'Document not found.'}, status=status.HTTP_404_NOT_FOUND)

        # ─── RULE-002: Processing gate ───
        if not document.is_ready:
            return Response(
                {'error': f'Document is not ready (status: {document.status}). Please wait for processing to complete.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ─── RULE-005: Rate limiting ───
        if not request.user.can_send_message():
            return Response(
                {'error': 'Monthly message limit reached. Upgrade to Pro for unlimited messages.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        # ─── Get or create session ───
        session = None
        is_multi_doc = False
        doc_ids = []

        if session_id:
            try:
                session = ChatSession.objects.get(pk=session_id, user=request.user)
                # Check if this is a multi-document session
                doc_ids = list(session.documents.values_list('id', flat=True))
                is_multi_doc = len(doc_ids) > 1
            except ChatSession.DoesNotExist:
                return Response({'error': 'Chat session not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ChatSession.objects.create(
                user=request.user,
                document=document,
                title=user_message[:100],
            )
            session.documents.add(document)

        # ─── Verify all docs in session are READY ───
        if is_multi_doc:
            not_ready = Document.objects.filter(
                pk__in=doc_ids, user=request.user
            ).exclude(status=Document.Status.READY)
            if not_ready.exists():
                return Response(
                    {'error': 'One or more documents in this session are not ready.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        # ─── Save user message ───
        user_msg = Message.objects.create(
            session=session,
            role=Message.Role.USER,
            content=user_message,
        )

        # ─── Increment message count ───
        request.user.monthly_messages += 1
        request.user.save(update_fields=['monthly_messages'])

        # ─── Stream AI response ───
        def event_stream():
            assistant_msg = None
            full_response = ''
            source_chunk_ids = []
            tokens_used = 0
            has_error = False
            try:
                if is_multi_doc:
                    from services.ai.rag_engine import rag_generate_stream_multi
                    generator = rag_generate_stream_multi(
                        document_ids=[str(d) for d in doc_ids],
                        query=user_message,
                        session=session,
                    )
                else:
                    from services.ai.rag_engine import rag_generate_stream
                    generator = rag_generate_stream(
                        document_id=str(document.id),
                        query=user_message,
                        session=session,
                    )

                for event in generator:
                    if event['type'] == 'sources':
                        source_chunk_ids = event['chunk_ids']
                        source_pages = event['pages']
                        yield f"data: {json.dumps({'type': 'sources', 'pages': source_pages})}\n\n"

                    elif event['type'] == 'token':
                        full_response += event['content']
                        tokens_used += 1
                        yield f"data: {json.dumps({'type': 'token', 'content': event['content']})}\n\n"

                    elif event['type'] == 'error':
                        has_error = True
                        yield f"data: {json.dumps({'type': 'error', 'content': event['content']})}\n\n"

                if has_error:
                    # RULE-008: Save partial response
                    assistant_msg = Message.objects.create(
                        session=session,
                        role=Message.Role.ASSISTANT,
                        content=full_response,
                        source_chunk_ids=source_chunk_ids,
                        tokens_used=tokens_used,
                        is_complete=False,  # Mark as incomplete
                    )
                else:
                    # Save complete assistant message
                    assistant_msg = Message.objects.create(
                        session=session,
                        role=Message.Role.ASSISTANT,
                        content=full_response,
                        source_chunk_ids=source_chunk_ids,
                        tokens_used=tokens_used,
                        is_complete=True,
                    )
                    yield f"data: {json.dumps({'type': 'done', 'message_id': str(assistant_msg.id), 'session_id': str(session.id)})}\n\n"

            except Exception as exc:
                logger.error(f'Stream error: {exc}')
                # RULE-008: Save partial response
                if not assistant_msg:
                    assistant_msg = Message.objects.create(
                        session=session,
                        role=Message.Role.ASSISTANT,
                        content=full_response,
                        source_chunk_ids=source_chunk_ids,
                        tokens_used=tokens_used,
                        is_complete=False,  # Mark as incomplete
                    )
                yield f"data: {json.dumps({'type': 'error', 'content': 'Stream interrupted. Partial response saved.', 'is_complete': False})}\n\n"

        response = StreamingHttpResponse(
            event_stream(),
            content_type='text/event-stream',
        )
        response['Cache-Control'] = 'no-cache'
        response['X-Accel-Buffering'] = 'no'
        return response
