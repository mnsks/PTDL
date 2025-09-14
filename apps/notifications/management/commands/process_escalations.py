"""
Command to process task escalations based on overdue tasks and notification delays.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta

from apps.tasks.models import Task
from apps.notifications.models import Notification
from apps.notifications.services import NotificationService
from apps.users.models import UserProfile


class Command(BaseCommand):
    help = "Process task escalations for overdue tasks and delayed notifications"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be escalated without actually doing it',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        now = timezone.now()
        
        escalated_tasks = self._process_overdue_tasks(now, dry_run)
        escalated_notifications = self._process_delayed_notifications(now, dry_run)
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    f"DRY RUN: Would escalate {escalated_tasks} overdue tasks "
                    f"and {escalated_notifications} delayed notifications"
                )
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Escalated {escalated_tasks} overdue tasks "
                    f"and {escalated_notifications} delayed notifications"
                )
            )

    def _process_overdue_tasks(self, now, dry_run=False):
        """Escalate tasks that are overdue and haven't been escalated yet"""
        overdue_threshold = now - timedelta(hours=24)  # Tasks overdue by 24h
        
        overdue_tasks = Task.objects.filter(
            Q(due_date__lt=overdue_threshold) & 
            Q(status__in=['TODO', 'IN_PROGRESS']) &
            ~Q(notifications__verb='escalated_task_assigned')  # Not already escalated
        ).select_related('assigned_to', 'assigned_to__userprofile')
        
        escalated_count = 0
        
        for task in overdue_tasks:
            if not task.assigned_to:
                continue
                
            # Find team lead or manager to escalate to
            escalation_target = self._find_escalation_target(task.assigned_to)
            
            if escalation_target and not dry_run:
                # Create escalation notification
                NotificationService.notify_escalated_task_assigned(
                    task=task,
                    escalated_from=task.assigned_to,
                    escalated_to=escalation_target,
                    reason=f"Tâche en retard de {(now - task.due_date).days} jours"
                )
                escalated_count += 1
                
                self.stdout.write(
                    f"Escalated task '{task.title}' from {task.assigned_to.username} "
                    f"to {escalation_target.username}"
                )
            elif escalation_target:
                escalated_count += 1
                self.stdout.write(
                    f"[DRY RUN] Would escalate task '{task.title}' from {task.assigned_to.username} "
                    f"to {escalation_target.username}"
                )
        
        return escalated_count

    def _process_delayed_notifications(self, now, dry_run=False):
        """Escalate notifications that haven't been read after a delay"""
        delay_threshold = now - timedelta(hours=48)  # Notifications older than 48h
        
        delayed_notifications = Notification.objects.filter(
            created_at__lt=delay_threshold,
            status__in=['QUEUED', 'SENT'],
            verb='task_assigned'
        ).select_related('user', 'user__userprofile')
        
        escalated_count = 0
        
        for notification in delayed_notifications:
            # Find escalation target
            escalation_target = self._find_escalation_target(notification.user)
            
            if escalation_target and notification.content_object:
                task = notification.content_object
                
                if not dry_run:
                    # Create escalation notification
                    NotificationService.notify_escalated_task_assigned(
                        task=task,
                        escalated_from=notification.user,
                        escalated_to=escalation_target,
                        reason="Notification non lue depuis 48h"
                    )
                    
                    # Mark original notification as escalated
                    notification.status = 'ESCALATED'
                    notification.save(update_fields=['status'])
                    
                escalated_count += 1
                
                if dry_run:
                    self.stdout.write(
                        f"[DRY RUN] Would escalate unread notification for task '{task.title}' "
                        f"from {notification.user.username} to {escalation_target.username}"
                    )
                else:
                    self.stdout.write(
                        f"Escalated unread notification for task '{task.title}' "
                        f"from {notification.user.username} to {escalation_target.username}"
                    )
        
        return escalated_count

    def _find_escalation_target(self, user):
        """Find the appropriate person to escalate to (team lead or manager)"""
        try:
            profile = user.userprofile
            
            # If user has a team, escalate to team lead
            if profile.team and profile.team.lead and profile.team.lead != user:
                return profile.team.lead
            
            # Otherwise, escalate to any admin/manager
            admin_profiles = UserProfile.objects.filter(
                role__in=['ADMIN', 'LEAD']
            ).exclude(user=user).first()
            
            return admin_profiles.user if admin_profiles else None
            
        except (UserProfile.DoesNotExist, AttributeError):
            return None
