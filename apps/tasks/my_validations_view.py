from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from apps.tasks.models import Task

@login_required
def my_validations(request):
    tasks = Task.objects.filter(
        validator=request.user,
        needs_approval=True,
        approval_status='PENDING'
    ).select_related('project', 'created_by').order_by('-created_at')
    return render(request, 'tasks/my_validations.html', {'tasks': tasks})
