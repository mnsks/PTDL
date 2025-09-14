"""
Commande Django pour configurer les tâches périodiques Celery pour l'IA/ML
"""
from django.core.management.base import BaseCommand
from django_celery_beat.models import PeriodicTask, IntervalSchedule


class Command(BaseCommand):
    help = 'Configure les tâches périodiques Celery pour l\'IA/ML'

    def handle(self, *args, **options):
        self.stdout.write('Configuration des tâches périodiques...')
        
        # Créer les intervalles de temps
        daily_schedule, created = IntervalSchedule.objects.get_or_create(
            every=1,
            period=IntervalSchedule.DAYS,
        )
        
        hourly_schedule, created = IntervalSchedule.objects.get_or_create(
            every=1,
            period=IntervalSchedule.HOURS,
        )
        
        weekly_schedule, created = IntervalSchedule.objects.get_or_create(
            every=7,
            period=IntervalSchedule.DAYS,
        )
        
        # Tâche 1: Prédictions quotidiennes
        task1, created = PeriodicTask.objects.get_or_create(
            name='Prédictions quotidiennes des retards',
            defaults={
                'task': 'apps.ai_engine.tasks.predict_all_active_tasks',
                'interval': daily_schedule,
                'enabled': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Tâche de prédictions quotidiennes créée'))
        else:
            self.stdout.write('• Tâche de prédictions quotidiennes déjà existante')
        
        # Tâche 2: Analyse de sentiment des nouveaux commentaires
        task2, created = PeriodicTask.objects.get_or_create(
            name='Analyse sentiment commentaires récents',
            defaults={
                'task': 'apps.ai_engine.tasks.analyze_recent_comments_sentiment',
                'interval': hourly_schedule,
                'enabled': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Tâche d\'analyse de sentiment créée'))
        else:
            self.stdout.write('• Tâche d\'analyse de sentiment déjà existante')
        
        # Tâche 3: Ré-entraînement hebdomadaire des modèles
        task3, created = PeriodicTask.objects.get_or_create(
            name='Ré-entraînement hebdomadaire des modèles',
            defaults={
                'task': 'apps.ai_engine.tasks.periodic_model_retraining',
                'interval': weekly_schedule,
                'enabled': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('Tâche de ré-entraînement hebdomadaire créée'))
        else:
            self.stdout.write('• Tâche de ré-entraînement hebdomadaire déjà existante')
        
        self.stdout.write(
            self.style.SUCCESS('\nConfiguration terminée ! Les tâches périodiques sont actives.')
        )
        self.stdout.write('\nTâches configurées:')
        self.stdout.write('• Prédictions des retards: quotidienne')
        self.stdout.write('• Analyse de sentiment: horaire')
        self.stdout.write('• Ré-entraînement des modèles: hebdomadaire')
        self.stdout.write('\nPour démarrer Celery Beat: celery -A PTDL beat -l info')
        self.stdout.write('Pour démarrer Celery Worker: celery -A PTDL worker -l info')
