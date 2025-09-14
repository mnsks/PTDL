from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone
from django.db import models

from apps.tasks.models import Task
from apps.feedback.models import TaskFeedback


@login_required
def index(request):
    today = timezone.localdate()
    me = request.user

    # Check if user has assigned tasks, if not show all tasks they can see
    user_assigned_tasks = Task.objects.filter(assignees=me).exists()
    
    if user_assigned_tasks:
        my_tasks_today = (
            Task.objects.filter(assignees=me, due_date=today)
            .order_by('due_date', 'title')[:8]
        )
        my_overdue = (
            Task.objects.filter(assignees=me, due_date__lt=today)
            .exclude(status='DONE')
            .order_by('due_date')[:8]
        )
    else:
        # Show recent tasks if no assigned tasks
        my_tasks_today = (
            Task.objects.filter(due_date=today)
            .order_by('due_date', 'title')[:8]
        )
        my_overdue = (
            Task.objects.filter(due_date__lt=today)
            .exclude(status='DONE')
            .order_by('due_date')[:8]
        )
    
    approvals_pending = (
        Task.objects.filter(needs_approval=True, validator=me)
        .order_by('updated_at')[:8]
    )

    # KPIs - adjust based on whether user has assigned tasks
    seven_days_ago = today - timezone.timedelta(days=7)
    if user_assigned_tasks:
        throughput_7d = Task.objects.filter(
            assignees=me, status='DONE', updated_at__date__gte=seven_days_ago
        ).count()
        # On-time rate among tasks done in last 30 days
        thirty_days_ago = today - timezone.timedelta(days=30)
        done_last_30 = Task.objects.filter(
            assignees=me, status='DONE', updated_at__date__gte=thirty_days_ago
        )
    else:
        # Show general system metrics if no assigned tasks
        throughput_7d = Task.objects.filter(
            status='DONE', updated_at__date__gte=seven_days_ago
        ).count()
        thirty_days_ago = today - timezone.timedelta(days=30)
        done_last_30 = Task.objects.filter(
            status='DONE', updated_at__date__gte=thirty_days_ago
        )
    
    done_count = done_last_30.count()
    on_time_count = done_last_30.filter(due_date__isnull=False, updated_at__date__lte=models.F('due_date')).count() if done_count else 0
    on_time_rate = (on_time_count / done_count * 100.0) if done_count else 0.0
    # Average feedback rating for me (received)
    avg_feedback = TaskFeedback.objects.filter(target_user=me).aggregate(models.Avg('rating'))['rating__avg']

    is_admin_or_manager = me.is_superuser or me.groups.filter(name__in=['Admin', 'Manager']).exists()
    # Données pour graphiques
    from django.db.models import Count
    if user_assigned_tasks:
        status_counts = (
            Task.objects.filter(assignees=me)
            .values('status')
            .annotate(count=Count('id'))
        )
    else:
        # Show all tasks status if no assigned tasks
        status_counts = (
            Task.objects.all()
            .values('status')
            .annotate(count=Count('id'))
        )
    status_labels = []
    status_data = []
    status_map = dict(Task.STATUS_CHOICES)
    for item in status_counts:
        status_labels.append(status_map.get(item['status'], item['status']))
        status_data.append(item['count'])

    feedback_counts = (
        TaskFeedback.objects.filter(target_user=me)
        .values('rating')
        .annotate(count=Count('id'))
        .order_by('rating')
    )
    feedback_labels = [str(item['rating']) for item in feedback_counts]
    feedback_data = [item['count'] for item in feedback_counts]

    ctx = {
        'my_tasks_today': my_tasks_today,
        'my_overdue': my_overdue,
        'approvals_pending': approvals_pending,
        'throughput_7d': throughput_7d,
        'on_time_rate': round(on_time_rate, 1) if on_time_rate else 0,
        'avg_feedback': round(avg_feedback, 2) if avg_feedback else None,
        'is_admin_or_manager': is_admin_or_manager,
        'task_status_labels': status_labels,
        'task_status_counts': status_data,
        'feedback_labels': feedback_labels,
        'feedback_counts': feedback_data,
    }
    return render(request, 'dashboard/index.html', ctx)

