from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.http import HttpResponseRedirect
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta

from .models import (
    TeamPerformanceMetrics, WorkloadAnalysis, PerformanceTrend,
    BurnoutRiskAssessment, TeamOptimizationRecommendation, HRDashboardSettings
)
from .services import HRDashboardService, TeamMetricsService, BurnoutAnalysisService


@admin.register(TeamPerformanceMetrics)
class TeamPerformanceMetricsAdmin(admin.ModelAdmin):
    list_display = [
        'team_hash_short', 'team_size', 'productivity_score', 'efficiency_score',
        'tasks_completed', 'burnout_risk_score', 'period_display', 'calculation_date'
    ]
    list_filter = [
        'period_start', 'period_end', 'team_size',
        'calculation_date'
    ]
    search_fields = ['team_hash']
    readonly_fields = [
        'team_hash', 'calculation_date', 'period_display',
        'workload_balance_display', 'performance_summary'
    ]
    ordering = ['-calculation_date', 'team_hash']
    
    fieldsets = (
        ('Identification', {
            'fields': ('team_hash', 'team_size', 'period_display', 'calculation_date')
        }),
        ('Scores de Performance', {
            'fields': (
                'productivity_score', 'efficiency_score', 'workload_distribution_score',
                'burnout_risk_score', 'performance_summary'
            )
        }),
        ('Métriques Tâches', {
            'fields': (
                'tasks_completed', 'tasks_in_progress', 'tasks_overdue',
                'avg_completion_time', 'task_complexity_avg'
            )
        }),
        ('Charge de Travail', {
            'fields': (
                'avg_hours_per_member', 'workload_variance',
                'overtime_percentage', 'workload_balance_display'
            )
        }),
        ('Période et Notes', {
            'fields': ('period_start', 'period_end', 'notes')
        })
    )
    
    actions = ['recalculate_metrics', 'generate_recommendations']
    
    def team_hash_short(self, obj):
        return obj.team_hash[:8] if obj.team_hash else 'N/A'
    team_hash_short.short_description = 'Équipe ID'
    
    def period_display(self, obj):
        if obj.period_start and obj.period_end:
            return f"{obj.period_start.strftime('%d/%m/%Y')} - {obj.period_end.strftime('%d/%m/%Y')}"
        return 'N/A'
    period_display.short_description = 'Période'
    
    def workload_balance_display(self, obj):
        if obj.workload_distribution_score:
            if obj.workload_distribution_score >= 80:
                color = 'green'
                status = 'Équilibré'
            elif obj.workload_distribution_score >= 60:
                color = 'orange'
                status = 'Acceptable'
            else:
                color = 'red'
                status = 'Déséquilibré'
            return format_html(
                '<span style="color: {};">{} ({}%)</span>',
                color, status, obj.workload_distribution_score
            )
        return 'N/A'
    workload_balance_display.short_description = 'Équilibre Charge'
    
    def performance_summary(self, obj):
        summary = []
        if obj.productivity_score >= 80:
            summary.append('🟢 Productivité excellente')
        elif obj.productivity_score >= 60:
            summary.append('🟡 Productivité correcte')
        else:
            summary.append('🔴 Productivité faible')
            
        if obj.burnout_risk_score and obj.burnout_risk_score > 70:
            summary.append('⚠️ Risque burnout élevé')
        elif obj.burnout_risk_score and obj.burnout_risk_score > 50:
            summary.append('🟡 Risque burnout modéré')
        else:
            summary.append('🟢 Risque burnout faible')
            
        return ' | '.join(summary)
    performance_summary.short_description = 'Résumé Performance'
    
    def recalculate_metrics(self, request, queryset):
        count = 0
        for metric in queryset:
            try:
                # Recalculer les métriques via le service
                updated_data = TeamMetricsService.calculate_team_metrics(
                    metric.team_hash, 
                    metric.period_start, 
                    metric.period_end
                )
                
                # Mettre à jour l'objet
                for key, value in updated_data.items():
                    if hasattr(metric, key):
                        setattr(metric, key, value)
                
                metric.save()
                count += 1
            except Exception as e:
                messages.error(request, f"Erreur recalcul équipe {metric.team_hash[:8]}: {str(e)}")
        
        if count > 0:
            messages.success(request, f"{count} métriques recalculées avec succès")
    
    recalculate_metrics.short_description = "Recalculer les métriques sélectionnées"
    
    def generate_recommendations(self, request, queryset):
        count = 0
        for metric in queryset:
            try:
                # Générer des recommandations
                recommendations = TeamMetricsService.generate_team_recommendations(metric)
                
                # Créer les objets recommandation
                for rec_data in recommendations:
                    TeamOptimizationRecommendation.objects.create(
                        team_hash=metric.team_hash,
                        **rec_data
                    )
                count += len(recommendations)
            except Exception as e:
                messages.error(request, f"Erreur génération recommandations {metric.team_hash[:8]}: {str(e)}")
        
        if count > 0:
            messages.success(request, f"{count} recommandations générées")
    
    generate_recommendations.short_description = "Générer des recommandations"


@admin.register(WorkloadAnalysis)
class WorkloadAnalysisAdmin(admin.ModelAdmin):
    list_display = [
        'user_hash_short', 'analysis_date', 'avg_daily_hours',
        'current_task_count', 'burnout_risk_level', 'workload_adjustment_needed'
    ]
    list_filter = [
        'analysis_date', 'burnout_risk_level', 'workload_adjustment_needed'
    ]
    search_fields = ['user_hash', 'recommended_actions']
    readonly_fields = ['user_hash', 'workload_summary']
    ordering = ['-analysis_date']
    
    fieldsets = (
        ('Identification', {
            'fields': ('user_hash', 'team_hash', 'analysis_date')
        }),
        ('Charge de Travail', {
            'fields': (
                'current_task_count', 'avg_daily_hours', 'peak_hours_ratio',
                'workload_adjustment_needed'
            )
        }),
        ('Indicateurs Stress', {
            'fields': (
                'overdue_tasks_ratio', 'context_switching_score', 'urgency_pressure_score'
            )
        }),
        ('Risques', {
            'fields': (
                'burnout_risk_level', 'performance_decline_risk', 'workload_summary'
            )
        }),
        ('Recommandations', {
            'fields': ('recommended_actions', 'trend_last_30_days')
        })
    )
    
    def user_hash_short(self, obj):
        return obj.user_hash[:8] if obj.user_hash else 'N/A'
    user_hash_short.short_description = 'Utilisateur ID'
    
    def stress_level_display(self, obj):
        # Calculate stress level from available metrics
        stress_score = (obj.overdue_tasks_ratio + obj.context_switching_score + obj.urgency_pressure_score) / 3
        if stress_score >= 80:
            return format_html('<span style="color: red;">🔴 Critique ({}%)</span>', round(stress_score, 1))
        elif stress_score >= 60:
            return format_html('<span style="color: orange;">🟡 Élevé ({}%)</span>', round(stress_score, 1))
        elif stress_score >= 40:
            return format_html('<span style="color: blue;">🔵 Modéré ({}%)</span>', round(stress_score, 1))
        else:
            return format_html('<span style="color: green;">🟢 Faible ({}%)</span>', round(stress_score, 1))
    stress_level_display.short_description = 'Niveau Stress'
    
    def workload_summary(self, obj):
        summary = []
        
        if obj.avg_daily_hours > 9:
            summary.append('⚠️ Surcharge horaire')
        
        if obj.overdue_tasks_ratio > 0.3:
            summary.append('🔴 Retards multiples')
        
        if obj.urgency_pressure_score > 70:
            summary.append('🟡 Pression élevée')
        
        if obj.workload_adjustment_needed:
            summary.append('🔧 Ajustement requis')
        
        return ' | '.join(summary) if summary else '✅ Situation normale'
    workload_summary.short_description = 'Résumé Situation'


@admin.register(BurnoutRiskAssessment)
class BurnoutRiskAssessmentAdmin(admin.ModelAdmin):
    list_display = [
        'user_hash_short', 'assessment_date', 'risk_level',
        'overall_risk_score', 'workload_score', 'intervention_recommended'
    ]
    list_filter = [
        'assessment_date', 'risk_level', 'intervention_recommended'
    ]
    search_fields = ['user_hash', 'intervention_notes']
    readonly_fields = ['user_hash', 'risk_summary', 'factor_analysis']
    ordering = ['-assessment_date']
    
    fieldsets = (
        ('Identification', {
            'fields': ('user_hash', 'assessment_date')
        }),
        ('Scores de Risque', {
            'fields': (
                'overall_risk_score', 'risk_level', 'risk_summary'
            )
        }),
        ('Facteurs Détaillés', {
            'fields': (
                'workload_score', 'time_pressure_score', 'role_clarity_score',
                'autonomy_score', 'social_support_score', 'work_life_balance_score',
                'factor_analysis'
            )
        }),
        ('Intervention', {
            'fields': ('intervention_recommended', 'intervention_notes')
        })
    )
    
    def user_hash_short(self, obj):
        return obj.user_hash[:8] if obj.user_hash else 'N/A'
    user_hash_short.short_description = 'Utilisateur ID'
    
    def risk_summary(self, obj):
        level_colors = {
            'low': 'green',
            'moderate': 'blue', 
            'high': 'orange',
            'severe': 'red'
        }
        color = level_colors.get(obj.risk_level, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{} ({}%)</span>',
            color, obj.get_risk_level_display(), obj.overall_risk_score
        )
    risk_summary.short_description = 'Résumé Risque'
    
    def factor_analysis(self, obj):
        factors = [
            ('Charge travail', obj.workload_score),
            ('Pression temps', obj.time_pressure_score),
            ('Clarté rôle', obj.role_clarity_score),
            ('Autonomie', obj.autonomy_score),
            ('Support social', obj.social_support_score),
            ('Équilibre vie', obj.work_life_balance_score)
        ]
        
        analysis = []
        for name, score in factors:
            if score and score > 70:
                analysis.append(f'🔴 {name}: {score}%')
            elif score and score > 50:
                analysis.append(f'🟡 {name}: {score}%')
            elif score:
                analysis.append(f'🟢 {name}: {score}%')
        
        return ' | '.join(analysis) if analysis else 'Aucune donnée'
    factor_analysis.short_description = 'Analyse Facteurs'


@admin.register(TeamOptimizationRecommendation)
class TeamOptimizationRecommendationAdmin(admin.ModelAdmin):
    list_display = [
        'team_hash_short', 'recommendation_type', 'title', 'priority_level',
        'status', 'expected_impact_score', 'recommendation_date'
    ]
    list_filter = [
        'recommendation_type', 'priority_level', 'status',
        'recommendation_date', 'implementation_date'
    ]
    search_fields = ['team_hash', 'title', 'description']
    readonly_fields = ['team_hash', 'impact_summary']
    ordering = ['-recommendation_date', '-priority_level', '-expected_impact_score']
    
    fieldsets = (
        ('Identification', {
            'fields': ('team_hash', 'recommendation_type', 'recommendation_date')
        }),
        ('Recommandation', {
            'fields': ('title', 'description', 'priority_level', 'status')
        }),
        ('Impact et Effort', {
            'fields': (
                'expected_impact_score', 'implementation_effort', 'impact_summary'
            )
        }),
        ('Métriques Cibles', {
            'fields': ('target_metrics', 'success_criteria')
        }),
        ('Suivi', {
            'fields': ('implementation_date', 'completion_date', 'actual_impact_score')
        })
    )
    
    actions = ['mark_implemented', 'mark_completed', 'archive_recommendations']
    
    def team_hash_short(self, obj):
        return obj.team_hash[:8] if obj.team_hash else 'N/A'
    team_hash_short.short_description = 'Équipe ID'
    
    def impact_summary(self, obj):
        impact_text = f"Impact attendu: {obj.expected_impact_score}%"
        effort_text = f"Effort: {obj.get_implementation_effort_display()}"
        
        if obj.actual_impact_score:
            actual_text = f"Impact réel: {obj.actual_impact_score}%"
            return f"{impact_text} | {effort_text} | {actual_text}"
        
        return f"{impact_text} | {effort_text}"
    impact_summary.short_description = 'Résumé Impact'
    
    def mark_implemented(self, request, queryset):
        count = queryset.filter(status='pending').update(
            status='implemented',
            implementation_date=timezone.now().date()
        )
        messages.success(request, f"{count} recommandations marquées comme implémentées")
    mark_implemented.short_description = "Marquer comme implémentées"
    
    def mark_completed(self, request, queryset):
        count = queryset.filter(status='implemented').update(
            status='completed',
            completion_date=timezone.now().date()
        )
        messages.success(request, f"{count} recommandations marquées comme terminées")
    mark_completed.short_description = "Marquer comme terminées"
    
    def archive_recommendations(self, request, queryset):
        count = queryset.update(status='archived')
        messages.success(request, f"{count} recommandations archivées")
    archive_recommendations.short_description = "Archiver les recommandations"


@admin.register(PerformanceTrend)
class PerformanceTrendAdmin(admin.ModelAdmin):
    list_display = [
        'date', 'metric_type', 'aggregation_level', 'current_value',
        'change_percentage', 'trend_direction', 'confidence_score'
    ]
    list_filter = [
        'date', 'metric_type', 'aggregation_level', 'trend_direction'
    ]
    search_fields = ['entity_hash', 'notes']
    readonly_fields = ['trend_summary']
    ordering = ['-date', 'metric_type']
    
    def trend_summary(self, obj):
        direction_icons = {
            'up': '📈',
            'down': '📉', 
            'stable': '➡️'
        }
        icon = direction_icons.get(obj.trend_direction, '❓')
        
        return f"{icon} {obj.change_percentage:+.1f}% (confiance: {obj.confidence_score}%)"
    trend_summary.short_description = 'Résumé Tendance'


@admin.register(HRDashboardSettings)
class HRDashboardSettingsAdmin(admin.ModelAdmin):
    list_display = [
        'anonymization_level', 'metrics_calculation_frequency',
        'enable_alerts', 'data_retention_days', 'updated_at'
    ]
    readonly_fields = ['created_at', 'updated_at', 'settings_summary']
    
    fieldsets = (
        ('Anonymisation', {
            'fields': ('anonymization_level', 'data_retention_days')
        }),
        ('Calculs', {
            'fields': (
                'metrics_calculation_frequency', 'burnout_assessment_frequency'
            )
        }),
        ('Seuils d\'Alerte', {
            'fields': (
                'burnout_risk_threshold', 'performance_decline_threshold',
                'workload_imbalance_threshold'
            )
        }),
        ('Notifications', {
            'fields': ('enable_alerts', 'hr_contact_email')
        }),
        ('Métadonnées', {
            'fields': ('created_at', 'updated_at', 'settings_summary')
        })
    )
    
    def settings_summary(self, obj):
        summary = []
        summary.append(f"Anonymisation: {obj.get_anonymization_level_display()}")
        summary.append(f"Calculs: {obj.get_metrics_calculation_frequency_display()}")
        summary.append(f"Alertes: {'✅' if obj.enable_alerts else '❌'}")
        summary.append(f"Rétention: {obj.data_retention_days} jours")
        
        return ' | '.join(summary)
    settings_summary.short_description = 'Résumé Configuration'
    
    def has_add_permission(self, request):
        # Permettre un seul objet de configuration
        return not HRDashboardSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Ne pas permettre la suppression
        return False


# Actions globales pour le module HR Analytics
def cleanup_old_data(modeladmin, request, queryset):
    """Nettoyer les anciennes données selon la politique de rétention"""
    try:
        settings = HRDashboardSettings.objects.first()
        if settings:
            cutoff_date = timezone.now().date() - timedelta(days=settings.data_retention_days)
            
            # Nettoyer chaque modèle
            models_to_clean = [
                (TeamPerformanceMetrics, 'created_at'),
                (WorkloadAnalysis, 'analysis_date'),
                (BurnoutRiskAssessment, 'assessment_date'),
                (PerformanceTrend, 'date')
            ]
            
            total_deleted = 0
            for model, date_field in models_to_clean:
                filter_kwargs = {f"{date_field}__lt": cutoff_date}
                count = model.objects.filter(**filter_kwargs).count()
                model.objects.filter(**filter_kwargs).delete()
                total_deleted += count
            
            messages.success(request, f"{total_deleted} anciens enregistrements supprimés")
        else:
            messages.warning(request, "Configuration non trouvée")
    except Exception as e:
        messages.error(request, f"Erreur lors du nettoyage: {str(e)}")

cleanup_old_data.short_description = "Nettoyer les anciennes données"

# Ajouter l'action à tous les admins pertinents
for admin_class in [TeamPerformanceMetricsAdmin, WorkloadAnalysisAdmin, 
                   BurnoutRiskAssessmentAdmin, PerformanceTrendAdmin]:
    if hasattr(admin_class, 'actions') and isinstance(admin_class.actions, list):
        admin_class.actions.append(cleanup_old_data)
    else:
        admin_class.actions = [cleanup_old_data]
