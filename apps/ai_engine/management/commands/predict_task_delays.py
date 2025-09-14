"""
Commande Django pour générer des prédictions de retard pour toutes les tâches actives
"""
from django.core.management.base import BaseCommand
from apps.tasks.models import Task
from apps.ai_engine.services import DelayPredictionService


class Command(BaseCommand):
    help = 'Génère des prédictions de retard pour toutes les tâches actives'

    def add_arguments(self, parser):
        parser.add_argument(
            '--task-id',
            type=int,
            help='ID d\'une tâche spécifique à analyser',
        )
        parser.add_argument(
            '--status',
            type=str,
            default='TODO,INPR,BLKD,PEND',
            help='Statuts des tâches à analyser (séparés par des virgules)',
        )

    def handle(self, *args, **options):
        if options['task_id']:
            # Prédiction pour une tâche spécifique
            try:
                task = Task.objects.get(id=options['task_id'])
                self.stdout.write(f'Analyse de la tâche: {task.title}')
                
                prediction = DelayPredictionService.predict_task_delay(task)
                if prediction:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'Prédiction générée: {prediction.risk_level} '
                            f'({prediction.delay_probability:.2%} de risque de retard)'
                        )
                    )
                else:
                    self.stdout.write(
                        self.style.ERROR('Impossible de générer une prédiction')
                    )
            except Task.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Tâche {options["task_id"]} non trouvée')
                )
        else:
            # Prédictions pour toutes les tâches actives
            status_list = options['status'].split(',')
            tasks = Task.objects.filter(status__in=status_list)
            
            self.stdout.write(f'Analyse de {tasks.count()} tâches...')
            
            success_count = 0
            for task in tasks:
                prediction = DelayPredictionService.predict_task_delay(task)
                if prediction:
                    success_count += 1
                    self.stdout.write(
                        f'✓ {task.title}: {prediction.risk_level} '
                        f'({prediction.delay_probability:.2%})'
                    )
                else:
                    self.stdout.write(f'✗ Échec pour: {task.title}')
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Prédictions générées: {success_count}/{tasks.count()}'
                )
            )
