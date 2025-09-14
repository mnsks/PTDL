from django.contrib import admin
from .models import PredictionModel, TaskDelayPrediction, SentimentAnalysis, MLTrainingJob


@admin.register(PredictionModel)
class PredictionModelAdmin(admin.ModelAdmin):
    list_display = ['name', 'version', 'model_type', 'accuracy_score', 'is_active', 'created_at']
    list_filter = ['model_type', 'is_active', 'created_at']
    search_fields = ['name', 'version']
    readonly_fields = ['created_at']


@admin.register(TaskDelayPrediction)
class TaskDelayPredictionAdmin(admin.ModelAdmin):
    list_display = ['task', 'risk_level', 'delay_probability', 'confidence_score', 'created_at']
    list_filter = ['risk_level', 'created_at']
    search_fields = ['task__title']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(SentimentAnalysis)
class SentimentAnalysisAdmin(admin.ModelAdmin):
    list_display = ['content_object', 'sentiment_label', 'sentiment_score', 'confidence_score', 'created_at']
    list_filter = ['sentiment_label', 'created_at']
    readonly_fields = ['created_at']


@admin.register(MLTrainingJob)
class MLTrainingJobAdmin(admin.ModelAdmin):
    list_display = ['model_type', 'status', 'started_by', 'accuracy_score', 'started_at', 'completed_at']
    list_filter = ['model_type', 'status', 'started_at']
    readonly_fields = ['started_at', 'completed_at']
