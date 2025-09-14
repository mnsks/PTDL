from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from apps.notifications.models import Notification
from apps.notifications.models import DeliveryLog

class Command(BaseCommand):
    help = "Escalade automatique des notifications critiques non lues. Envoie un rappel par email après 24h."

    def handle(self, *args, **options):
        now = timezone.now()
        delay_hours = getattr(settings, 'NOTIFICATIONS_ESCALADE_HOURS', 24)
        threshold = now - timezone.timedelta(hours=delay_hours)

        qs = Notification.objects.filter(
            priority='HIGH',
            status__in=['QUEUED', 'SENT'],
            escalated=False,
            channel='IN_APP',
            created_at__lte=threshold
        )
        count = 0
        for notif in qs.iterator():
            user = notif.user
            if getattr(user, 'email', None):
                subject = f"[PTDL] Rappel critique : {notif.verb}"
                try:
                    body = render_to_string(
                        f"notifications/emails/ESCALADE_body.txt",
                        {'notif': notif}
                    )
                except Exception:
                    body = f"Notification critique non lue : {notif.verb}\n\nDétails : {notif.payload}"
                send_mail(
                    subject=subject,
                    message=body,
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@example.com'),
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            notif.escalated = True
            notif.save(update_fields=['escalated'])
            DeliveryLog.objects.create(notification=notif, channel='EMAIL', status='SENT', attempts=1)
            count += 1
        self.stdout.write(self.style.SUCCESS(f"Notifications escaladées : {count}"))
