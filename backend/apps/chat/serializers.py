"""
DocuChat AI — Chat App: Serializers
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
        chunks = DocumentChunk.objects.filter(
            document=obj.session.document,
            faiss_vector_id__in=obj.source_chunk_ids,
        )
        pages = sorted(set(c.page_number for c in chunks))
        return pages


class ChatSessionSerializer(serializers.ModelSerializer):
    message_count = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = ChatSession
        fields = ('id', 'document', 'title', 'message_count', 'last_message',
                  'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

    def get_message_count(self, obj):
        return obj.messages.count()

    def get_last_message(self, obj):
        last = obj.messages.last()
        if last:
            return {'role': last.role, 'content': last.content[:100], 'created_at': last.created_at}
        return None


class ChatSessionDetailSerializer(ChatSessionSerializer):
    messages = MessageSerializer(many=True, read_only=True)

    class Meta(ChatSessionSerializer.Meta):
        fields = ChatSessionSerializer.Meta.fields + ('messages',)


class ChatMessageInputSerializer(serializers.Serializer):
    """Input for sending a message."""
    message = serializers.CharField(max_length=5000)
    session_id = serializers.UUIDField(required=False)
