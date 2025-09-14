"""
Tâches Celery pour le module IA/ML
"""
from celery import shared_task
from django.utils import timezone
import logging

from .services import DelayPredictionService, SentimentAnalysisService
from .models import MLTrainingJob
from apps.tasks.models import Task, Comment

logger = logging.getLogger(__name__)


@shared_task
def train_delay_prediction_model_async(job_id):
    """
    Tâche asynchrone pour entraîner le modèle de prédiction des retards
    """
    try:
        logger.info(f"Démarrage de l'entraînement asynchrone du modèle (job {job_id})")
        model = DelayPredictionService.train_delay_prediction_model(job_id)
        
        if model:
            logger.info(f"Modèle entraîné avec succès: {model.name}")
            return f"Modèle {model.name} entraîné avec précision: {model.accuracy_score:.3f}"
        else:
            logger.error("Échec de l'entraînement du modèle")
            return "Échec de l'entraînement"
            
    except Exception as e:
        logger.error(f"Erreur dans l'entraînement asynchrone: {str(e)}")
        # Mettre à jour le job en cas d'erreur
        try:
            job = MLTrainingJob.objects.get(id=job_id)
            job.status = 'FAILED'
            job.error_message = str(e)
            job.completed_at = timezone.now()
            job.save()
        except MLTrainingJob.DoesNotExist:
            pass
        raise


@shared_task
def predict_all_active_tasks():
    """
    Génère des prédictions pour toutes les tâches actives
    """
    try:
        active_tasks = Task.objects.filter(
            status__in=['TODO', 'INPR', 'BLKD', 'PEND']
        )
        
        success_count = 0
        total_count = active_tasks.count()
        
        logger.info(f"Génération de prédictions pour {total_count} tâches actives")
        
        for task in active_tasks:
            prediction = DelayPredictionService.predict_task_delay(task)
            if prediction:
                success_count += 1
        
        logger.info(f"Prédictions générées: {success_count}/{total_count}")
        return f"Prédictions générées: {success_count}/{total_count}"
        
    except Exception as e:
        logger.error(f"Erreur lors de la génération des prédictions: {str(e)}")
        raise


@shared_task
def analyze_recent_comments_sentiment():
    """
    Analyse le sentiment des commentaires récents
    """
    try:
        # Analyser les commentaires des 24 dernières heures
        from datetime import timedelta
        yesterday = timezone.now() - timedelta(days=1)
        
        recent_comments = Comment.objects.filter(
            created_at__gte=yesterday
        ).exclude(
            # Éviter de re-analyser les commentaires déjà analysés
            sentimentanalysis__isnull=False
        )
        
        analyzed_count = 0
        total_count = recent_comments.count()
        
        logger.info(f"Analyse de sentiment pour {total_count} commentaires récents")
        
        for comment in recent_comments:
            analysis = SentimentAnalysisService.analyze_comment_sentiment(comment)
            if analysis:
                analyzed_count += 1
        
        logger.info(f"Analyses de sentiment générées: {analyzed_count}/{total_count}")
        return f"Analyses de sentiment: {analyzed_count}/{total_count}"
        
    except Exception as e:
        logger.error(f"Erreur lors de l'analyse de sentiment: {str(e)}")
        raise


@shared_task
def periodic_model_retraining():
    """
    Tâche périodique pour ré-entraîner les modèles avec de nouvelles données
    """
    try:
        logger.info("Démarrage du ré-entraînement périodique des modèles")
        
        # Créer un nouveau job d'entraînement
        job = MLTrainingJob.objects.create(
            model_type='delay_prediction',
            training_params={
                'algorithm': 'RandomForest',
                'test_size': 0.2,
                'random_state': 42,
                'periodic_retrain': True
            }
        )
        
        # Lancer l'entraînement
        result = train_delay_prediction_model_async.delay(job.id)
        
        logger.info(f"Ré-entraînement lancé avec le job {job.id}")
        return f"Ré-entraînement lancé: job {job.id}"
        
    except Exception as e:
        logger.error(f"Erreur lors du ré-entraînement périodique: {str(e)}")
        raise
