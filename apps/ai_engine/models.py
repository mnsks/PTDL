from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

User = get_user_model()


class PredictionModel(models.Model):
    """
    Stocke les métadonnées des modèles ML entraînés
    """
    name = models.CharField(max_length=100, unique=True)
    version = models.CharField(max_length=20)
    model_type = models.CharField(max_length=50)  # 'delay_prediction', 'sentiment_analysis'
    file_path = models.CharField(max_length=500)  # Chemin vers le fichier pickle
    accuracy_score = models.FloatField(null=True, blank=True)
    training_data_count = models.IntegerField(default=0)
    features_used = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['model_type', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.name} v{self.version} ({self.model_type})"


class TaskDelayPrediction(models.Model):
    """
    Stocke les prédictions de retard pour les tâches
    """
    task = models.OneToOneField(
        'tasks.Task', 
        on_delete=models.CASCADE, 
        related_name='delay_prediction'
    )
    model = models.ForeignKey(PredictionModel, on_delete=models.CASCADE)
    delay_probability = models.FloatField()  # Probabilité de retard (0-1)
    risk_level = models.CharField(
        max_length=10,
        choices=[
            ('LOW', 'Faible'),
            ('MEDIUM', 'Moyen'),
            ('HIGH', 'Élevé'),
            ('CRITICAL', 'Critique')
        ]
    )
    predicted_completion_date = models.DateField(null=True, blank=True)
    confidence_score = models.FloatField()  # Score de confiance (0-1)
    features_snapshot = models.JSONField(default=dict)  # Features utilisées pour la prédiction
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['task', 'created_at']),
            models.Index(fields=['risk_level']),
            models.Index(fields=['delay_probability']),
        ]
    
    def __str__(self):
        return f"Prédiction {self.task} - {self.risk_level} ({self.delay_probability:.2%})"


class SentimentAnalysis(models.Model):
    """
    Stocke les analyses de sentiment sur les commentaires
    """
    # Relation générique pour analyser différents types de contenu
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    model = models.ForeignKey(PredictionModel, on_delete=models.CASCADE)
    text_analyzed = models.TextField()
    sentiment_score = models.FloatField()  # Score de sentiment (-1 à 1)
    sentiment_label = models.CharField(
        max_length=10,
        choices=[
            ('NEGATIVE', 'Négatif'),
            ('NEUTRAL', 'Neutre'),
            ('POSITIVE', 'Positif')
        ]
    )
    confidence_score = models.FloatField()  # Confiance de l'analyse (0-1)
    keywords = models.JSONField(default=list)  # Mots-clés extraits
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['content_type', 'object_id']),
            models.Index(fields=['sentiment_label', 'created_at']),
        ]
    
    def __str__(self):
        return f"Sentiment {self.sentiment_label} ({self.sentiment_score:.2f})"


class MLTrainingJob(models.Model):
    """
    Suivi des tâches d'entraînement des modèles ML
    """
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('RUNNING', 'En cours'),
        ('COMPLETED', 'Terminé'),
        ('FAILED', 'Échoué'),
    ]
    
    model_type = models.CharField(max_length=50)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    started_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Paramètres d'entraînement
    training_params = models.JSONField(default=dict)
    
    # Résultats
    accuracy_score = models.FloatField(null=True, blank=True)
    training_samples = models.IntegerField(default=0)
    test_samples = models.IntegerField(default=0)
    
    # Logs et erreurs
    logs = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['model_type', 'status']),
            models.Index(fields=['started_at']),
        ]
    
    def __str__(self):
        return f"Training {self.model_type} - {self.status}"
