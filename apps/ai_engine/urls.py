"""
URLs pour le module IA/ML
"""
from django.urls import path
from . import views

app_name = 'ai_engine'

urlpatterns = [
    # API de prédiction
    path('api/task/<int:task_id>/prediction/', views.task_prediction_api, name='task_prediction_api'),
    
    # Dashboard ML (admin)
    path('dashboard/', views.ml_dashboard, name='ml_dashboard'),
    
    # Gestion des modèles
    path('train/', views.trigger_model_training, name='trigger_training'),
    path('job/<int:job_id>/status/', views.training_job_status, name='job_status'),
]
