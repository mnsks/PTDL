#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings.development')
django.setup()

from apps.tasks.models import Task
from django.contrib.auth.models import User

print("=== VERIFICATION DONNEES ===")
print(f"Total taches: {Task.objects.count()}")

user = User.objects.first()
print(f"Premier utilisateur: {user.username}")

print("=== STATUTS ===")
for code, label in Task.STATUS_CHOICES:
    count = Task.objects.filter(status=code).count()
    print(f"{label} ({code}): {count}")
