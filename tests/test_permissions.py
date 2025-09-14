"""
Tests for the permissions system
"""
from django.test import TestCase
from django.contrib.auth import get_user_model
from apps.users.models import UserProfile, Team
from apps.tasks.models import Task
from utils.permissions import (
    can_view_task, can_manage_task, can_create_task,
    user_can_view_audit_logs, can_evaluate
)

User = get_user_model()


class PermissionsTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        # Create users
        self.admin_user = User.objects.create_user(
            username='admin', email='admin@test.com', password='test123'
        )
        self.lead_user = User.objects.create_user(
            username='lead', email='lead@test.com', password='test123'
        )
        self.member_user = User.objects.create_user(
            username='member', email='member@test.com', password='test123'
        )
        self.other_user = User.objects.create_user(
            username='other', email='other@test.com', password='test123'
        )
        
        # Create team
        self.team = Team.objects.create(
            name='Test Team',
            lead=self.lead_user
        )
        
        # Create profiles
        self.admin_profile = UserProfile.objects.create(
            user=self.admin_user,
            role='ADMIN',
            team=self.team
        )
        self.lead_profile = UserProfile.objects.create(
            user=self.lead_user,
            role='LEAD',
            team=self.team
        )
        self.member_profile = UserProfile.objects.create(
            user=self.member_user,
            role='MEMBER',
            team=self.team
        )
        self.other_profile = UserProfile.objects.create(
            user=self.other_user,
            role='MEMBER'
        )
        
        # Create test task
        self.task = Task.objects.create(
            title='Test Task',
            description='Test description',
            assigned_to=self.member_user,
            created_by=self.lead_user,
            status='TODO'
        )

    def test_admin_permissions(self):
        """Test that admin has full permissions"""
        self.assertTrue(can_view_task(self.admin_user, self.task))
        self.assertTrue(can_manage_task(self.admin_user, self.task))
        self.assertTrue(can_create_task(self.admin_user))
        self.assertTrue(user_can_view_audit_logs(self.admin_user))
        self.assertTrue(can_evaluate(self.admin_user, self.member_user))

    def test_lead_permissions(self):
        """Test team lead permissions"""
        self.assertTrue(can_view_task(self.lead_user, self.task))
        self.assertTrue(can_manage_task(self.lead_user, self.task))
        self.assertTrue(can_create_task(self.lead_user))
        self.assertTrue(user_can_view_audit_logs(self.lead_user))
        self.assertTrue(can_evaluate(self.lead_user, self.member_user))

    def test_member_permissions(self):
        """Test member permissions"""
        # Member can view their own task
        self.assertTrue(can_view_task(self.member_user, self.task))
        # Member cannot manage tasks (depends on implementation)
        self.assertFalse(can_manage_task(self.member_user, self.task))
        # Member can create tasks
        self.assertTrue(can_create_task(self.member_user))
        # Member cannot view audit logs
        self.assertFalse(user_can_view_audit_logs(self.member_user))

    def test_other_user_permissions(self):
        """Test permissions for user not in team"""
        # Other user cannot view task from different team
        self.assertFalse(can_view_task(self.other_user, self.task))
        self.assertFalse(can_manage_task(self.other_user, self.task))
        self.assertFalse(can_evaluate(self.other_user, self.member_user))

    def test_superuser_permissions(self):
        """Test superuser has all permissions"""
        self.admin_user.is_superuser = True
        self.admin_user.save()
        
        self.assertTrue(can_view_task(self.admin_user, self.task))
        self.assertTrue(can_manage_task(self.admin_user, self.task))
        self.assertTrue(can_create_task(self.admin_user))
        self.assertTrue(user_can_view_audit_logs(self.admin_user))
        self.assertTrue(can_evaluate(self.admin_user, self.member_user))

    def test_evaluation_permissions(self):
        """Test evaluation permissions within team"""
        # Lead can evaluate team members
        self.assertTrue(can_evaluate(self.lead_user, self.member_user))
        
        # Members can evaluate peers in same team
        member2 = User.objects.create_user(
            username='member2', email='member2@test.com', password='test123'
        )
        UserProfile.objects.create(
            user=member2,
            role='MEMBER',
            team=self.team
        )
        self.assertTrue(can_evaluate(self.member_user, member2))
        
        # Cannot evaluate users from different teams
        self.assertFalse(can_evaluate(self.member_user, self.other_user))
