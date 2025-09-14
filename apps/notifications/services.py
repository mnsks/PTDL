from datetime import datetime, timedelta
from typing import Any, Optional, List
import logging

from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.conf import settings

from .models import Notification, NotificationPreference, DeliveryLog

logger = logging.getLogger(__name__)


def notify(
    user,
    event_type: str,
    obj: Optional[Any] = None,
    payload: Optional[dict] = None,
    channel: str = 'IN_APP',
    priority: str = 'NORMAL',
    scheduled_at: Optional[datetime] = None,
) -> Notification:
    """Create a notification record. Delivery processing is handled separately.

    Args:
        user: Django auth user instance.
        event_type: Short code for the event (e.g., 'TASK_ASSIGNED').
        obj: Optional model instance to link (Task, Project, Comment...).
        payload: Extra data for rendering the notification.
        channel: 'IN_APP' or 'EMAIL'.
        priority: 'LOW'|'NORMAL'|'HIGH'.
        scheduled_at: If provided, sets when the notification should be sent.
    """
    content_type = None
    object_id = None
    if obj is not None:
        content_type = ContentType.objects.get_for_model(obj.__class__)
        object_id = obj.pk

    notif = Notification.objects.create(
        user=user,
        verb=event_type,
        content_type=content_type,
        object_id=object_id,
        payload=payload or {},
        channel=channel,
        priority=priority,
        scheduled_at=scheduled_at if scheduled_at else timezone.now(),
        status='QUEUED',
    )
    return notif


def notify_with_escalation(
    user,
    event_type: str,
    obj: Optional[Any] = None,
    payload: Optional[dict] = None,
    escalate_after_hours: int = 24,
    escalate_to_manager: bool = True
) -> List[Notification]:
    """
    Crée une notification avec escalade automatique
    
    Args:
        user: Utilisateur à notifier
        event_type: Type d'événement
        obj: Objet lié (tâche, projet, etc.)
        payload: Données supplémentaires
        escalate_after_hours: Heures avant escalade
        escalate_to_manager: Escalader vers le manager
    """
    notifications = []
    
    # Notification principale
    main_notif = notify(user, event_type, obj, payload, 'IN_APP', 'NORMAL')
    notifications.append(main_notif)
    
    # Notification email si activée
    if should_send_email(user, event_type):
        email_notif = notify(user, event_type, obj, payload, 'EMAIL', 'NORMAL')
        notifications.append(email_notif)
    
    # Programmer l'escalade
    if escalate_to_manager and escalate_after_hours > 0:
        escalation_time = timezone.now() + timedelta(hours=escalate_after_hours)
        
        # Trouver le manager
        manager = get_user_manager(user)
        if manager:
            escalation_payload = payload.copy() if payload else {}
            escalation_payload.update({
                'escalated_from': user.username,
                'original_event': event_type,
                'escalation_reason': f'Pas de réponse après {escalate_after_hours}h'
            })
            
            escalation_notif = notify(
                manager, 
                f'ESCALATED_{event_type}', 
                obj, 
                escalation_payload,
                'EMAIL',
                'HIGH',
                escalation_time
            )
            notifications.append(escalation_notif)
    
    return notifications


def should_send_email(user, event_type: str) -> bool:
    """Vérifie si l'utilisateur souhaite recevoir des emails pour ce type d'événement"""
    try:
        # Vérifier les préférences utilisateur
        if hasattr(user, 'profile') and not user.profile.notify_email:
            return False
            
        # Vérifier les préférences spécifiques
        pref = NotificationPreference.objects.filter(
            user=user, 
            event_type=event_type
        ).first()
        
        if pref:
            return pref.channel_email_enabled
            
        # Par défaut, envoyer les emails pour les événements importants
        important_events = [
            'TASK_ASSIGNED', 'TASK_OVERDUE', 'TASK_APPROVED', 
            'TASK_REJECTED', 'ESCALATED_TASK_ASSIGNED'
        ]
        return event_type in important_events
        
    except Exception as e:
        logger.warning(f"Erreur lors de la vérification des préférences email: {e}")
        return False


def get_user_manager(user):
    """Récupère le manager d'un utilisateur"""
    try:
        if hasattr(user, 'profile') and user.profile.manager:
            return user.profile.manager
        
        # Fallback: chef d'équipe
        if hasattr(user, 'profile') and user.profile.team and user.profile.team.lead:
            return user.profile.team.lead
            
        return None
    except Exception:
        return None


def send_email_notification(notification: Notification) -> bool:
    """Envoie une notification par email"""
    try:
        if notification.channel != 'EMAIL':
            return False
            
        user = notification.user
        if not user.email:
            logger.warning(f"Pas d'email pour l'utilisateur {user.username}")
            return False
        
        # Préparer le contexte
        context = {
            'user': user,
            'notification': notification,
            'object': notification.content_object,
            'payload': notification.payload,
            'site_url': getattr(settings, 'SITE_URL', 'http://localhost:8000')
        }
        
        # Choisir le template selon le type d'événement
        template_name = f'notifications/email/{notification.verb.lower()}.html'
        fallback_template = 'notifications/email/default.html'
        
        try:
            html_content = render_to_string(template_name, context)
        except:
            html_content = render_to_string(fallback_template, context)
        
        # Sujet de l'email
        subject = get_email_subject(notification)
        
        # Envoyer l'email
        send_mail(
            subject=subject,
            message='',  # Version texte vide, on utilise HTML
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_content,
            fail_silently=False
        )
        
        # Marquer comme envoyé
        notification.status = 'SENT'
        notification.sent_at = timezone.now()
        notification.save()
        
        # Log de livraison
        DeliveryLog.objects.create(
            notification=notification,
            channel='EMAIL',
            status='SENT',
            attempts=1
        )
        
        logger.info(f"Email envoyé avec succès à {user.email} pour {notification.verb}")
        return True
        
    except Exception as e:
        logger.error(f"Erreur lors de l'envoi d'email: {e}")
        
        # Marquer comme échoué
        notification.status = 'FAILED'
        notification.save()
        
        # Log d'erreur
        DeliveryLog.objects.create(
            notification=notification,
            channel='EMAIL',
            status='FAILED',
            attempts=1,
            last_error=str(e)
        )
        
        return False


def get_email_subject(notification: Notification) -> str:
    """Génère le sujet de l'email selon le type de notification"""
    subjects = {
        'TASK_ASSIGNED': 'Nouvelle tâche assignée',
        'TASK_OVERDUE': 'Tâche en retard',
        'TASK_APPROVED': 'Tâche approuvée',
        'TASK_REJECTED': 'Tâche refusée',
        'ESCALATED_TASK_ASSIGNED': 'Escalade: Tâche non traitée',
        'EVALUATION_RECEIVED': 'Nouvelle évaluation reçue',
        'FEEDBACK_RECEIVED': 'Nouveau feedback reçu',
    }
    
    base_subject = subjects.get(notification.verb, 'Notification PTDL')
    
    # Ajouter le nom de l'objet si disponible
    if notification.content_object:
        if hasattr(notification.content_object, 'title'):
            return f"{base_subject}: {notification.content_object.title}"
        elif hasattr(notification.content_object, 'name'):
            return f"{base_subject}: {notification.content_object.name}"
    
    return base_subject


def process_pending_notifications():
    """Traite les notifications en attente (à appeler via une tâche cron/celery)"""
    now = timezone.now()
    
    # Notifications email en attente
    email_notifications = Notification.objects.filter(
        channel='EMAIL',
        status='QUEUED',
        scheduled_at__lte=now
    )
    
    for notification in email_notifications:
        send_email_notification(notification)
    
    # Marquer les notifications in-app comme envoyées
    Notification.objects.filter(
        channel='IN_APP',
        status='QUEUED',
        scheduled_at__lte=now
    ).update(status='SENT', sent_at=now)


def mark_notification_as_read(notification_id: int, user) -> bool:
    """Marque une notification comme lue"""
    try:
        notification = Notification.objects.get(
            id=notification_id,
            user=user,
            channel='IN_APP'
        )
        notification.status = 'READ'
        notification.read_at = timezone.now()
        notification.save()
        return True
    except Notification.DoesNotExist:
        return False


# Fonctions de convenance pour les événements courants

def notify_task_assigned(task, assignee, assigner):
    """Notifie l'assignation d'une tâche"""
    payload = {
        'task_title': task.title,
        'assigner_name': assigner.get_full_name() or assigner.username,
        'due_date': task.due_date.isoformat() if task.due_date else None
    }
    
    return notify_with_escalation(
        assignee,
        'TASK_ASSIGNED',
        task,
        payload,
        escalate_after_hours=24
    )


def notify_task_overdue(task):
    """Notifie qu'une tâche est en retard"""
    notifications = []
    
    for assignee in task.assignees.all():
        payload = {
            'task_title': task.title,
            'due_date': task.due_date.isoformat() if task.due_date else None,
            'days_overdue': (timezone.now().date() - task.due_date).days if task.due_date else 0
        }
        
        notifs = notify_with_escalation(
            assignee,
            'TASK_OVERDUE',
            task,
            payload,
            escalate_after_hours=12  # Escalade plus rapide pour les retards
        )
        notifications.extend(notifs)
    
    return notifications


def notify_evaluation_received(evaluation, evaluated_user):
    """Notifie qu'une évaluation a été reçue"""
    payload = {
        'evaluator_name': evaluation.evaluator.get_full_name() or evaluation.evaluator.username,
        'score': evaluation.score,
        'task_title': evaluation.task.title if evaluation.task else None
    }
    
    return notify(
        evaluated_user,
        'EVALUATION_RECEIVED',
        evaluation,
        payload,
        'IN_APP'
    )
