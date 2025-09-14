"""
Tests for the tasks system
"""
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone

from apps.tasks.models import Task, Comment
from apps.tasks.forms import TaskForm, CommentForm
from apps.users.models import UserProfile, Team
from apps.tasks.evaluation import Evaluation

User = get_user_model()


class TaskModelTestCase(TestCase):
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
        
        self.team = Team.objects.create(name='Test Team', lead=self.manager)
        
        UserProfile.objects.create(
            user=self.user,
            role='MEMBER',
            team=self.team
        )

    def test_task_creation(self):
        """Test task creation"""
        task = Task.objects.create(
            title='Test Task',
            description='Test description',
            assigned_to=self.user,
            created_by=self.manager,
            status='TODO',
            priority='MEDIUM'
        )
        
        self.assertEqual(task.title, 'Test Task')
        self.assertEqual(task.assigned_to, self.user)
        self.assertEqual(task.created_by, self.manager)
        self.assertEqual(task.status, 'TODO')
        self.assertEqual(task.priority, 'MEDIUM')

    def test_task_str_representation(self):
        """Test task string representation"""
        task = Task.objects.create(
            title='Test Task',
            assigned_to=self.user,
            created_by=self.manager
        )
        
        self.assertEqual(str(task), 'Test Task')

    def test_task_is_overdue(self):
        """Test task overdue detection"""
        # Task with past due date
        past_date = timezone.now() - timezone.timedelta(days=1)
        overdue_task = Task.objects.create(
            title='Overdue Task',
            due_date=past_date,
            assigned_to=self.user,
            created_by=self.manager,
            status='TODO'
        )
        
        self.assertTrue(overdue_task.is_overdue())
        
        # Task with future due date
        future_date = timezone.now() + timezone.timedelta(days=1)
        future_task = Task.objects.create(
            title='Future Task',
            due_date=future_date,
            assigned_to=self.user,
            created_by=self.manager,
            status='TODO'
        )
        
        self.assertFalse(future_task.is_overdue())
        
        # Completed task should not be overdue
        overdue_task.status = 'DONE'
        overdue_task.save()
        self.assertFalse(overdue_task.is_overdue())

    def test_comment_creation(self):
        """Test comment creation"""
        task = Task.objects.create(
            title='Test Task',
            assigned_to=self.user,
            created_by=self.manager
        )
        
        comment = Comment.objects.create(
            task=task,
            author=self.user,
            content='Test comment'
        )
        
        self.assertEqual(comment.task, task)
        self.assertEqual(comment.author, self.user)
        self.assertEqual(comment.content, 'Test comment')


class TaskFormTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='test123'
        )

    def test_task_form_valid_data(self):
        """Test task form with valid data"""
        form_data = {
            'title': 'Test Task',
            'description': 'Test description',
            'assigned_to': self.user.id,
            'priority': 'HIGH',
            'status': 'TODO'
        }
        
        form = TaskForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_task_form_missing_title(self):
        """Test task form with missing title"""
        form_data = {
            'description': 'Test description',
            'assigned_to': self.user.id,
            'priority': 'HIGH',
            'status': 'TODO'
        }
        
        form = TaskForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('title', form.errors)

    def test_comment_form_valid_data(self):
        """Test comment form with valid data"""
        form_data = {
            'content': 'This is a test comment'
        }
        
        form = CommentForm(data=form_data)
        self.assertTrue(form.is_valid())


class TaskViewTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.client = Client()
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
        
        self.team = Team.objects.create(name='Test Team', lead=self.manager)
        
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
        
        self.task = Task.objects.create(
            title='Test Task',
            description='Test description',
            assigned_to=self.user,
            created_by=self.manager,
            status='TODO'
        )

    def test_task_list_view_authenticated(self):
        """Test task list view for authenticated user"""
        self.client.login(username='testuser', password='test123')
        response = self.client.get(reverse('tasks:task_list'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Task')

    def test_task_list_view_unauthenticated(self):
        """Test task list view redirects for unauthenticated user"""
        response = self.client.get(reverse('tasks:task_list'))
        self.assertEqual(response.status_code, 302)  # Redirect to login

    def test_task_detail_view(self):
        """Test task detail view"""
        self.client.login(username='testuser', password='test123')
        response = self.client.get(reverse('tasks:task_detail', kwargs={'pk': self.task.pk}))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Task')
        self.assertContains(response, 'Test description')

    def test_task_create_view_get(self):
        """Test task create view GET request"""
        self.client.login(username='manager', password='test123')
        response = self.client.get(reverse('tasks:task_create'))
        
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'form')

    def test_task_create_view_post(self):
        """Test task create view POST request"""
        self.client.login(username='manager', password='test123')
        
        form_data = {
            'title': 'New Test Task',
            'description': 'New test description',
            'assigned_to': self.user.id,
            'priority': 'HIGH',
            'status': 'TODO'
        }
        
        response = self.client.post(reverse('tasks:task_create'), data=form_data)
        
        # Should redirect after successful creation
        self.assertEqual(response.status_code, 302)
        
        # Check task was created
        new_task = Task.objects.get(title='New Test Task')
        self.assertEqual(new_task.description, 'New test description')
        self.assertEqual(new_task.assigned_to, self.user)


class EvaluationTestCase(TestCase):
    def setUp(self):
        """Set up test data"""
        self.evaluator = User.objects.create_user(
            username='evaluator',
            email='evaluator@example.com',
            password='test123'
        )
        self.evaluated = User.objects.create_user(
            username='evaluated',
            email='evaluated@example.com',
            password='test123'
        )
        
        self.team = Team.objects.create(name='Test Team', lead=self.evaluator)
        
        UserProfile.objects.create(
            user=self.evaluator,
            role='LEAD',
            team=self.team
        )
        UserProfile.objects.create(
            user=self.evaluated,
            role='MEMBER',
            team=self.team
        )
        
        self.task = Task.objects.create(
            title='Test Task',
            assigned_to=self.evaluated,
            created_by=self.evaluator
        )

    def test_evaluation_creation(self):
        """Test evaluation creation"""
        evaluation = Evaluation.objects.create(
            evaluator=self.evaluator,
            evaluated_member=self.evaluated,
            score=8,
            comment='Good work',
            task=self.task
        )
        
        self.assertEqual(evaluation.evaluator, self.evaluator)
        self.assertEqual(evaluation.evaluated_member, self.evaluated)
        self.assertEqual(evaluation.score, 8)
        self.assertEqual(evaluation.comment, 'Good work')
        self.assertEqual(evaluation.task, self.task)

    def test_team_evaluation(self):
        """Test team evaluation"""
        evaluation = Evaluation.objects.create(
            evaluator=self.evaluator,
            evaluated_team=self.team,
            score=9,
            comment='Great team performance'
        )
        
        self.assertEqual(evaluation.evaluator, self.evaluator)
        self.assertEqual(evaluation.evaluated_team, self.team)
        self.assertEqual(evaluation.score, 9)

    def test_evaluation_str_representation(self):
        """Test evaluation string representation"""
        evaluation = Evaluation.objects.create(
            evaluator=self.evaluator,
            evaluated_member=self.evaluated,
            score=7,
            comment='Average work'
        )
        
        expected = f"Evaluation by {self.evaluator.username} for {self.evaluated.username}: 7/10"
        self.assertEqual(str(evaluation), expected)
