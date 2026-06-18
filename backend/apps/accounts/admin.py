from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'full_name', 'plan', 'monthly_messages', 'storage_used_mb', 'date_joined')
    list_filter = ('plan', 'is_active', 'is_staff')
    search_fields = ('email', 'full_name')
    ordering = ('-date_joined',)

    fieldsets = BaseUserAdmin.fieldsets + (
        ('DocuChat', {'fields': ('full_name', 'plan', 'monthly_messages', 'storage_used_bytes')}),
    )
