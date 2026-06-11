from django.contrib import admin
from .models import PDFOperation


@admin.register(PDFOperation)
class PDFOperationAdmin(admin.ModelAdmin):
    list_display = ('operation_type', 'user', 'status', 'created_at', 'completed_at')
    list_filter = ('operation_type', 'status')
    search_fields = ('user__email',)
