from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from apps.notifications.models import Notification, DeliveryLog


class Command(BaseCommand):
    help = "Process queued notifications: In-App (mark sent) and EMAIL (send via Django email)."

    def handle(self, *args, **options):
        processed_in_app = self._process_in_app()
        processed_email = self._process_email()
        self.stdout.write(
            self.style.SUCCESS(
                f"Processed In-App={processed_in_app}, Email={processed_email} notifications."
            )
        )

    def _process_in_app(self) -> int:
        now = timezone.now()
        count = 0
        qs = Notification.objects.filter(channel='IN_APP', status='QUEUED', scheduled_at__lte=now)
        for notif in qs.iterator():
            notif.status = 'SENT'
            notif.sent_at = now
            notif.save(update_fields=['status', 'sent_at'])
            DeliveryLog.objects.create(notification=notif, channel='IN_APP', status='SENT', attempts=1)
            count += 1
        return count

    def _process_email(self) -> int:
        now = timezone.now()
        count = 0
        site_url = getattr(settings, 'SITE_URL', 'http://localhost:8000')
        qs = Notification.objects.filter(channel='EMAIL', status='QUEUED', scheduled_at__lte=now)
        
        for notif in qs.iterator():
            # Try specific template first, fallback to default
            html_template = f"notifications/email/{notif.verb}.html"
            subject_template = f"notifications/email/{notif.verb}_subject.txt"
            
            context = {
                'notification': notif,
                'user': notif.user,
                'object': notif.content_object,
                'payload': notif.payload or {},
                'site_url': site_url.rstrip('/'),
            }

            # Generate subject
            try:
                subject = render_to_string(subject_template, context).strip()
            except Exception:
                # Default subject based on verb
                verb_display = {
                    'task_assigned': 'Nouvelle tâche assignée',
                    'escalated_task_assigned': 'ESCALADE - Tâche non traitée',
                    'task_overdue': 'Tâche en retard',
                    'evaluation_received': 'Nouvelle évaluation reçue',
                }.get(notif.verb, notif.verb.replace('_', ' ').title())
                subject = f"[PTDL] {verb_display}"

            # Generate HTML body
            try:
                html_body = render_to_string(html_template, context)
            except Exception:
                # Fallback to default template
                try:
                    html_body = render_to_string('notifications/email/default.html', context)
                except Exception:
                    html_body = f"""
                    <html><body>
                    <h2>Notification PTDL</h2>
                    <p>Bonjour {notif.user.get_full_name() or notif.user.username},</p>
                    <p><strong>{notif.verb.replace('_', ' ').title()}</strong></p>
                    {f'<p>Détails: {notif.payload}</p>' if notif.payload else ''}
                    </body></html>
                    """

            try:
                from django.core.mail import EmailMultiAlternatives
                
                # Create plain text version from HTML
                import re
                text_body = re.sub('<[^<]+?>', '', html_body)
                text_body = re.sub(r'\s+', ' ', text_body).strip()
                
                msg = EmailMultiAlternatives(
                    subject=subject,
                    body=text_body,
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'no-reply@ptdl.com'),
                    to=[notif.user.email]
                )
                msg.attach_alternative(html_body, "text/html")
                msg.send()
                
                notif.status = 'SENT'
                notif.sent_at = now
                notif.save(update_fields=['status', 'sent_at'])
                DeliveryLog.objects.create(
                    notification=notif, channel='EMAIL', status='SENT', attempts=1
                )
                count += 1
                
            except Exception as e:
                notif.status = 'FAILED'
                notif.save(update_fields=['status'])
                DeliveryLog.objects.create(
                    notification=notif,
                    channel='EMAIL',
                    status='FAILED',
                    attempts=1,
                    last_error=str(e),
                )
        return count
