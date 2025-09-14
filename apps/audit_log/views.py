from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.contrib.contenttypes.models import ContentType
from django.http import Http404

from .models import AuditEntry
from utils.permissions import user_can_view_audit_logs


@login_required
def audit_list(request):
    """List all audit entries (admin only)"""
    if not user_can_view_audit_logs(request.user):
        raise Http404("Not authorized to view audit logs")
    
    entries = AuditEntry.objects.select_related('actor', 'content_type').all()
    
    # Filter by action
    action_filter = request.GET.get('action')
    if action_filter:
        entries = entries.filter(action=action_filter)
    
    # Filter by actor
    actor_filter = request.GET.get('actor')
    if actor_filter:
        entries = entries.filter(actor__username__icontains=actor_filter)
    
    # Filter by content type
    model_filter = request.GET.get('model')
    if model_filter:
        try:
            app_label, model = model_filter.split('.')
            content_type = ContentType.objects.get(app_label=app_label, model=model)
            entries = entries.filter(content_type=content_type)
        except (ValueError, ContentType.DoesNotExist):
            pass
    
    paginator = Paginator(entries, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get available actions and models for filters
    actions = AuditEntry.ACTION_CHOICES
    content_types = ContentType.objects.filter(
        app_label__in=['tasks', 'users', 'notifications']
    ).values_list('app_label', 'model').distinct()
    
    return render(request, 'audit_log/list.html', {
        'page_obj': page_obj,
        'entries': page_obj.object_list,
        'actions': actions,
        'content_types': content_types,
        'current_filters': {
            'action': action_filter,
            'actor': actor_filter,
            'model': model_filter,
        }
    })


@login_required
def object_audit_history(request, content_type_id, object_id):
    """Show audit history for a specific object"""
    if not user_can_view_audit_logs(request.user):
        raise Http404("Not authorized to view audit logs")
    
    content_type = get_object_or_404(ContentType, id=content_type_id)
    
    entries = AuditEntry.objects.filter(
        content_type=content_type,
        object_id=object_id
    ).select_related('actor').order_by('-created_at')
    
    # Try to get the actual object for context
    try:
        model_class = content_type.model_class()
        obj = model_class.objects.get(pk=object_id)
    except:
        obj = None
    
    paginator = Paginator(entries, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'audit_log/object_history.html', {
        'page_obj': page_obj,
        'entries': page_obj.object_list,
        'content_type': content_type,
        'object_id': object_id,
        'object': obj,
    })
