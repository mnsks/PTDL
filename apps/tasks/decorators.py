"""
Décorateurs spécifiques aux tâches avec gestion des permissions
"""
from functools import wraps
from django.shortcuts import get_object_or_404
from django.core.exceptions import PermissionDenied
from utils.permissions import can_manage_task, can_view_task


def task_permission_required(permission_type='view'):
    """
    Décorateur pour vérifier les permissions sur une tâche
    permission_type: 'view' ou 'manage'
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            from .models import Task
            
            # Récupérer l'ID de la tâche depuis les paramètres
            task_id = kwargs.get('pk') or kwargs.get('task_id')
            if not task_id:
                raise PermissionDenied("ID de tâche manquant")
                
            task = get_object_or_404(Task, pk=task_id)
            
            # Vérifier les permissions
            if permission_type == 'manage':
                if not can_manage_task(request.user, task):
                    raise PermissionDenied("Vous ne pouvez pas gérer cette tâche")
            else:  # view
                if not can_view_task(request.user, task):
                    raise PermissionDenied("Vous ne pouvez pas voir cette tâche")
            
            # Ajouter la tâche au contexte pour éviter une requête supplémentaire
            kwargs['task'] = task
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_task_management(view_func):
    """Décorateur simplifié pour les vues nécessitant la gestion de tâche"""
    return task_permission_required('manage')(view_func)


def require_task_view(view_func):
    """Décorateur simplifié pour les vues nécessitant la vue de tâche"""
    return task_permission_required('view')(view_func)
