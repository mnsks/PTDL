from django.contrib import admin

from .models import Notification, NotificationPreference, DeliveryLog


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'verb', 'channel', 'status', 'priority', 'scheduled_at', 'created_at'
    )
    list_filter = ('channel', 'status', 'priority', 'created_at')
    search_fields = ('verb', 'user__username')


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'user', 'event_type', 'channel_in_app_enabled', 'channel_email_enabled', 'frequency'
    )
    list_filter = ('frequency',)
    search_fields = ('user__username', 'event_type')


@admin.register(DeliveryLog)
class DeliveryLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'notification', 'channel', 'status', 'attempts', 'created_at')
    list_filter = ('channel', 'status')
    search_fields = ('notification__verb',)
