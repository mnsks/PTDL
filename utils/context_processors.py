from apps.notifications.models import Notification
from .permissions import is_admin_or_manager, has_role


def notifications_context(request):
    """Ajoute le nombre de notifications non lues au contexte"""
    if request.user.is_authenticated:
        unread_count = Notification.objects.filter(
            user=request.user, 
            read_at__isnull=True
        ).count()
        return {'notifications_unread_count': unread_count}
    return {'notifications_unread_count': 0}


def permissions_context(request):
    """Ajoute les permissions de l'utilisateur au contexte global"""
    if request.user.is_authenticated:
        return {
            'is_admin_or_manager': is_admin_or_manager(request.user),
            'user_role': getattr(request.user.profile, 'role', 'MEMBER') if hasattr(request.user, 'profile') else 'MEMBER',
            'is_team_lead': request.user.led_teams.exists() if hasattr(request.user, 'led_teams') else False,
        }
    return {
        'is_admin_or_manager': False,
        'user_role': None,
        'is_team_lead': False,
    }