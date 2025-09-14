from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.notifications.models import Notification
from apps.notifications.services import notify

User = get_user_model()


class Command(BaseCommand):
    help = 'Test manual notifications functionality'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-users',
            action='store_true',
            help='Create test users if they don\'t exist',
        )
        parser.add_argument(
            '--send-test',
            action='store_true',
            help='Send test notifications between users',
        )

    def handle(self, *args, **options):
        if options['create_users']:
            self.create_test_users()
        
        if options['send_test']:
            self.send_test_notifications()
        
        self.display_notifications_summary()

    def create_test_users(self):
        """Create test users for notification testing"""
        test_users = [
            {'username': 'alice', 'email': 'alice@test.com', 'first_name': 'Alice', 'last_name': 'Martin'},
            {'username': 'bob', 'email': 'bob@test.com', 'first_name': 'Bob', 'last_name': 'Dupont'},
            {'username': 'charlie', 'email': 'charlie@test.com', 'first_name': 'Charlie', 'last_name': 'Bernard'},
        ]
        
        created_count = 0
        for user_data in test_users:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={
                    'email': user_data['email'],
                    'first_name': user_data['first_name'],
                    'last_name': user_data['last_name'],
                    'is_active': True,
                }
            )
            if created:
                user.set_password('testpass123')
                user.save()
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created user: {user.username} ({user.get_full_name()})')
                )
        
        if created_count == 0:
            self.stdout.write(self.style.WARNING('All test users already exist'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Created {created_count} test users'))

    def send_test_notifications(self):
        """Send test manual notifications"""
        users = list(User.objects.filter(username__in=['alice', 'bob', 'charlie']))
        
        if len(users) < 2:
            self.stdout.write(
                self.style.ERROR('Need at least 2 test users. Run with --create-users first.')
            )
            return
        
        test_messages = [
            {
                'sender': users[0],
                'recipient': users[1],
                'message': 'Bonjour ! Pouvez-vous vérifier le rapport de cette semaine ?',
                'channel': 'IN_APP',
                'priority': 'NORMAL'
            },
            {
                'sender': users[1],
                'recipient': users[0],
                'message': 'Réunion d\'équipe reportée à 15h aujourd\'hui',
                'channel': 'IN_APP',
                'priority': 'HIGH'
            },
            {
                'sender': users[0],
                'recipient': users[2] if len(users) > 2 else users[1],
                'message': 'N\'oubliez pas de soumettre vos heures avant vendredi',
                'channel': 'EMAIL',
                'priority': 'LOW'
            },
        ]
        
        created_count = 0
        for msg_data in test_messages:
            if len(users) > 2 or msg_data['recipient'] != msg_data['sender']:
                notification = Notification.objects.create(
                    user=msg_data['recipient'],
                    verb=msg_data['message'],
                    channel=msg_data['channel'],
                    priority=msg_data['priority'],
                    payload={
                        'sender_id': msg_data['sender'].id,
                        'sender_username': msg_data['sender'].username,
                        'sender_full_name': msg_data['sender'].get_full_name(),
                        'manual_notification': True
                    }
                )
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Created notification: {msg_data["sender"].username} -> '
                        f'{msg_data["recipient"].username} ({msg_data["priority"]})'
                    )
                )
        
        self.stdout.write(self.style.SUCCESS(f'Created {created_count} test notifications'))

    def display_notifications_summary(self):
        """Display summary of notifications in the system"""
        total_notifications = Notification.objects.count()
        manual_notifications = Notification.objects.filter(
            payload__manual_notification=True
        ).count()
        
        self.stdout.write('\n' + '='*50)
        self.stdout.write(self.style.SUCCESS('NOTIFICATIONS SUMMARY'))
        self.stdout.write('='*50)
        self.stdout.write(f'Total notifications: {total_notifications}')
        self.stdout.write(f'Manual notifications: {manual_notifications}')
        self.stdout.write(f'Automatic notifications: {total_notifications - manual_notifications}')
        
        # Recent manual notifications
        recent_manual = Notification.objects.filter(
            payload__manual_notification=True
        ).order_by('-created_at')[:5]
        
        if recent_manual:
            self.stdout.write('\nRecent manual notifications:')
            for notif in recent_manual:
                sender_name = notif.payload.get('sender_full_name', 'Unknown')
                self.stdout.write(
                    f'  • {sender_name} -> {notif.user.get_full_name() or notif.user.username}: '
                    f'{notif.verb[:50]}{"..." if len(notif.verb) > 50 else ""}'
                )
        
        self.stdout.write('='*50)
