from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.notifications.models import Notification

User = get_user_model()


class Command(BaseCommand):
    help = 'Create notifications for admin user'

    def handle(self, *args, **options):
        # Trouver l'utilisateur admin
        try:
            admin_user = User.objects.get(username='admin')
        except User.DoesNotExist:
            # Essayer avec le premier superuser
            admin_user = User.objects.filter(is_superuser=True).first()
            if not admin_user:
                self.stdout.write(self.style.ERROR('Aucun utilisateur admin trouvé'))
                return

        # Créer quelques notifications pour l'admin
        test_notifications = [
            {
                'verb': 'Bienvenue dans le système PTDL !',
                'channel': 'IN_APP',
                'priority': 'NORMAL',
                'payload': {'welcome_message': True}
            },
            {
                'verb': 'Nouvelle fonctionnalité : Notifications manuelles disponibles',
                'channel': 'IN_APP', 
                'priority': 'HIGH',
                'payload': {'feature_announcement': True}
            },
            {
                'verb': 'Rappel : Vérifiez les paramètres de notification',
                'channel': 'IN_APP',
                'priority': 'LOW',
                'payload': {'reminder': True}
            }
        ]

        created_count = 0
        for notif_data in test_notifications:
            notification = Notification.objects.create(
                user=admin_user,
                **notif_data
            )
            created_count += 1
            self.stdout.write(
                self.style.SUCCESS(f'Notification créée pour {admin_user.username}: {notif_data["verb"][:50]}')
            )

        self.stdout.write(
            self.style.SUCCESS(f'Créé {created_count} notifications pour {admin_user.username}')
        )
