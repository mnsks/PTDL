from celery import shared_task
from django.utils import timezone
from django.contrib.auth import get_user_model
from apps.notifications.models import Notification

@shared_task
def notify_hr_report_generated(annee, mois):
    """
    Crée une notification in-app pour chaque RH/Manager lors de la génération du rapport RH.
    """
    User = get_user_model()
    rh_users = User.objects.filter(is_active=True, is_staff=True)
    for user in rh_users:
        Notification.objects.create(
            user=user,
            verb=f"Nouveau rapport RH disponible ({mois:02d}/{annee})",
            payload={
                'mois': mois,
                'annee': annee,
                'url': f"/hr_analytics/rapport/?mois={mois}&annee={annee}"
            },
            channel='IN_APP',
            status='QUEUED',
            priority='HIGH',
        )
    return f"Notifications créées pour {rh_users.count()} RH/Managers."
