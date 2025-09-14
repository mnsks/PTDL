from typing import Dict

from django.contrib.auth.models import AnonymousUser

from apps.notifications.models import Notification


def notifications_unread_count(request) -> Dict[str, int]:
    user = getattr(request, 'user', None)
    if not user or isinstance(user, AnonymousUser) or not user.is_authenticated:
        return {"notifications_unread_count": 0}
    count = Notification.objects.filter(user=user, status__in=['QUEUED', 'SENT']).count()
    return {"notifications_unread_count": count}

def notifications_context(request):
    notifications_unread_count = 0
    if request.user.is_authenticated:
        notifications_unread_count = Notification.objects.filter(user=request.user, status__in=["QUEUED", "SENT"]).count()
    return {'notifications_unread_count': notifications_unread_count}
