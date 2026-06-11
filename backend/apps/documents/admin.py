from django.contrib import admin
from .models import Document, DocumentChunk


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'status', 'page_count', 'chunk_count', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('title', 'original_filename', 'user__email')
    readonly_fields = ('id', 'file_size_bytes', 'page_count', 'chunk_count', 'faiss_index_path')


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
    list_display = ('document', 'chunk_index', 'page_number', 'token_count')
    list_filter = ('document',)
