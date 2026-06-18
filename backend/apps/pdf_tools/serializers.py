"""
DocuChat AI — PDF Tools App: Serializers
"""
from rest_framework import serializers
from .models import PDFOperation


class PDFOperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = PDFOperation
        fields = ('id', 'document', 'operation_type', 'status', 'parameters',
                  'output_file_path', 'error_message', 'created_at', 'completed_at')
        read_only_fields = ('id', 'status', 'output_file_path', 'error_message',
                           'created_at', 'completed_at')


class MergeRequestSerializer(serializers.Serializer):
    document_ids = serializers.ListField(
        child=serializers.UUIDField(),
        min_length=2,
        max_length=20,
        help_text='List of document IDs to merge (min 2)',
    )


class SplitRequestSerializer(serializers.Serializer):
    page_ranges = serializers.CharField(
        help_text='Page ranges to split, e.g., "1-3,5,7-10"',
    )


class CompressRequestSerializer(serializers.Serializer):
    quality = serializers.ChoiceField(
        choices=['low', 'medium', 'high'],
        default='medium',
        help_text='Compression quality level',
    )
