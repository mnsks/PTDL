from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from .models import Task, Comment
from .forms import TaskForm, CommentForm, EvaluationForm
from apps.users.models import Team, UserProfile
from .evaluation import Evaluation
from utils.permissions import (
    can_view_task, can_manage_task,
    user_can_manage_task, user_can_view_task
)
from .decorators import require_task_view, require_task_management
from apps.audit_log.services import AuditLogger

@login_required
def task_list(request):
    priority = request.GET.get('priority', '')
    type_ = request.GET.get('type', '')
    tasks = Task.objects.select_related('project').prefetch_related('assignees').all()
    
    # Filtrer les tâches selon les permissions
    if not request.user.is_superuser:
        # Utilisateur ne voit que les tâches auxquelles il a accès
        accessible_tasks = []
        for task in tasks:
            if can_view_task(request.user, task):
                accessible_tasks.append(task.id)
        tasks = tasks.filter(id__in=accessible_tasks)
    
    if priority:
        tasks = tasks.filter(priority=priority)
    if type_:
        tasks = tasks.filter(type=type_)
    priorities = Task.PRIORITY_CHOICES
    types = Task.TYPE_CHOICES
    # Pagination
    paginator = Paginator(tasks, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'tasks/task_list.html', {
        'tasks': page_obj.object_list,
        'page_obj': page_obj,
        'priority': priority,
        'type': type_,
        'priorities': priorities,
        'types': types,
    })

@login_required
def kanban_board(request):
    priority = request.GET.get('priority', '')
    type_ = request.GET.get('type', '')
    statuses = Task.STATUS_CHOICES
    priorities = Task.PRIORITY_CHOICES
    types = Task.TYPE_CHOICES
    columns = []
    for code, label in statuses:
        tasks = Task.objects.filter(status=code).select_related('project').prefetch_related('assignees')
        if priority:
            tasks = tasks.filter(priority=priority)
        if type_:
            tasks = tasks.filter(type=type_)
        columns.append({
            'code': code,
            'label': label,
            'tasks': tasks
        })
    return render(request, 'tasks/kanban.html', {
        'columns': columns,
        'priority': priority,
        'type': type_,
        'priorities': priorities,
        'types': types,
    })

@login_required
def calendar_view(request):
    tasks = Task.objects.select_related('project').prefetch_related('assignees').order_by('due_date', 'title')
    return render(request, 'tasks/calendar.html', {'tasks': tasks})

@login_required
def dashboard_view(request):
    from django.utils import timezone
    from .models import Project
    now = timezone.now().date()
    # Filtres dynamiques
    priority = request.GET.get('priority', '')
    type_ = request.GET.get('type', '')
    status = request.GET.get('status', '')
    project = request.GET.get('project', '')
    
    # Récupérer les tâches avec les mêmes permissions que task_list
    tasks = Task.objects.select_related('project').prefetch_related('assignees').all()
    
    # Filtrer les tâches selon les permissions
    if not request.user.is_superuser:
        # Utilisateur ne voit que les tâches auxquelles il a accès
        accessible_tasks = []
        for task in tasks:
            if can_view_task(request.user, task):
                accessible_tasks.append(task.id)
        tasks = tasks.filter(id__in=accessible_tasks)
    
    # Appliquer les filtres
    if priority:
        tasks = tasks.filter(priority=priority)
    if type_:
        tasks = tasks.filter(type=type_)
    if status:
        tasks = tasks.filter(status=status)
    if project:
        tasks = tasks.filter(project__pk=project)
    # Préparer les données pour le graphique
    status_data = {}
    for code, label in Task.STATUS_CHOICES:
        count = tasks.filter(status=code).count()
        if count > 0:  # Ne pas inclure les statuts avec 0 tâches
            status_data[label] = count
    
    stats = {
        'total': tasks.count(),
        'done': tasks.filter(status='DONE').count(),
        'in_progress': tasks.filter(status='INPR').count(),
        'late': tasks.filter(status__in=['INPR', 'TODO'], due_date__lt=now).count(),
        'by_status': status_data,
        'next_due': tasks.filter(due_date__gte=now).order_by('due_date')[:5],
    }
    context = {
        'stats': stats,
        'priorities': Task.PRIORITY_CHOICES,
        'types': Task.TYPE_CHOICES,
        'statuses': Task.STATUS_CHOICES,
        'projects': Project.objects.all(),
        'request': request,
    }
    
    # Debug print URGENT
    print(f"=== DASHBOARD VIEW APPELÉE ===")
    print(f"User: {request.user.username}")
    print(f"Is authenticated: {request.user.is_authenticated}")
    print(f"URL path: {request.path}")
    print(f"Total tasks in DB: {Task.objects.count()}")
    print(f"Tasks after filtering: {tasks.count()}")
    print(f"Stats calculated: {stats}")
    print(f"Status data: {status_data}")
    print(f"Context keys: {list(context.keys())}")
    print("=== FIN DEBUG DASHBOARD ===")
    
    return render(request, 'tasks/dashboard.html', context)

from django.contrib.auth.decorators import user_passes_test

def is_task_creator(user):
    return user.is_superuser or user.groups.filter(name__in=["Admin", "Manager", "Chef de projet", "Membre"]).exists()

@user_passes_test(is_task_creator)
@login_required
def task_create(request):
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            
            # Audit log
            AuditLogger.log_create(
                task, 
                actor=request.user,
                message=f"Tâche '{task.title}' créée",
                request_id=getattr(request, 'audit_request_id', None)
            )
            
            messages.success(request, "Tâche créée avec succès.")
            return redirect('tasks:task_detail', pk=task.pk)
    else:
        form = TaskForm(user=request.user)
    return render(request, 'tasks/task_form.html', {'form': form})

@user_passes_test(is_task_creator)
@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, user=request.user)
        if form.is_valid():
            # Récupérer les assignés avant modification
            old_assignees = set(task.assignees.all())
            form.save()
            # Mise à jour des dépendances explicites
            from .models import TaskDependency
            TaskDependency.objects.filter(task=task).delete()
            dependencies = form.cleaned_data.get('dependencies')
            if dependencies:
                for dep in dependencies:
                    TaskDependency.objects.get_or_create(task=task, blocked_by=dep)
            # Après sauvegarde, récupérer les nouveaux assignés
            new_assignees = set(task.assignees.all())
            added = new_assignees - old_assignees
            if added:
                from apps.notifications.models import Notification
                for user in added:
                    Notification.objects.create(
                        user=user,
                        verb=f"Vous avez été assigné à la tâche : {task.title}",
                        content_object=task,
                        payload={
                            'project': str(task.project) if task.project else '',
                            'due_date': str(task.due_date) if task.due_date else '',
                            'priority': task.get_priority_display(),
                            'assigner': request.user.get_full_name() or request.user.username,
                        },
                        channel='IN_APP',
                        status='QUEUED',
                        priority='NORMAL',
                    )
            # TODO: gérer les fichiers joints
            return redirect('tasks:task_list')
    else:
        # Pré-remplir les dépendances existantes
        from .models import TaskDependency
        initial = {'dependencies': [dep.blocked_by.pk for dep in TaskDependency.objects.filter(task=task)]}
        form = TaskForm(instance=task, initial=initial, user=request.user)
    return render(request, 'tasks/task_form.html', {'form': form, 'is_edit': True, 'task': task})

from apps.audit_log.models import AuditEntry

def get_task_graph(task, max_depth=2):
    from .models import TaskDependency, Task
    nodes = {}
    edges = set()
    def recurse(current_task, depth):
        if depth > max_depth or current_task.pk in nodes:
            return
        nodes[current_task.pk] = current_task.title
        # Dépendances entrantes
        for dep in TaskDependency.objects.filter(task=current_task):
            edges.add((dep.blocked_by.pk, current_task.pk))
            recurse(dep.blocked_by, depth+1)
        # Dépendances sortantes
        for dep in TaskDependency.objects.filter(blocked_by=current_task):
            edges.add((current_task.pk, dep.task.pk))
            recurse(dep.task, depth+1)
    recurse(task, 0)
    return nodes, edges

from django.contrib import messages

def task_dependencies_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    from .forms import TaskForm, TaskFileUploadForm
    from .models import TaskDependency
    # Pré-remplir les dépendances existantes
    initial = {'dependencies': [dep.blocked_by.pk for dep in TaskDependency.objects.filter(task=task)]}
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, initial=initial, user=request.user)
        if form.is_valid():
            TaskDependency.objects.filter(task=task).delete()
            dependencies = form.cleaned_data.get('dependencies')
            if dependencies:
                for dep in dependencies:
                    TaskDependency.objects.get_or_create(task=task, blocked_by=dep)
            messages.success(request, "Dépendances mises à jour avec succès.")
            return redirect('tasks:task_dependencies_edit', pk=task.pk)
        else:
            messages.error(request, "Corrigez les erreurs dans le formulaire.")
    else:
        form = TaskForm(instance=task, initial=initial, user=request.user)
    # On n'affiche que le champ dépendances dans le template dédié
    form.fields = {'dependencies': form.fields['dependencies']}
    return render(request, 'tasks/task_dependencies_edit.html', {'form': form, 'task': task})

@login_required
@require_task_view
def task_detail(request, pk, task=None):
    # Le décorateur peut passer la tâche pour éviter une requête supplémentaire
    if task is None:
        task = get_object_or_404(Task, pk=pk)
    user_can_manage = can_manage_task(request.user, task)
    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'user_can_manage': user_can_manage
    })

    audit_entries = AuditEntry.objects.filter(
        content_type=AuditEntry._meta.get_field('content_type').related_model.objects.get_for_model(type(task)),
        object_id=task.pk
    ).select_related('actor').order_by('-created_at')
    # Fichiers joints
    from .models import TaskFile
    files = TaskFile.objects.filter(task=task)
    upload_form = TaskFileUploadForm()
    # Dépendances explicites
    from .models import TaskDependency
    dependencies = TaskDependency.objects.filter(task=task).select_related('blocked_by')
    blocked_for = TaskDependency.objects.filter(blocked_by=task).select_related('task')
    # Feedback 360° liés à la tâche
    from apps.feedback.models import TaskFeedback
    feedbacks = TaskFeedback.objects.filter(task=task).select_related('author', 'target_user')
    # Graphe multi-niveaux
    nodes, edges = get_task_graph(task, max_depth=2)
    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'audit_entries': audit_entries,
        'files': files,
        'upload_form': upload_form,
        'dependencies': dependencies,
        'blocked_for': blocked_for,
        'graph_nodes': nodes,
        'graph_edges': list(edges),
        'feedbacks': feedbacks,
    })

@user_passes_test(is_task_creator)
@login_required
def upload_file(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == 'POST':
        form = TaskFileUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file_obj = form.save(commit=False)
            file_obj.task = task
            file_obj.uploaded_by = request.user
            file_obj.save()
            from django.contrib import messages
            messages.success(request, "Fichier ajouté avec succès.")
        else:
            from django.contrib import messages
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"Erreur sur le champ {field} : {error}")
    return redirect('tasks:task_detail', pk=pk)

@login_required
def delete_file(request, pk, file_id):
    task = get_object_or_404(Task, pk=pk)
    file_obj = get_object_or_404(TaskFile, pk=file_id, task=task)
    # Contrôle d'accès : seul l'uploadeur, le créateur de la tâche ou un superutilisateur peut supprimer
    if not (request.user == file_obj.uploaded_by or request.user == task.created_by or request.user.is_superuser):
        from django.contrib import messages
        messages.error(request, "Vous n'avez pas le droit de supprimer ce fichier.")
        return redirect('tasks:task_detail', pk=pk)
    if request.method == 'POST':
        file_obj.delete()
        from django.contrib import messages
        messages.success(request, "Fichier supprimé avec succès.")
    return redirect('tasks:task_detail', pk=pk)

from apps.users.models import Team
from django.db.models import Avg, Count

@login_required
def evaluation_list(request):
    from .evaluation import Evaluation
    member_id = request.GET.get('member')
    team_id = request.GET.get('team')
    period = request.GET.get('period')
    evaluations = Evaluation.objects.select_related('evaluator', 'evaluated_member', 'evaluated_team', 'task').order_by('-date')
    if member_id:
        evaluations = evaluations.filter(evaluated_member_id=member_id)
    if team_id:
        evaluations = evaluations.filter(evaluated_team_id=team_id)
    if period:
        from django.utils import timezone
        now = timezone.now()
        if period == 'month':
            evaluations = evaluations.filter(date__year=now.year, date__month=now.month)
        elif period == 'year':
            evaluations = evaluations.filter(date__year=now.year)
    # Statistiques simples
    member_stats = evaluations.filter(evaluated_member__isnull=False).values('evaluated_member__id', 'evaluated_member__username').annotate(avg_score=Avg('score'), count=Count('id')).order_by('-avg_score')
    team_stats = evaluations.filter(evaluated_team__isnull=False).values('evaluated_team__id', 'evaluated_team__name').annotate(avg_score=Avg('score'), count=Count('id')).order_by('-avg_score')
    
    # Préparer les données pour les graphiques
    import json
    member_labels = json.dumps([stat['evaluated_member__username'] for stat in member_stats])
    member_scores = json.dumps([float(stat['avg_score']) for stat in member_stats])
    team_labels = json.dumps([stat['evaluated_team__name'] for stat in team_stats])
    team_scores = json.dumps([float(stat['avg_score']) for stat in team_stats])
    
    stats = {
        'avg_score_member': member_stats,
        'avg_score_team': team_stats,
        'member_labels_json': member_labels,
        'member_scores_json': member_scores,
        'team_labels_json': team_labels,
        'team_scores_json': team_scores,
    }
    members = evaluations.filter(evaluated_member__isnull=False).values('evaluated_member__id', 'evaluated_member__username').distinct()
    teams = Team.objects.all()
    return render(request, 'tasks/evaluation_list.html', {
        'evaluations': evaluations,
        'stats': stats,
        'members': members,
        'teams': teams,
        'selected_member': member_id,
        'selected_team': team_id,
        'selected_period': period,
    })

from .forms import EvaluationForm
from .evaluation import Evaluation

@login_required
def evaluation_create(request):
    if request.method == 'POST':
        form = EvaluationForm(request.POST, user=request.user)
        if form.is_valid():
            form.save()
            from django.contrib import messages
            messages.success(request, "Évaluation enregistrée.")
            return redirect('tasks:task_list')
    else:
        form = EvaluationForm(user=request.user)
    return render(request, 'tasks/evaluation_form.html', {'form': form})
