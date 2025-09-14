from django.dispatch import receiver
from django.db.models.signals import m2m_changed, pre_save

from apps.tasks.models import Task, TaskAssignee
from .services import notify


@receiver(m2m_changed, sender=TaskAssignee)
def task_assignees_changed(sender, instance, action, reverse, model, pk_set, **kwargs):
    """
    Notify users when they are assigned to a task.
    Triggered on through model changes.
    """
    if action != 'post_add' or not pk_set:
        return

    # instance is a TaskAssignee when using through? For explicit sender=TaskAssignee, the signal's instance is the Task instance only when using M2M field directly.
    # Here, we fetch affected TaskAssignee rows to deduce the Task and users.
    # Safer approach: query TaskAssignee for the given task ids just created.
    # However, with sender=TaskAssignee and action 'post_add', instance is Task.
    # So cast accordingly.
    if isinstance(instance, Task):
        task = instance
        for user_id in pk_set:
            # Newly added assignee ids
            notify(
                user=task.assignees.model.objects.get(pk=user_id),
                event_type='TASK_ASSIGNED',
                obj=task,
                payload={'task_title': task.title, 'project': getattr(task.project, 'name', None)},
                channel='IN_APP',
                priority='NORMAL',
            )


@receiver(pre_save, sender=Task)
def task_status_or_approval_changed(sender, instance: Task, **kwargs):
    """
    - Notify assignees when status changes.
    - Notify validator when needs_approval becomes True.
    """
    if not instance.pk:
        # New task; status change not applicable yet
        return

    try:
        previous = Task.objects.get(pk=instance.pk)
    except Task.DoesNotExist:
        return

    # Status change
    if previous.status != instance.status:
        for user in instance.assignees.all():
            notify(
                user=user,
                event_type='STATUS_CHANGED',
                obj=instance,
                payload={'from': previous.status, 'to': instance.status, 'task_title': instance.title},
                channel='IN_APP',
                priority='NORMAL',
            )

    # Approval newly required
    if not previous.needs_approval and instance.needs_approval and instance.validator:
        notify(
            user=instance.validator,
            event_type='APPROVAL_REQUIRED',
            obj=instance,
            payload={'task_title': instance.title},
            channel='IN_APP',
            priority='HIGH',
        )
