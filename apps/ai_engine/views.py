"""
Vues pour le module IA/ML
"""
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.contrib.admin.views.decorators import staff_member_required
from django.utils import timezone
from django.db.models import Count, Avg

from apps.tasks.models import Task
from .models import PredictionModel, TaskDelayPrediction, MLTrainingJob, SentimentAnalysis
from .services import DelayPredictionService
from .tasks import train_delay_prediction_model_async


@login_required
@require_http_methods(["GET"])
def task_prediction_api(request, task_id):
    """
    API pour obtenir la prédiction de retard d'une tâche
    """
    try:
        task = get_object_or_404(Task, id=task_id)
        
        # Vérifier les permissions (utilisateur peut voir la tâche)
        # TODO: Implémenter la vérification des permissions
        
        # Obtenir ou créer la prédiction
        prediction = DelayPredictionService.predict_task_delay(task)
        
        if prediction:
            return JsonResponse({
                'success': True,
                'prediction': {
                    'risk_level': prediction.risk_level,
                    'delay_probability': prediction.delay_probability,
                    'confidence_score': prediction.confidence_score,
                    'predicted_completion_date': prediction.predicted_completion_date,
                    'created_at': prediction.created_at.isoformat()
                }
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Impossible de générer une prédiction pour cette tâche'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@staff_member_required
def ml_dashboard(request):
    """
    Dashboard pour la gestion des modèles ML (admin uniquement)
    """
    # Statistiques des modèles
    models = PredictionModel.objects.all()
    active_models = models.filter(is_active=True)
    
    # Jobs d'entraînement récents
    recent_jobs = MLTrainingJob.objects.all()[:10]
    
    # Statistiques des prédictions
    predictions_stats = TaskDelayPrediction.objects.values('risk_level').annotate(
        count=Count('id')
    ).order_by('risk_level')
    
    # Analyses de sentiment récentes
    sentiment_stats = SentimentAnalysis.objects.values('sentiment_label').annotate(
        count=Count('id')
    ).order_by('sentiment_label')
    
    context = {
        'models': models,
        'active_models': active_models,
        'recent_jobs': recent_jobs,
        'predictions_stats': predictions_stats,
        'sentiment_stats': sentiment_stats,
    }
    
    return render(request, 'ai_engine/dashboard.html', context)


@staff_member_required
@require_http_methods(["POST"])
def trigger_model_training(request):
    """
    Déclenche l'entraînement d'un nouveau modèle
    """
    try:
        # Créer un job d'entraînement
        job = MLTrainingJob.objects.create(
            model_type='delay_prediction',
            started_by=request.user,
            training_params={
                'algorithm': 'RandomForest',
                'test_size': 0.2,
                'random_state': 42,
                'manual_trigger': True
            }
        )
        
        # Lancer l'entraînement en asynchrone
        task_result = train_delay_prediction_model_async.delay(job.id)
        
        return JsonResponse({
            'success': True,
            'job_id': job.id,
            'task_id': task_result.id,
            'message': 'Entraînement lancé avec succès'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@staff_member_required
def training_job_status(request, job_id):
    """
    API pour obtenir le statut d'un job d'entraînement
    """
    try:
        job = get_object_or_404(MLTrainingJob, id=job_id)
        
        return JsonResponse({
            'success': True,
            'job': {
                'id': job.id,
                'status': job.status,
                'model_type': job.model_type,
                'started_at': job.started_at.isoformat(),
                'completed_at': job.completed_at.isoformat() if job.completed_at else None,
                'accuracy_score': job.accuracy_score,
                'training_samples': job.training_samples,
                'test_samples': job.test_samples,
                'logs': job.logs,
                'error_message': job.error_message
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)
