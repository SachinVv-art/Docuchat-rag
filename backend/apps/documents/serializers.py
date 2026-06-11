"""
DocuChat AI — Documents App: Serializers
"""
from rest_framework import serializers
from .models import Document, DocumentChunk


class DocumentChunkSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentChunk
        fields = ('id', 'chunk_index', 'content', 'page_number', 'token_count')


class DocumentSerializer(serializers.ModelSerializer):
    """Full document serializer for list/detail views."""
    is_ready = serializers.ReadOnlyField()

    class Meta:
        model = Document
        fields = (
            'id', 'title', 'original_filename', 'file', 'file_size_bytes',
            'page_count', 'status', 'processing_progress', 'chunk_count',
            'error_message', 'is_ready', 'created_at', 'updated_at',
        )
        read_only_fields = (
            'id', 'file_size_bytes', 'page_count', 'status',
            'processing_progress', 'chunk_count', 'error_message',
            'created_at', 'updated_at',
        )


class DocumentUploadSerializer(serializers.Serializer):
    """Serializer for file upload validation."""
    file = serializers.FileField()
    title = serializers.CharField(max_length=500, required=False)

    def validate_file(self, value):
        from django.conf import settings
        max_size = settings.DOCUCHAT['MAX_FILE_SIZE_BYTES']

        # Validate file size (RULE-005)
        if value.size > max_size:
            max_mb = settings.DOCUCHAT['MAX_FILE_SIZE_MB']
            raise serializers.ValidationError(
                f'File size exceeds the maximum limit of {max_mb}MB.'
            )

        # Validate file type
        if not value.name.lower().endswith('.pdf'):
            raise serializers.ValidationError('Only PDF files are supported.')

        return value
