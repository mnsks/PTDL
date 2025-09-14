# Generated migration for initial groups and permissions setup
from django.db import migrations
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

def create_groups_and_permissions(apps, schema_editor):
    # Define groups and their permissions mapping
    group_permissions = {
        'Admin': ['add_team', 'change_team', 'delete_team', 'view_team',
                  'add_task', 'change_task', 'delete_task', 'view_task',
                  'add_feedback', 'change_feedback', 'delete_feedback', 'view_feedback',
                  'add_skilltag', 'change_skilltag', 'delete_skilltag', 'view_skilltag',
                  'add_notification', 'change_notification', 'delete_notification', 'view_notification',
                  'add_userprofile', 'change_userprofile', 'delete_userprofile', 'view_userprofile',
                  # RH dashboard
                  'view_rhdashboard', 'analyze_workload', 'analyze_sentiment'],
        'Manager': ['add_team', 'change_team', 'view_team', 'add_task', 'change_task', 'delete_task', 'view_task',
                    'add_feedback', 'change_feedback', 'view_feedback',
                    'add_skilltag', 'change_skilltag', 'view_skilltag',
                    'add_notification', 'change_notification', 'view_notification',
                    'add_userprofile', 'change_userprofile', 'view_userprofile'],
        'Chef de projet': ['add_team', 'change_team', 'view_team', 'add_task', 'change_task', 'delete_task', 'view_task',
                           'add_feedback', 'change_feedback', 'view_feedback',
                           'add_skilltag', 'change_skilltag', 'view_skilltag',
                           'add_notification', 'change_notification', 'view_notification',
                           'add_userprofile', 'change_userprofile', 'view_userprofile'],
        'Responsable RH': ['view_team', 'view_task', 'view_feedback', 'view_skilltag', 'view_notification',
                           'view_userprofile', 'view_rhdashboard', 'analyze_workload', 'analyze_sentiment'],
        'Membre': ['view_team', 'add_task', 'change_task', 'view_task', 'add_feedback', 'view_feedback',
                   'add_skilltag', 'view_skilltag', 'add_notification', 'view_notification', 'add_userprofile', 'view_userprofile'],
        'Invité': ['view_team', 'view_task', 'view_skilltag'],
    }
    # Create groups and assign permissions
    for group_name, perms in group_permissions.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        for codename in perms:
            try:
                perm = Permission.objects.get(codename=codename)
                group.permissions.add(perm)
            except Permission.DoesNotExist:
                continue

def remove_groups_and_permissions(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for name in ['Admin', 'Manager', 'Chef de projet', 'Responsable RH', 'Membre', 'Invité']:
        Group.objects.filter(name=name).delete()

class Migration(migrations.Migration):
    dependencies = [
        ('users', '0001_initial'),
        # Ajoutez ici les dépendances à d'autres apps si nécessaire
    ]

    operations = [
        migrations.RunPython(create_groups_and_permissions, remove_groups_and_permissions),
    ]
