"""
DocuChat AI — Chat App: Views
Implements: TOOL-005 (RAG chat endpoint with SSE streaming)
Enforces: RULE-001, RULE-002, RULE-003, RULE-004, RULE-005, RULE-008
"""
import json
import logging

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
    """GET/POST /api/chat/sessions/ — List or create chat sessions."""
    serializer_class = ChatSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Filter by user_id
        queryset = ChatSession.objects.filter(user=self.request.user)
        document_id = self.request.query_params.get('document_id')
        if document_id:
            queryset = queryset.filter(document_id=document_id)
        return queryset

    def perform_create(self, serializer):
        # Verify document belongs to user (RULE-001)
        document_id = self.request.data.get('document')
        try:
            document = Document.objects.get(pk=document_id, user=self.request.user)
        except Document.DoesNotExist:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('Document not found or access denied.')
        serializer.save(user=self.request.user, document=document)


class ChatSessionDetailView(generics.RetrieveDestroyAPIView):
    """GET/DELETE /api/chat/sessions/<id>/ — Get session with messages."""
    serializer_class = ChatSessionDetailSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Filter by user_id
        return ChatSession.objects.filter(user=self.request.user)


class ChatStreamView(APIView):
    """POST /api/chat/<document_id>/stream/ — Stream AI response via SSE."""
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
        if session_id:
            try:
                session = ChatSession.objects.get(pk=session_id, user=request.user, document=document)
            except ChatSession.DoesNotExist:
                return Response({'error': 'Chat session not found.'}, status=status.HTTP_404_NOT_FOUND)
        else:
            session = ChatSession.objects.create(
                user=request.user,
                document=document,
                title=user_message[:100],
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
                from services.ai.rag_engine import rag_generate_stream

                for event in rag_generate_stream(
                    document_id=str(document.id),
                    query=user_message,
                    session=session,
                ):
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
