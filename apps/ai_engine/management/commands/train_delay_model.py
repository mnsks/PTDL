"""
Commande Django pour entraîner le modèle de prédiction des retards
"""
from django.core.management.base import BaseCommand
from apps.ai_engine.models import MLTrainingJob
from apps.ai_engine.services import DelayPredictionService


class Command(BaseCommand):
    help = 'Entraîne le modèle de prédiction des retards de tâches'

    def add_arguments(self, parser):
        parser.add_argument(
            '--async',
            action='store_true',
            help='Lance l\'entraînement en mode asynchrone avec Celery',
        )

    def handle(self, *args, **options):
        self.stdout.write('Démarrage de l\'entraînement du modèle de prédiction des retards...')
        
        # Créer un job de training
        job = MLTrainingJob.objects.create(
            model_type='delay_prediction',
            training_params={
                'algorithm': 'RandomForest',
                'test_size': 0.2,
                'random_state': 42
            }
        )
        
        if options['async']:
            # TODO: Implémenter avec Celery
            self.stdout.write(
                self.style.WARNING('Mode asynchrone non encore implémenté. Lancement en mode synchrone.')
            )
        
        # Entraînement synchrone
        model = DelayPredictionService.train_delay_prediction_model(job.id)
        
        if model:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Modèle entraîné avec succès ! Précision: {model.accuracy_score:.3f}'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR('Échec de l\'entraînement du modèle')
            )
