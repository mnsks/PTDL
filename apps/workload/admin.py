from django.contrib import admin

from .models import Worklog


@admin.register(Worklog)
class WorklogAdmin(admin.ModelAdmin):
    list_display = ("id", "task", "user", "date", "hours", "created_at")
    list_filter = ("date",)
    search_fields = ("task__title", "user__username", "note")
