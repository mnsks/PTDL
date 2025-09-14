# Script Django pour vérifier les assignations de tâches
# À placer dans scripts/check_task_assignments.py

import os
import sys
import django

def main():
    # Ajout du chemin du projet parent à sys.path
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings')
    django.setup()

    from django.contrib.auth import get_user_model
    from apps.tasks.models import Task

    User = get_user_model()
    print("--- Vérification des assignations de tâches ---")
    for user in User.objects.all():
        tasks = Task.objects.filter(assignees=user)
        print(f"Utilisateur : {user.username} ({user.get_full_name()})")
        if tasks.exists():
            for t in tasks:
                print(f"  - Tâche : {t.title} | Statut : {t.get_status_display()} | Échéance : {t.due_date}")
        else:
            print("  Aucune tâche assignée.")
    print("--- Fin ---")

if __name__ == "__main__":
    main()
