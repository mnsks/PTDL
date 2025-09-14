from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.contrib.contenttypes.models import ContentType

from .models import AuditEntry


@receiver(post_save)
def audit_model_save(sender, instance, created, **kwargs):
    """
    Audit CREATE/UPDATE for key domain models.
    """
    app_label = getattr(sender._meta, 'app_label', '')
    
    # Only log for our domain apps
    if app_label not in {'tasks', 'users', 'notifications'}:
        return

    # Skip audit entries themselves to avoid recursion
    if sender == AuditEntry:
        return

    action = 'CREATE' if created else 'UPDATE'
    
    # Try to get actor from thread-local storage if available
    actor = getattr(instance, '_audit_actor', None)
    request_id = getattr(instance, '_audit_request_id', None)
    
    AuditEntry.objects.create(
        actor=actor,
        action=action,
        content_type=ContentType.objects.get_for_model(instance),
        object_id=instance.pk,
        changes=getattr(instance, '_audit_changes', {}),
        message=getattr(instance, '_audit_message', f"{sender.__name__} {action.lower()}"),
        request_id=request_id or ''
    )


@receiver(post_delete)
def audit_model_delete(sender, instance, **kwargs):
    """
    Audit DELETE for key domain models.
    """
    app_label = getattr(sender._meta, 'app_label', '')
    
    # Only log for our domain apps
    if app_label not in {'tasks', 'users', 'notifications'}:
        return

    # Skip audit entries themselves
    if sender == AuditEntry:
        return

    actor = getattr(instance, '_audit_actor', None)
    request_id = getattr(instance, '_audit_request_id', None)
    
    AuditEntry.objects.create(
        actor=actor,
        action='DELETE',
        content_type=ContentType.objects.get_for_model(instance),
        object_id=instance.pk,
        changes=getattr(instance, '_audit_changes', {}),
        message=getattr(instance, '_audit_message', f"{sender.__name__} deleted"),
        request_id=request_id or ''
    )
