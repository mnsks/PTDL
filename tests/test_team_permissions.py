"""
Tests d'accès aux vues de gestion d'équipe selon le rôle utilisateur
"""
from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from apps.users.models import UserProfile, Team

User = get_user_model()

class TeamPermissionsViewTestCase(TestCase):
    def setUp(self):
        self.client = Client()
        # Création des utilisateurs
        self.admin = User.objects.create_user(username='admin', password='test123')
        self.lead = User.objects.create_user(username='lead', password='test123')
        self.member = User.objects.create_user(username='member', password='test123')
        self.other = User.objects.create_user(username='other', password='test123')
        # Création équipe
        self.team = Team.objects.create(name='Test Team', lead=self.lead)
        # Profils
        UserProfile.objects.create(user=self.admin, role='ADMIN', team=self.team)
        UserProfile.objects.create(user=self.lead, role='LEAD', team=self.team)
        UserProfile.objects.create(user=self.member, role='MEMBER', team=self.team)
        UserProfile.objects.create(user=self.other, role='MEMBER')
        self.admin.refresh_from_db()
        self.lead.refresh_from_db()
        self.member.refresh_from_db()
        self.other.refresh_from_db()

    def test_admin_access_all_team_views(self):
        self.client.login(username='admin', password='test123')
        # Accès à l'édition des membres
        resp = self.client.get(reverse('users:team_members_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 200)
        # Accès à la modification équipe
        resp = self.client.get(reverse('users:team_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 200)

    def test_lead_access_own_team_views(self):
        self.client.login(username='lead', password='test123')
        resp = self.client.get(reverse('users:team_members_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 200)
        resp = self.client.get(reverse('users:team_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 200)

    def test_lead_cannot_access_other_team(self):
        # Nouvelle équipe, autre lead
        other_lead = User.objects.create_user(username='lead2', password='test123')
        other_team = Team.objects.create(name='Other Team', lead=other_lead)
        UserProfile.objects.create(user=other_lead, role='LEAD', team=other_team)
        self.client.login(username='lead', password='test123')
        resp = self.client.get(reverse('users:team_members_edit', args=[other_team.pk]))
        self.assertEqual(resp.status_code, 403)
        resp = self.client.get(reverse('users:team_edit', args=[other_team.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_member_no_access_team_views(self):
        self.client.login(username='member', password='test123')
        resp = self.client.get(reverse('users:team_members_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 403)
        resp = self.client.get(reverse('users:team_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 403)

    def test_anonymous_no_access_team_views(self):
        resp = self.client.get(reverse('users:team_members_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 302)  # Redirection login
        resp = self.client.get(reverse('users:team_edit', args=[self.team.pk]))
        self.assertEqual(resp.status_code, 302)
