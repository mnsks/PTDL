"""
Tests for the users system
"""
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse

from apps.users.models import UserProfile, Team, SkillTag, Feedback
from apps.users.forms import UserProfileForm

User = get_user_model()


class UserModelTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123',
            first_name='Test',
            last_name='User'
        )

    def test_user_creation(self):
        """Test user creation"""
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertEqual(self.user.first_name, 'Test')
        self.assertEqual(self.user.last_name, 'User')

    def test_user_full_name(self):
        """Test user full name"""
        self.assertEqual(self.user.get_full_name(), 'Test User')


class TeamModelTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.lead_user = User.objects.create_user(
            username='lead',
            email='lead@example.com',
            password='test123'
        )
        
        self.team = Team.objects.create(
            name='Development Team',
            lead=self.lead_user,
            description='Main development team'
        )

    def test_team_creation(self):
        """Test team creation"""
        self.assertEqual(self.team.name, 'Development Team')
        self.assertEqual(self.team.lead, self.lead_user)
        self.assertEqual(self.team.description, 'Main development team')

    def test_team_str_representation(self):
        """Test team string representation"""
        self.assertEqual(str(self.team), 'Development Team')

    def test_team_member_count(self):
        """Test team member count"""
        # Create team members
        member1 = User.objects.create_user(username='member1', email='m1@test.com', password='test123')
        member2 = User.objects.create_user(username='member2', email='m2@test.com', password='test123')
        
        UserProfile.objects.create(user=member1, team=self.team, role='MEMBER')
        UserProfile.objects.create(user=member2, team=self.team, role='MEMBER')
        
        self.assertEqual(self.team.userprofile_set.count(), 2)


class UserProfileModelTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        
        self.team = Team.objects.create(name='Test Team')
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            role='MEMBER',
            team=self.team,
            phone='123-456-7890',
            bio='Test bio'
        )

    def test_profile_creation(self):
        """Test user profile creation"""
        self.assertEqual(self.profile.user, self.user)
        self.assertEqual(self.profile.role, 'MEMBER')
        self.assertEqual(self.profile.team, self.team)
        self.assertEqual(self.profile.phone, '123-456-7890')
        self.assertEqual(self.profile.bio, 'Test bio')

    def test_profile_str_representation(self):
        """Test profile string representation"""
        expected = f"{self.user.username} - MEMBER"
        self.assertEqual(str(self.profile), expected)

    def test_profile_role_choices(self):
        """Test profile role choices"""
        valid_roles = ['ADMIN', 'LEAD', 'MEMBER']
        
        for role in valid_roles:
            profile = UserProfile.objects.create(
                user=User.objects.create_user(
                    username=f'user_{role.lower()}',
                    email=f'{role.lower()}@test.com',
                    password='test123'
                ),
                role=role
            )
            self.assertEqual(profile.role, role)


class SkillTagModelTestCase(TestCase):
    def test_skill_tag_creation(self):
        """Test skill tag creation"""
        skill = SkillTag.objects.create(
            name='Python',
            category='Programming'
        )
        
        self.assertEqual(skill.name, 'Python')
        self.assertEqual(skill.category, 'Programming')

    def test_skill_tag_str_representation(self):
        """Test skill tag string representation"""
        skill = SkillTag.objects.create(name='Django')
        self.assertEqual(str(skill), 'Django')


class FeedbackModelTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.giver = User.objects.create_user(
            username='giver',
            email='giver@example.com',
            password='test123'
        )
        self.receiver = User.objects.create_user(
            username='receiver',
            email='receiver@example.com',
            password='test123'
        )

    def test_feedback_creation(self):
        """Test feedback creation"""
        feedback = Feedback.objects.create(
            giver=self.giver,
            receiver=self.receiver,
            content='Great work on the project!',
            feedback_type='POSITIVE'
        )
        
        self.assertEqual(feedback.giver, self.giver)
        self.assertEqual(feedback.receiver, self.receiver)
        self.assertEqual(feedback.content, 'Great work on the project!')
        self.assertEqual(feedback.feedback_type, 'POSITIVE')

    def test_feedback_str_representation(self):
        """Test feedback string representation"""
        feedback = Feedback.objects.create(
            giver=self.giver,
            receiver=self.receiver,
            content='Test feedback',
            feedback_type='CONSTRUCTIVE'
        )
        
        expected = f"Feedback from {self.giver.username} to {self.receiver.username}"
        self.assertEqual(str(feedback), expected)


class UserProfileFormTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        self.team = Team.objects.create(name='Test Team')

    def test_profile_form_valid_data(self):
        """Test profile form with valid data"""
        form_data = {
            'role': 'MEMBER',
            'team': self.team.id,
            'phone': '123-456-7890',
            'bio': 'Test bio'
        }
        
        form = UserProfileForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_profile_form_invalid_role(self):
        """Test profile form with invalid role"""
        form_data = {
            'role': 'INVALID_ROLE',
            'team': self.team.id,
            'phone': '123-456-7890',
            'bio': 'Test bio'
        }
        
        form = UserProfileForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)


class UserViewTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )
        
        self.profile = UserProfile.objects.create(
            user=self.user,
            role='MEMBER'
        )

    def test_profile_view_authenticated(self):
        """Test profile view for authenticated user"""
        self.client.login(username='testuser', password='test123')
        response = self.client.get(reverse('profile'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.username)

    def test_profile_view_unauthenticated(self):
        """Test profile view redirects for unauthenticated user"""
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_edit_profile_view_get(self):
        """Test edit profile view GET request"""
        self.client.login(username='testuser', password='test123')
        response = self.client.get(reverse('edit_profile'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')

    def test_edit_profile_view_post(self):
        """Test edit profile view POST request"""
        self.client.login(username='testuser', password='test123')
        
        team = Team.objects.create(name='New Team')
        form_data = {
            'role': 'LEAD',
            'team': team.id,
            'phone': '987-654-3210',
            'bio': 'Updated bio'
        }
        
        response = self.client.post(reverse('edit_profile'), data=form_data)
        
        # Should redirect after successful update
        self.assertEqual(response.status_code, 302)
        
        # Check profile was updated
        updated_profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(updated_profile.role, 'LEAD')
        self.assertEqual(updated_profile.team, team)
        self.assertEqual(updated_profile.phone, '987-654-3210')
        self.assertEqual(updated_profile.bio, 'Updated bio')


class TeamManagementTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.lead_user = User.objects.create_user(
            username='lead',
            email='lead@example.com',
            password='test123'
        )
        
        self.member_user = User.objects.create_user(
            username='member',
            email='member@example.com',
            password='test123'
        )
        
        self.team = Team.objects.create(
            name='Test Team',
            lead=self.lead_user
        )
        
        UserProfile.objects.create(
            user=self.lead_user,
            role='LEAD',
            team=self.team
        )
        
        UserProfile.objects.create(
            user=self.member_user,
            role='MEMBER',
            team=self.team
        )

    def test_team_lead_relationship(self):
        """Test team lead relationship"""
        self.assertEqual(self.team.lead, self.lead_user)
        self.assertEqual(self.lead_user.userprofile.team, self.team)

    def test_team_members(self):
        """Test team members"""
        team_members = UserProfile.objects.filter(team=self.team)
        self.assertEqual(team_members.count(), 2)
        
        member_usernames = [profile.user.username for profile in team_members]
        self.assertIn('lead', member_usernames)
        self.assertIn('member', member_usernames)
