from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

User = get_user_model()


class Notification(models.Model):
    escalated = models.BooleanField(default=False, help_text="Notification escaladée (rappel envoyé)")
    CHANNEL_CHOICES = [
        ('IN_APP', 'In-App'),
        ('EMAIL', 'Email'),
    ]

    STATUS_CHOICES = [
        ('QUEUED', 'Queued'),
        ('SENT', 'Sent'),
        ('READ', 'Read'),
        ('FAILED', 'Failed'),
    ]

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('NORMAL', 'Normal'),
        ('HIGH', 'High'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    verb = models.CharField(max_length=64)

    # Generic relation to any object (Task, Project, Comment, ...)
    content_type = models.ForeignKey(ContentType, on_delete=models.SET_NULL, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')

    payload = models.JSONField(default=dict, blank=True)
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, default='IN_APP')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='QUEUED')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='NORMAL')

    scheduled_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['channel', 'status']),
            models.Index(fields=['scheduled_at']),
        ]
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.user} - {self.verb} ({self.channel})"


class NotificationPreference(models.Model):
    FREQUENCY_CHOICES = [
        ('INSTANT', 'Instant'),
        ('DAILY', 'Daily Digest'),
        ('WEEKLY', 'Weekly Digest'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notification_preferences')
    event_type = models.CharField(max_length=64)
    channel_in_app_enabled = models.BooleanField(default=True)
    channel_email_enabled = models.BooleanField(default=True)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES, default='INSTANT')

    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)
    do_not_disturb = models.BooleanField(default=False)
    severity_min = models.CharField(max_length=16, default='normal')

    class Meta:
        unique_together = ('user', 'event_type')

    def __str__(self) -> str:
        return f"Pref({self.user}, {self.event_type})"


class DeliveryLog(models.Model):
    notification = models.ForeignKey(Notification, on_delete=models.CASCADE, related_name='deliveries')
    channel = models.CharField(max_length=10, choices=Notification.CHANNEL_CHOICES)
    status = models.CharField(max_length=10, choices=Notification.STATUS_CHOICES)
    attempts = models.PositiveIntegerField(default=0)
    provider_response = models.TextField(blank=True)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"DeliveryLog({self.notification_id}, {self.channel}, {self.status})"
