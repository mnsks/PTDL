"""
Audit logging service for tracking changes across the application.
"""
import uuid
from typing import Dict, Any, Optional
from django.contrib.contenttypes.models import ContentType
from django.contrib.auth import get_user_model
from django.db import models

from .models import AuditEntry

User = get_user_model()


class AuditLogger:
    """Service for creating audit log entries"""
    
    @staticmethod
    def log_create(obj: models.Model, actor: User = None, message: str = "", 
                   request_id: str = None, changes: Dict[str, Any] = None):
        """Log object creation"""
        return AuditLogger._create_entry(
            action='CREATE',
            obj=obj,
            actor=actor,
            message=message or f"Created {obj._meta.verbose_name}",
            request_id=request_id,
            changes=changes or {}
        )
    
    @staticmethod
    def log_update(obj: models.Model, actor: User = None, message: str = "",
                   request_id: str = None, changes: Dict[str, Any] = None):
        """Log object update"""
        return AuditLogger._create_entry(
            action='UPDATE',
            obj=obj,
            actor=actor,
            message=message or f"Updated {obj._meta.verbose_name}",
            request_id=request_id,
            changes=changes or {}
        )
    
    @staticmethod
    def log_delete(obj: models.Model, actor: User = None, message: str = "",
                   request_id: str = None, changes: Dict[str, Any] = None):
        """Log object deletion"""
        return AuditLogger._create_entry(
            action='DELETE',
            obj=obj,
            actor=actor,
            message=message or f"Deleted {obj._meta.verbose_name}",
            request_id=request_id,
            changes=changes or {}
        )
    
    @staticmethod
    def log_status_change(obj: models.Model, old_status: str, new_status: str,
                         actor: User = None, message: str = "", request_id: str = None):
        """Log status change"""
        changes = {
            'status': {'old': old_status, 'new': new_status}
        }
        return AuditLogger._create_entry(
            action='STATUS',
            obj=obj,
            actor=actor,
            message=message or f"Status changed from {old_status} to {new_status}",
            request_id=request_id,
            changes=changes
        )
    
    @staticmethod
    def log_approval(obj: models.Model, approved: bool, actor: User = None,
                    message: str = "", request_id: str = None):
        """Log approval/rejection"""
        action_text = "approved" if approved else "rejected"
        return AuditLogger._create_entry(
            action='APPROVAL',
            obj=obj,
            actor=actor,
            message=message or f"{obj._meta.verbose_name.title()} {action_text}",
            request_id=request_id,
            changes={'approved': approved}
        )
    
    @staticmethod
    def log_assignment(obj: models.Model, old_assignee: User = None, 
                      new_assignee: User = None, actor: User = None,
                      message: str = "", request_id: str = None):
        """Log assignment changes"""
        changes = {
            'assigned_to': {
                'old': old_assignee.username if old_assignee else None,
                'new': new_assignee.username if new_assignee else None
            }
        }
        
        if old_assignee and new_assignee:
            msg = f"Reassigned from {old_assignee.username} to {new_assignee.username}"
        elif new_assignee:
            msg = f"Assigned to {new_assignee.username}"
        else:
            msg = f"Unassigned from {old_assignee.username}"
            
        return AuditLogger._create_entry(
            action='UPDATE',
            obj=obj,
            actor=actor,
            message=message or msg,
            request_id=request_id,
            changes=changes
        )
    
    @staticmethod
    def _create_entry(action: str, obj: models.Model, actor: User = None,
                     message: str = "", request_id: str = None,
                     changes: Dict[str, Any] = None) -> AuditEntry:
        """Create audit entry"""
        if not request_id:
            request_id = str(uuid.uuid4())[:8]
            
        content_type = ContentType.objects.get_for_model(obj)
        
        return AuditEntry.objects.create(
            actor=actor,
            action=action,
            content_type=content_type,
            object_id=obj.pk,
            changes=changes or {},
            message=message,
            request_id=request_id
        )
    
    @staticmethod
    def get_object_history(obj: models.Model, limit: int = 50):
        """Get audit history for an object"""
        content_type = ContentType.objects.get_for_model(obj)
        return AuditEntry.objects.filter(
            content_type=content_type,
            object_id=obj.pk
        ).select_related('actor')[:limit]


class AuditMiddleware:
    """Middleware to add request_id to audit logs"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Generate unique request ID
        request.audit_request_id = str(uuid.uuid4())[:8]
        response = self.get_response(request)
        return response


def audit_model_changes(sender, instance, created, **kwargs):
    """Signal handler for automatic model change auditing"""
    # Skip if no request context (e.g., management commands)
    try:
        from django.core.context_processors import request
        if hasattr(request, 'user') and request.user.is_authenticated:
            actor = request.user
            request_id = getattr(request, 'audit_request_id', None)
        else:
            actor = None
            request_id = None
    except:
        actor = None
        request_id = None
    
    if created:
        AuditLogger.log_create(instance, actor=actor, request_id=request_id)
    else:
        # For updates, we'd need to track field changes
        # This is a simplified version
        AuditLogger.log_update(instance, actor=actor, request_id=request_id)
