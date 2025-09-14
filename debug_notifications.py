#!/usr/bin/env python
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'PTDL.settings')
django.setup()

from apps.notifications.models import Notification
from django.contrib.auth import get_user_model

User = get_user_model()

print("=== DIAGNOSTIC NOTIFICATIONS ===")
print(f"Total notifications: {Notification.objects.count()}")
print(f"Total users: {User.objects.count()}")

print("\n=== USERS ET LEURS NOTIFICATIONS ===")
for user in User.objects.all():
    notif_count = Notification.objects.filter(user=user).count()
    print(f"User: {user.username} ({user.get_full_name()}) - {notif_count} notifications")
    
    # Afficher les 3 dernières notifications de cet utilisateur
    recent_notifs = Notification.objects.filter(user=user).order_by('-created_at')[:3]
    for notif in recent_notifs:
        print(f"  - {notif.verb[:50]} (Status: {notif.status}, Channel: {notif.channel})")

print("\n=== TOUTES LES NOTIFICATIONS ===")
all_notifs = Notification.objects.all().order_by('-created_at')[:10]
for notif in all_notifs:
    print(f"ID: {notif.id} | User: {notif.user.username} | Message: {notif.verb[:50]} | Status: {notif.status}")
