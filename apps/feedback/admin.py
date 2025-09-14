from django.contrib import admin

from .models import TaskFeedback


@admin.register(TaskFeedback)
class TaskFeedbackAdmin(admin.ModelAdmin):
    list_display = ("id", "task", "target_user", "rating", "author", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("task__title", "author__username", "target_user__username", "comment")
