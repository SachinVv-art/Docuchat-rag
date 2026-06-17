"""
DocuChat AI — Chat App: Serializers
Supports: Multi-document sessions
"""
from rest_framework import serializers
from .models import ChatSession, Message


class MessageSerializer(serializers.ModelSerializer):
    source_pages = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = ('id', 'role', 'content', 'source_chunk_ids', 'source_pages',
                  'tokens_used', 'is_complete', 'created_at')

    def get_source_pages(self, obj):
        """Resolve chunk IDs to page numbers for RULE-004 citations."""
        if not obj.source_chunk_ids:
            return []
        from apps.documents.models import DocumentChunk
        # For multi-document sessions, search across all session documents
        session = obj.session
        doc_ids = list(session.documents.values_list('id', flat=True))
        if session.document_id and session.document_id not in doc_ids:
            doc_ids.append(session.document_id)

        if doc_ids:
            chunks = DocumentChunk.objects.filter(
                document_id__in=doc_ids,
                faiss_vector_id__in=obj.source_chunk_ids,
            )
        else:
            chunks = DocumentChunk.objects.filter(
                document=session.document,
                faiss_vector_id__in=obj.source_chunk_ids,
            )
        pages = sorted(set(c.page_number for c in chunks))
        return pages


class ChatSessionSerializer(serializers.ModelSerializer):
    message_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    document_ids = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = ('id', 'document', 'title', 'message_count', 'last_message',
                  'document_ids', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_last_message(self, obj):
        last = obj.messages.last()
        if last:
            return {'role': last.role, 'content': last.content[:100], 'created_at': last.created_at}
        return None

    def get_document_ids(self, obj):
        """Return all document IDs associated with this session."""
        ids = list(obj.documents.values_list('id', flat=True))
        if obj.document_id and obj.document_id not in ids:
            ids.append(obj.document_id)
        return [str(i) for i in ids]


class ChatSessionDetailSerializer(ChatSessionSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta(ChatSessionSerializer.Meta):
        fields = ChatSessionSerializer.Meta.fields + ('messages',)


class ChatMessageInputSerializer(serializers.Serializer):
    """Input for sending a message."""
    message = serializers.CharField(max_length=5000)
    session_id = serializers.UUIDField(required=False)
