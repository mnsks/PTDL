"""
Tests for the notifications system
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

from apps.notifications.models import Notification, NotificationPreference, DeliveryLog
from apps.notifications.services import NotificationService
from apps.users.models import UserProfile, Team
from apps.tasks.models import Task

User = get_user_model()


class NotificationServiceTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser', 
            email='test@example.com', 
            password='test123'
        )
        self.manager = User.objects.create_user(
            username='manager',
            email='manager@example.com',
            password='test123'
        )
        
        # Create team
        self.team = Team.objects.create(name='Test Team', lead=self.manager)
        
        # Create profiles
        UserProfile.objects.create(
            user=self.user,
            role='MEMBER',
            team=self.team
        )
        UserProfile.objects.create(
            user=self.manager,
            role='LEAD',
            team=self.team
        )
        
        # Create test task
        self.task = Task.objects.create(
            title='Test Task',
            description='Test description',
            assigned_to=self.user,
            created_by=self.manager,
            status='TODO'
        )

    def test_create_notification(self):
        """Test basic notification creation"""
        notification = NotificationService.create_notification(
            user=self.user,
            verb='task_assigned',
            content_object=self.task,
            channel='IN_APP'
        )
        
        self.assertIsNotNone(notification)
        self.assertEqual(notification.user, self.user)
        self.assertEqual(notification.verb, 'task_assigned')
        self.assertEqual(notification.content_object, self.task)
        self.assertEqual(notification.channel, 'IN_APP')
        self.assertEqual(notification.status, 'QUEUED')

    def test_notification_preferences(self):
        """Test notification preferences are respected"""
        # Create preference to disable email notifications
        NotificationPreference.objects.create(
            user=self.user,
            event_type='task_assigned',
            email_enabled=False,
            in_app_enabled=True
        )
        
        # Should only create in-app notification
        notifications = NotificationService.notify_task_assigned(
            task=self.task,
            assigned_by=self.manager
        )
        
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].channel, 'IN_APP')

    def test_escalation_notification(self):
        """Test escalation notification creation"""
        notification = NotificationService.notify_escalated_task_assigned(
            task=self.task,
            escalated_from=self.user,
            escalated_to=self.manager,
            reason="Task overdue"
        )
        
        self.assertIsNotNone(notification)
        self.assertEqual(notification.user, self.manager)
        self.assertEqual(notification.verb, 'escalated_task_assigned')
        self.assertIn('escalated_from', notification.payload)
        self.assertIn('escalation_reason', notification.payload)

    def test_notification_scheduling(self):
        """Test notification scheduling"""
        future_time = timezone.now() + timedelta(hours=1)
        
        notification = NotificationService.create_notification(
            user=self.user,
            verb='task_assigned',
            content_object=self.task,
            channel='EMAIL',
            scheduled_at=future_time
        )
        
        self.assertEqual(notification.scheduled_at, future_time)
        self.assertEqual(notification.status, 'QUEUED')

    def test_delivery_log_creation(self):
        """Test delivery log is created"""
        notification = NotificationService.create_notification(
            user=self.user,
            verb='task_assigned',
            content_object=self.task,
            channel='EMAIL'
        )
        
        # Simulate delivery
        notification.status = 'SENT'
        notification.sent_at = timezone.now()
        notification.save()
        
        DeliveryLog.objects.create(
            notification=notification,
            channel='EMAIL',
            status='SENT',
            attempts=1
        )
        
        log = DeliveryLog.objects.get(notification=notification)
        self.assertEqual(log.status, 'SENT')
        self.assertEqual(log.attempts, 1)


class NotificationModelTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )

    def test_notification_str_representation(self):
        """Test notification string representation"""
        notification = Notification.objects.create(
            user=self.user,
            verb='task_assigned',
            channel='IN_APP',
            status='QUEUED'
        )
        
        expected = f"task_assigned for {self.user.username} (IN_APP)"
        self.assertEqual(str(notification), expected)

    def test_notification_is_unread(self):
        """Test notification read status"""
        notification = Notification.objects.create(
            user=self.user,
            verb='task_assigned',
            channel='IN_APP',
            status='SENT'
        )
        
        self.assertTrue(notification.is_unread())
        
        notification.status = 'READ'
        notification.save()
        
        self.assertFalse(notification.is_unread())

    def test_notification_preference_defaults(self):
        """Test notification preference defaults"""
        pref = NotificationPreference.objects.create(
            user=self.user,
            event_type='task_assigned'
        )
        
        self.assertTrue(pref.email_enabled)
        self.assertTrue(pref.in_app_enabled)
