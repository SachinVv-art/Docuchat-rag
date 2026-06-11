"""
DocuChat AI — Documents App: Views
Enforces: RULE-001 (document isolation — all queries filter by user)
"""
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser

from .models import Document
from .serializers import DocumentSerializer, DocumentUploadSerializer


class DocumentListView(generics.ListAPIView):
    """GET /api/documents/ — List current user's documents (RULE-001)."""
    serializer_class = DocumentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Always filter by user_id
        return Document.objects.filter(user=self.request.user)


class DocumentDetailView(generics.RetrieveDestroyAPIView):
    """GET/DELETE /api/documents/<id>/ — Get or delete a document (RULE-001)."""
    serializer_class = DocumentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # RULE-001: Always filter by user_id
        return Document.objects.filter(user=self.request.user)


class DocumentUploadView(APIView):
    """POST /api/documents/upload/ — Upload a PDF document."""
    permission_classes = (permissions.IsAuthenticated,)
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data['file']
        title = serializer.validated_data.get('title', uploaded_file.name.rsplit('.', 1)[0])

        # Check user storage quota (RULE-005)
        if not request.user.can_upload(uploaded_file.size):
            return Response(
                {'error': 'Storage quota exceeded. Upgrade to Pro for unlimited storage.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Check free tier PDF count
        from django.conf import settings as django_settings
        if request.user.plan == 'free':
            doc_count = Document.objects.filter(user=request.user).count()
            if doc_count >= django_settings.DOCUCHAT['FREE_TIER_MAX_PDFS']:
                return Response(
                    {'error': f'Free tier limited to {django_settings.DOCUCHAT["FREE_TIER_MAX_PDFS"]} PDFs. Upgrade to Pro.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # Create document record
        document = Document.objects.create(
            user=request.user,
            title=title,
            original_filename=uploaded_file.name,
            file=uploaded_file,
            file_size_bytes=uploaded_file.size,
            status=Document.Status.UPLOADED,
        )

        # Update user storage
        request.user.storage_used_bytes += uploaded_file.size
        request.user.save(update_fields=['storage_used_bytes'])

        # Trigger async processing
        from apps.documents.tasks import process_document
        process_document.delay(str(document.id))

        return Response(
            DocumentSerializer(document).data,
            status=status.HTTP_201_CREATED,
        )


class DocumentRetryView(APIView):
    """POST /api/documents/<id>/retry/ — Retry failed processing (RULE-006)."""
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            # RULE-001: Filter by user_id
            document = Document.objects.get(pk=pk, user=request.user)
        except Document.DoesNotExist:
            return Response({'error': 'Document not found.'}, status=status.HTTP_404_NOT_FOUND)

        if document.status != Document.Status.ERROR:
            return Response(
                {'error': 'Only documents with ERROR status can be retried.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Reset and reprocess
        document.status = Document.Status.UPLOADED
        document.error_message = ''
        document.processing_progress = 0
        document.save()

        from apps.documents.tasks import process_document
        process_document.delay(str(document.id))

        return Response(DocumentSerializer(document).data)
