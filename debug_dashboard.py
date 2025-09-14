#!/usr/bin/env python
"""
Script de debug pour le dashboard
"""
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings.development')
django.setup()

from django.contrib.auth.models import User
from apps.tasks.models import Task
from utils.permissions import can_view_task
from django.utils import timezone

def debug_dashboard():
    print("=== DEBUG DASHBOARD ===")
    
    # Vérifier les utilisateurs
    users = User.objects.all()
    print(f"Utilisateurs: {users.count()}")
    for user in users:
        print(f"- {user.username} (superuser: {user.is_superuser})")
    
    # Vérifier les tâches
    tasks = Task.objects.all()
    print(f"\nTâches totales: {tasks.count()}")
    
    # Tester avec le premier utilisateur
    if users.exists():
        user = users.first()
        print(f"\nTest avec utilisateur: {user.username}")
        
        # Simuler la logique du dashboard_view
        tasks_query = Task.objects.select_related('project').prefetch_related('assignees').all()
        print(f"Tâches dans la requête: {tasks_query.count()}")
        
        if not user.is_superuser:
            accessible_tasks = []
            for task in tasks_query:
                if can_view_task(user, task):
                    accessible_tasks.append(task.id)
            tasks_query = tasks_query.filter(id__in=accessible_tasks)
            print(f"Tâches accessibles (non-superuser): {tasks_query.count()}")
        else:
            print("Utilisateur superuser - toutes les tâches accessibles")
        
        # Statistiques par statut
        print("\nStatistiques par statut:")
        for code, label in Task.STATUS_CHOICES:
            count = tasks_query.filter(status=code).count()
            print(f"- {label} ({code}): {count}")
        
        # Données pour le graphique
        status_data = {}
        for code, label in Task.STATUS_CHOICES:
            count = tasks_query.filter(status=code).count()
            if count > 0:
                status_data[label] = count
        
        print(f"\nDonnées graphique: {status_data}")
        
        # Stats générales
        now = timezone.now().date()
        stats = {
            'total': tasks_query.count(),
            'done': tasks_query.filter(status='DONE').count(),
            'in_progress': tasks_query.filter(status='INPR').count(),
            'late': tasks_query.filter(status__in=['INPR', 'TODO'], due_date__lt=now).count(),
        }
        print(f"\nStats générales: {stats}")

if __name__ == '__main__':
    debug_dashboard()
