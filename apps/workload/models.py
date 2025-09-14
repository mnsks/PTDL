from django.db import models
from django.contrib.auth import get_user_model

from apps.tasks.models import Task

User = get_user_model()


class Worklog(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='worklogs')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='worklogs')
    date = models.DateField()
    hours = models.DecimalField(max_digits=5, decimal_places=2)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['task']),
            models.Index(fields=['user', 'date']),
            models.Index(fields=['date']),
        ]
        ordering = ['-date', '-created_at']
        # Enforce at most one worklog per (task, user, date)
        unique_together = (
            ('task', 'user', 'date'),
        )

    def __str__(self) -> str:
        return f"Worklog {self.user_id} {self.task_id} {self.date} {self.hours}h"
