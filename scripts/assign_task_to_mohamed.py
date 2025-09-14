# Script pour assigner une tâche existante à l'utilisateur 'Mohamed'
# À placer dans scripts/assign_task_to_mohamed.py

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

    # Prendre la première tâche existante
    task = Task.objects.first()
    if not task:
        print("Aucune tâche trouvée dans la base.")
        return

    task.assignees.add(user)
    task.save()
    print(f"Tâche '{task.title}' assignée à Mohamed.")

if __name__ == "__main__":
    main()
