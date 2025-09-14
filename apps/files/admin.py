from django.contrib import admin

from .models import Attachment


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'content_type', 'object_id', 'uploaded_by', 'size', 'created_at')
    list_filter = ('content_type', 'created_at')
    search_fields = ('description', 'uploaded_by__username')
