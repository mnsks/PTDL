# Script pour assigner toutes les tâches existantes à l'utilisateur 'Mohamed'
# À placer dans scripts/assign_all_tasks_to_mohamed.py

import os
import sys
import django

def main():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if BASE_DIR not in sys.path:
        sys.path.insert(0, BASE_DIR)
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings')
    django.setup()

    from django.contrib.auth import get_user_model
    from apps.tasks.models import Task

    User = get_user_model()
    try:
        user = User.objects.get(username='Mohamed')
    except User.DoesNotExist:
        print("Utilisateur 'Mohamed' introuvable.")
        return

    tasks = Task.objects.all()
    if not tasks.exists():
        print("Aucune tâche trouvée dans la base.")
        return

    for task in tasks:
        task.assignees.add(user)
        task.save()
        print(f"Tâche '{task.title}' assignée à Mohamed.")
    print("Toutes les tâches ont été assignées à Mohamed.")

if __name__ == "__main__":
    main()
