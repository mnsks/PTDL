"""
Tests for the audit log system
"""
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse

from apps.audit_log.models import AuditEntry
from apps.audit_log.services import AuditLogger
from apps.tasks.models import Task
from apps.users.models import UserProfile, Team

User = get_user_model()


class AuditLogModelTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        
        self.task = Task.objects.create(
            title='Test Task',
            description='Test description',
            created_by=self.user
        )

    def test_audit_entry_creation(self):
        """Test audit entry creation"""
        content_type = ContentType.objects.get_for_model(self.task)
        
        entry = AuditEntry.objects.create(
            actor=self.user,
            action='CREATE',
            content_type=content_type,
            object_id=self.task.pk,
            message='Task created',
            changes={'title': 'Test Task'}
        )
        
        self.assertEqual(entry.actor, self.user)
        self.assertEqual(entry.action, 'CREATE')
        self.assertEqual(entry.content_object, self.task)
        self.assertEqual(entry.message, 'Task created')
        self.assertEqual(entry.changes['title'], 'Test Task')

    def test_audit_entry_str_representation(self):
        """Test audit entry string representation"""
        content_type = ContentType.objects.get_for_model(self.task)
        
        entry = AuditEntry.objects.create(
            actor=self.user,
            action='UPDATE',
            content_type=content_type,
            object_id=self.task.pk,
            message='Task updated'
        )
        
        expected = f"UPDATE {content_type}:{self.task.pk} by {self.user.pk}"
        self.assertEqual(str(entry), expected)


class AuditLoggerTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        
        self.task = Task.objects.create(
            title='Test Task',
            description='Test description',
            created_by=self.user
        )

    def test_log_create(self):
        """Test logging object creation"""
        entry = AuditLogger.log_create(
            obj=self.task,
            actor=self.user,
            message='Custom create message'
        )
        
        self.assertEqual(entry.action, 'CREATE')
        self.assertEqual(entry.actor, self.user)
        self.assertEqual(entry.content_object, self.task)
        self.assertEqual(entry.message, 'Custom create message')

    def test_log_update(self):
        """Test logging object update"""
        changes = {
            'title': {'old': 'Old Title', 'new': 'New Title'},
            'status': {'old': 'TODO', 'new': 'IN_PROGRESS'}
        }
        
        entry = AuditLogger.log_update(
            obj=self.task,
            actor=self.user,
            changes=changes
        )
        
        self.assertEqual(entry.action, 'UPDATE')
        self.assertEqual(entry.changes, changes)

    def test_log_delete(self):
        """Test logging object deletion"""
        entry = AuditLogger.log_delete(
            obj=self.task,
            actor=self.user,
            message='Task deleted'
        )
        
        self.assertEqual(entry.action, 'DELETE')
        self.assertEqual(entry.message, 'Task deleted')

    def test_log_status_change(self):
        """Test logging status change"""
        entry = AuditLogger.log_status_change(
            obj=self.task,
            old_status='TODO',
            new_status='IN_PROGRESS',
            actor=self.user
        )
        
        self.assertEqual(entry.action, 'STATUS')
        self.assertEqual(entry.changes['status']['old'], 'TODO')
        self.assertEqual(entry.changes['status']['new'], 'IN_PROGRESS')

    def test_log_assignment(self):
        """Test logging assignment changes"""
        old_user = User.objects.create_user(
            username='olduser',
            email='old@example.com',
            password='test123'
        )
        new_user = User.objects.create_user(
            username='newuser',
            email='new@example.com',
            password='test123'
        )
        
        entry = AuditLogger.log_assignment(
            obj=self.task,
            old_assignee=old_user,
            new_assignee=new_user,
            actor=self.user
        )
        
        self.assertEqual(entry.action, 'UPDATE')
        self.assertEqual(entry.changes['assigned_to']['old'], 'olduser')
        self.assertEqual(entry.changes['assigned_to']['new'], 'newuser')

    def test_get_object_history(self):
        """Test getting object history"""
        # Create multiple audit entries
        AuditLogger.log_create(self.task, self.user)
        AuditLogger.log_update(self.task, self.user)
        AuditLogger.log_status_change(self.task, 'TODO', 'DONE', self.user)
        
        history = AuditLogger.get_object_history(self.task)
        
        self.assertEqual(len(history), 3)
        self.assertEqual(history[0].action, 'STATUS')  # Most recent first
        self.assertEqual(history[1].action, 'UPDATE')
        self.assertEqual(history[2].action, 'CREATE')


class AuditLogViewTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        
        # Create admin user
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='test123'
        )
        self.admin_user.is_superuser = True
        self.admin_user.save()
        
        # Create regular user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        
        # Create profiles
        UserProfile.objects.create(
            user=self.admin_user,
            role='ADMIN'
        )
        UserProfile.objects.create(
            user=self.user,
            role='MEMBER'
        )
        
        # Create test task and audit entries
        self.task = Task.objects.create(
            title='Test Task',
            created_by=self.admin_user
        )
        
        AuditLogger.log_create(self.task, self.admin_user)

    def test_audit_list_view_admin(self):
        """Test audit list view for admin user"""
        self.client.login(username='admin', password='test123')
        response = self.client.get(reverse('audit_log:list'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Journal d\'audit')

    def test_audit_list_view_unauthorized(self):
        """Test audit list view for unauthorized user"""
        self.client.login(username='testuser', password='test123')
        response = self.client.get(reverse('audit_log:list'))
        
        self.assertEqual(response.status_code, 404)  # Should be forbidden

    def test_audit_list_view_unauthenticated(self):
        """Test audit list view for unauthenticated user"""
        response = self.client.get(reverse('audit_log:list'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_object_history_view(self):
        """Test object history view"""
        self.client.login(username='admin', password='test123')
        content_type = ContentType.objects.get_for_model(self.task)
        
        response = self.client.get(
            reverse('audit_log:object_history', 
                   kwargs={'content_type_id': content_type.id, 'object_id': self.task.pk})
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Historique')
        self.assertContains(response, 'Test Task')

    def test_audit_list_filtering(self):
        """Test audit list filtering"""
        self.client.login(username='admin', password='test123')
        
        # Test action filter
        response = self.client.get(reverse('audit_log:list'), {'action': 'CREATE'})
        self.assertEqual(response.status_code, 200)
        
        # Test actor filter
        response = self.client.get(reverse('audit_log:list'), {'actor': 'admin'})
        self.assertEqual(response.status_code, 200)
        
        # Test model filter
        response = self.client.get(reverse('audit_log:list'), {'model': 'tasks.task'})
        self.assertEqual(response.status_code, 200)
