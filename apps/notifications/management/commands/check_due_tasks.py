from django.core.management.base import BaseCommand
from django.conf import settings
from django.utils import timezone
from django.db.models import Q

from apps.tasks.models import Task
from apps.notifications.services import notify
from apps.notifications.models import Notification


class Command(BaseCommand):
    help = "Scan tasks to create DUE_SOON and OVERDUE notifications for assignees (and optionally email)."

    def handle(self, *args, **options):
        today = timezone.localdate()
        now = timezone.now()
        horizon_days = getattr(settings, 'NOTIFICATIONS_DUE_SOON_DAYS', 2)
        due_soon_until = today + timezone.timedelta(days=horizon_days)

        # DUE_SOON: due_date within [today, due_soon_until], not done
        due_soon_qs = Task.objects.filter(
            due_date__gte=today,
            due_date__lte=due_soon_until,
        ).exclude(status='DONE')

        # OVERDUE: due_date < today, not done
        overdue_qs = Task.objects.filter(due_date__lt=today).exclude(status='DONE')

        created_due_soon = self._create_for_queryset(due_soon_qs, verb='DUE_SOON', now=now, today=today)
        created_overdue = self._create_for_queryset(overdue_qs, verb='OVERDUE', now=now, today=today)

        self.stdout.write(self.style.SUCCESS(
            f"Created DUE_SOON={created_due_soon}, OVERDUE={created_overdue} notifications."
        ))

    def _create_for_queryset(self, qs, verb: str, now, today) -> int:
        created = 0
        for task in qs.iterator():
            payload = {
                'task_title': getattr(task, 'title', str(task.pk)),
                'due_date': getattr(task, 'due_date', None),
                'project': getattr(getattr(task, 'project', None), 'name', None),
            }
            assignees = list(task.assignees.all())
            for user in assignees:
                # de-dup per day to avoid spam
                exists = Notification.objects.filter(
                    user=user,
                    verb=verb,
                    content_type__model=task._meta.model_name,
                    object_id=task.pk,
                    created_at__date=today,
                ).exists()
                if exists:
                    continue
                # In-App
                notify(user=user, event_type=verb, obj=task, payload=payload, channel='IN_APP', priority='HIGH')
                # Email (optional): create queued email if user has email
                if getattr(user, 'email', None):
                    notify(user=user, event_type=verb, obj=task, payload=payload, channel='EMAIL', priority='HIGH')
                created += 1
        return created
