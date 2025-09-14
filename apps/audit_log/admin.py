from django.contrib import admin

from .models import AuditEntry


@admin.register(AuditEntry)
class AuditEntryAdmin(admin.ModelAdmin):
    list_display = ('id', 'action', 'content_type', 'object_id', 'actor', 'created_at')
    list_filter = ('action', 'content_type', 'created_at')
    search_fields = ('message', 'actor__username')
    date_hierarchy = 'created_at'
