from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect
from apps.tasks.models import Task

@login_required
def approve_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.user != task.validator or not task.needs_approval or task.approval_status != 'PENDING':
        messages.error(request, "Action non autorisée.")
        return redirect('tasks:task_detail', pk=pk)
    task.approval_status = 'APPROVED'
    task.save(update_fields=['approval_status'])
    messages.success(request, "Tâche validée avec succès.")
    # Audit log
    from apps.audit_log.models import AuditEntry
    AuditEntry.objects.create(
        actor=request.user,
        action='APPROVAL',
        content_object=task,
        message='Tâche validée',
        changes={'approval_status': 'APPROVED'}
    )
    # Notification à l'auteur (interface)
    if task.created_by != request.user:
        from django.contrib.messages import add_message, INFO
        add_message(request, INFO, f"L'auteur {task.created_by.get_full_name() or task.created_by.username} a été notifié de la validation.")
    return redirect('tasks:task_detail', pk=pk)

@login_required
def reject_task(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.user != task.validator or not task.needs_approval or task.approval_status != 'PENDING':
        messages.error(request, "Action non autorisée.")
        return redirect('tasks:task_detail', pk=pk)
    task.approval_status = 'REJECTED'
    task.save(update_fields=['approval_status'])
    messages.success(request, "Tâche refusée.")
    # Audit log
    from apps.audit_log.models import AuditEntry
    AuditEntry.objects.create(
        actor=request.user,
        action='APPROVAL',
        content_object=task,
        message='Tâche refusée',
        changes={'approval_status': 'REJECTED'}
    )
    # Notification à l'auteur (interface)
    if task.created_by != request.user:
        from django.contrib.messages import add_message, INFO
        add_message(request, INFO, f"L'auteur {task.created_by.get_full_name() or task.created_by.username} a été notifié du refus.")
    return redirect('tasks:task_detail', pk=pk)
