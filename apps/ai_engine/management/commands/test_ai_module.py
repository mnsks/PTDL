"""
Commande Django pour tester le module IA/ML complet
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta, date
import random

from apps.tasks.models import Task, Project, Comment
from apps.users.models import UserProfile
from django.db.models import Count
from apps.ai_engine.models import PredictionModel, TaskDelayPrediction, SentimentAnalysis
from apps.ai_engine.services import DelayPredictionService, SentimentAnalysisService

User = get_user_model()


class Command(BaseCommand):
    help = 'Teste toutes les fonctionnalités du module IA/ML'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-test-data',
            action='store_true',
            help='Créer des données de test',
        )
        parser.add_argument(
            '--test-predictions',
            action='store_true',
            help='Tester les prédictions de retard',
        )
        parser.add_argument(
            '--test-sentiment',
            action='store_true',
            help='Tester l\'analyse de sentiment',
        )
        parser.add_argument(
            '--full-test',
            action='store_true',
            help='Exécuter tous les tests',
        )

    def handle(self, *args, **options):
        if options['full_test']:
            options.update({
                'create_test_data': True,
                'test_predictions': True,
                'test_sentiment': True
            })

        if options['create_test_data']:
            self.create_test_data()
        
        if options['test_predictions']:
            self.test_delay_predictions()
        
        if options['test_sentiment']:
            self.test_sentiment_analysis()
        
        self.display_summary()

    def create_test_data(self):
        """Créer des données de test pour les fonctionnalités IA/ML"""
        self.stdout.write('Création de données de test...')
        
        # Créer un utilisateur de test si nécessaire
        user, created = User.objects.get_or_create(
            username='test_ai_user',
            defaults={
                'email': 'test@example.com',
                'first_name': 'Test',
                'last_name': 'AI User'
            }
        )
        
        # Créer un profil utilisateur
        profile, created = UserProfile.objects.get_or_create(
            user=user,
            defaults={
                'role': 'MEMBER',
                'phone': '0123456789'
            }
        )
        
        # Créer un projet de test
        project, created = Project.objects.get_or_create(
            name='Projet Test IA',
            defaults={
                'description': 'Projet pour tester les fonctionnalités IA/ML',
                'start_date': timezone.now().date(),
                'end_date': timezone.now().date() + timedelta(days=30),
                'percent_complete': 25.0,
                'risk_level': 'normal'
            }
        )
        
        # Créer des tâches de test avec différents statuts et caractéristiques
        # Générer plus de tâches terminées pour l'entraînement
        test_tasks_data = []
        
        # Tâches actives
        active_tasks = [
            {
                'title': 'Tâche critique en retard',
                'priority': 'CRIT',
                'status': 'INPR',
                'due_date': timezone.now().date() - timedelta(days=5),
                'estimated_hours': 20,
                'progress_percent': 30,
                'is_blocked': True
            },
            {
                'title': 'Tâche normale à temps',
                'priority': 'MED',
                'status': 'TODO',
                'due_date': timezone.now().date() + timedelta(days=10),
                'estimated_hours': 8,
                'progress_percent': 0,
                'is_blocked': False
            }
        ]
        test_tasks_data.extend(active_tasks)
        
        # Générer 15 tâches terminées pour l'entraînement
        priorities = ['LOW', 'MED', 'HIGH', 'CRIT']
        for i in range(15):
            # Alterner entre tâches en retard et à temps
            is_delayed = i % 2 == 0
            due_offset = random.randint(5, 30)
            completion_offset = random.randint(1, 10)
            
            if is_delayed:
                due_date = timezone.now().date() - timedelta(days=due_offset)
                completed_at = timezone.now() - timedelta(days=due_offset - completion_offset)
            else:
                due_date = timezone.now().date() - timedelta(days=due_offset)
                completed_at = timezone.now() - timedelta(days=due_offset + completion_offset)
            
            task_data = {
                'title': f'Tâche test {i+1} {"(retard)" if is_delayed else "(temps)"}',
                'priority': priorities[i % len(priorities)],
                'status': 'DONE',
                'due_date': due_date,
                'estimated_hours': random.randint(2, 20),
                'progress_percent': 100,
                'is_blocked': False,
                'completed_at': completed_at
            }
            test_tasks_data.append(task_data)
        
        created_tasks = []
        for task_data in test_tasks_data:
            task, created = Task.objects.get_or_create(
                title=task_data['title'],
                defaults={
                    **task_data,
                    'project': project,
                    'description': f'Description pour {task_data["title"]}'
                }
            )
            if created:
                task.assignees.add(user)
                created_tasks.append(task)
        
        # Créer des commentaires de test avec différents sentiments
        test_comments = [
            "Excellent travail ! Cette fonctionnalité est parfaite.",
            "Il y a un problème majeur avec cette tâche, c'est très frustrant.",
            "Le développement avance bien, rien à signaler.",
            "Bug critique trouvé, impossible de continuer.",
            "Super ! Tout fonctionne comme prévu.",
            "Cette tâche est vraiment difficile et prend trop de temps.",
            "Bon travail d'équipe, on est sur la bonne voie.",
            "Erreur bloquante, besoin d'aide urgente."
        ]
        
        for i, comment_text in enumerate(test_comments):
            if created_tasks:
                task = created_tasks[i % len(created_tasks)]
                Comment.objects.get_or_create(
                    task=task,
                    content=comment_text,
                    defaults={
                        'author': user,
                        'created_at': timezone.now() - timedelta(hours=random.randint(1, 48))
                    }
                )
        
        self.stdout.write(self.style.SUCCESS(f'Données de test créées: {len(created_tasks)} tâches, {len(test_comments)} commentaires'))

    def test_delay_predictions(self):
        """Tester les prédictions de retard"""
        self.stdout.write('Test des prédictions de retard...')
        
        # Tester l'entraînement du modèle
        self.stdout.write('  Entraînement du modèle...')
        model = DelayPredictionService.train_delay_prediction_model()
        
        if model:
            self.stdout.write(self.style.SUCCESS(f'  Modèle entraîné: {model.name} (précision: {model.accuracy_score:.3f})'))
        else:
            self.stdout.write(self.style.WARNING('  Pas assez de données pour entraîner le modèle'))
            return
        
        # Tester les prédictions sur les tâches actives
        active_tasks = Task.objects.filter(status__in=['TODO', 'INPR', 'BLKD', 'PEND'])
        predictions_count = 0
        
        for task in active_tasks:
            prediction = DelayPredictionService.predict_task_delay(task)
            if prediction:
                predictions_count += 1
                self.stdout.write(
                    f'  {task.title[:30]}... -> {prediction.risk_level} '
                    f'({prediction.delay_probability:.1%})'
                )
        
        self.stdout.write(self.style.SUCCESS(f'Prédictions générées: {predictions_count}/{active_tasks.count()}'))

    def test_sentiment_analysis(self):
        """Tester l'analyse de sentiment"""
        self.stdout.write('Test de l\'analyse de sentiment...')
        
        # Analyser les commentaires récents
        recent_comments = Comment.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7)
        )
        
        analyzed_count = 0
        sentiment_results = {'POSITIVE': 0, 'NEGATIVE': 0, 'NEUTRAL': 0}
        
        for comment in recent_comments:
            analysis = SentimentAnalysisService.analyze_comment_sentiment(comment)
            if analysis:
                analyzed_count += 1
                sentiment_results[analysis.sentiment_label] += 1
                self.stdout.write(
                    f'  "{comment.content[:40]}..." -> {analysis.sentiment_label} '
                    f'(score: {analysis.sentiment_score:.2f})'
                )
        
        self.stdout.write(self.style.SUCCESS(f'Analyses de sentiment: {analyzed_count} commentaires'))
        for sentiment, count in sentiment_results.items():
            self.stdout.write(f'  {sentiment}: {count} commentaires')

    def display_summary(self):
        """Afficher un résumé des données IA/ML"""
        self.stdout.write('\nRésumé du module IA/ML:')
        
        # Modèles
        models_count = PredictionModel.objects.count()
        active_models_count = PredictionModel.objects.filter(is_active=True).count()
        self.stdout.write(f'  Modèles: {active_models_count}/{models_count} actifs')
        
        # Prédictions
        predictions_count = TaskDelayPrediction.objects.count()
        self.stdout.write(f'  Prédictions de retard: {predictions_count}')
        
        if predictions_count > 0:
            risk_stats = TaskDelayPrediction.objects.values('risk_level').annotate(
                count=Count('id')
            ).order_by('risk_level')
            for stat in risk_stats:
                self.stdout.write(f'    {stat["risk_level"]}: {stat["count"]}')
        
        # Analyses de sentiment
        sentiment_count = SentimentAnalysis.objects.count()
        self.stdout.write(f'  Analyses de sentiment: {sentiment_count}')
        
        if sentiment_count > 0:
            sentiment_stats = SentimentAnalysis.objects.values('sentiment_label').annotate(
                count=Count('id')
            ).order_by('sentiment_label')
            for stat in sentiment_stats:
                self.stdout.write(f'    {stat["sentiment_label"]}: {stat["count"]}')
        
        self.stdout.write(self.style.SUCCESS('\nTests du module IA/ML terminés !'))
