"""
Système de permissions granulaires pour PTDL
"""
from django.contrib.auth.decorators import user_passes_test
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from functools import wraps


def has_role(user, required_roles):
    """Vérifie si l'utilisateur a un des rôles requis"""
    if not user.is_authenticated:
        return False
    
    if user.is_superuser:
        return True
        
    try:
        user_role = user.profile.role
        if isinstance(required_roles, str):
            required_roles = [required_roles]
        return user_role in required_roles
    except:
        return False


def is_admin_or_manager(user):
    """Vérifie si l'utilisateur est admin ou manager"""
    return has_role(user, ['ADMIN', 'LEAD'])


def is_team_lead(user, team=None):
    """Vérifie si l'utilisateur est chef de l'équipe spécifiée"""
    if not user.is_authenticated:
        return False
    
    if user.is_superuser:
        return True
        
    try:
        if team:
            return team.lead == user
        # Vérifie s'il est chef d'au moins une équipe
        return user.led_teams.exists()
    except:
        return False


def can_manage_task(user, task):
    """Vérifie si l'utilisateur peut gérer une tâche"""
    if not user.is_authenticated:
        return False
    
    if user.is_superuser:
        return True
        
    # Créateur de la tâche
    if task.created_by == user:
        return True
        
    # Assigné à la tâche
    if user in task.assignees.all():
        return True
        
    # Chef d'équipe des assignés
    try:
        if user.profile.role == 'LEAD':
            assigned_teams = [assignee.profile.team for assignee in task.assignees.all() 
                            if hasattr(assignee, 'profile') and assignee.profile.team]
            return any(team.lead == user for team in assigned_teams if team)
    except:
        pass
        
    return False


def can_view_task(user, task):
    """Vérifie si l'utilisateur peut voir une tâche"""
    if not user.is_authenticated:
        return False
    
    if user.is_superuser:
        return True
        
    # Peut gérer = peut voir
    if can_manage_task(user, task):
        return True
        
    # Membre de la même équipe qu'un assigné
    try:
        if hasattr(user, 'profile') and user.profile.team:
            user_team = user.profile.team
            assigned_teams = [assignee.profile.team for assignee in task.assignees.all() 
                            if hasattr(assignee, 'profile') and assignee.profile.team]
            return user_team in assigned_teams
    except:
        pass
        
    return False


def can_evaluate(user, target_user=None, target_team=None):
    """Vérifie si l'utilisateur peut évaluer un membre ou une équipe"""
    if not user.is_authenticated:
        return False
    
    if user.is_superuser:
        return True
        
    try:
        # Admin peut évaluer tout le monde
        if user.profile.role == 'ADMIN':
            return True
            
        # Chef d'équipe peut évaluer ses membres
        if user.profile.role == 'LEAD':
            if target_user and hasattr(target_user, 'profile'):
                return target_user.profile.team in user.led_teams.all()
            if target_team:
                return target_team.lead == user
                
        # Manager peut évaluer ses rapports directs
        if target_user and hasattr(target_user, 'profile'):
            return target_user.profile.manager == user
            
    except:
        pass
        
    return False


# Décorateurs de permissions

def require_role(roles):
    """Décorateur pour vérifier les rôles"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not has_role(request.user, roles):
                raise PermissionDenied("Permissions insuffisantes")
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_admin_or_manager(view_func):
    """Décorateur pour admin ou manager uniquement"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not is_admin_or_manager(request.user):
            raise PermissionDenied("Accès réservé aux administrateurs et chefs d'équipe")
        return view_func(request, *args, **kwargs)
    return wrapper


def require_task_access(access_type='view'):
    """Décorateur pour vérifier l'accès aux tâches"""
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            from apps.tasks.models import Task
            task_id = kwargs.get('pk') or kwargs.get('task_id')
            task = get_object_or_404(Task, pk=task_id)
            
            if access_type == 'manage':
                if not can_manage_task(request.user, task):
                    raise PermissionDenied("Vous ne pouvez pas gérer cette tâche")
            else:  # view
                if not can_view_task(request.user, task):
                    raise PermissionDenied("Vous ne pouvez pas voir cette tâche")
                    
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_evaluation_permission(view_func):
    """Décorateur pour vérifier les permissions d'évaluation"""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        # Cette vérification sera faite dans la vue selon le contexte
        # (membre ou équipe à évaluer)
        return view_func(request, *args, **kwargs)
    return wrapper


# Fonctions utilitaires pour les templates

def user_can_manage_task(user, task):
    """Version template-friendly"""
    return can_manage_task(user, task)


def user_can_view_task(user, task):
    """Version template-friendly"""
    return can_view_task(user, task)


def user_can_evaluate(user, target_user=None, target_team=None):
    """Version template-friendly"""
    return can_evaluate(user, target_user, target_team)


def user_can_view_audit_logs(user):
    """Check if user can view audit logs"""
    if user.is_superuser:
        return True
    
    try:
        profile = user.userprofile
        return profile.role in ['ADMIN', 'LEAD']
    except:
        return False
