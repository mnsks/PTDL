from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Avg, Count, Sum, Q
from datetime import datetime, timedelta
import json


class TeamPerformanceMetrics(models.Model):
    """Métriques de performance agrégées par équipe (anonymisées)"""
    
    # Identification (anonymisée)
    team_hash = models.CharField(max_length=64, verbose_name="Hash équipe")  # Hash de l'équipe pour anonymisation
    period_start = models.DateField(verbose_name="Début période")
    period_end = models.DateField(verbose_name="Fin période")
    
    # Métriques de productivité
    tasks_completed = models.IntegerField(default=0, verbose_name="Tâches terminées")
    tasks_in_progress = models.IntegerField(default=0, verbose_name="Tâches en cours")
    tasks_overdue = models.IntegerField(default=0, verbose_name="Tâches en retard")
    
    # Métriques de qualité
    avg_completion_time = models.FloatField(null=True, blank=True, verbose_name="Temps moyen de completion (heures)")
    avg_task_complexity = models.FloatField(null=True, blank=True, verbose_name="Complexité moyenne des tâches")
    rework_rate = models.FloatField(default=0.0, verbose_name="Taux de reprise (%)")
    
    # Métriques de charge
    total_hours_logged = models.FloatField(default=0.0, verbose_name="Heures totales loggées")
    avg_hours_per_member = models.FloatField(null=True, blank=True, verbose_name="Heures moyennes par membre")
    workload_distribution_score = models.FloatField(null=True, blank=True, verbose_name="Score distribution charge")
    
    # Métriques de collaboration
    cross_team_tasks = models.IntegerField(default=0, verbose_name="Tâches inter-équipes")
    internal_communications = models.IntegerField(default=0, verbose_name="Communications internes")
    knowledge_sharing_score = models.FloatField(null=True, blank=True, verbose_name="Score partage connaissances")
    
    # Indicateurs de bien-être (anonymisés)
    burnout_risk_score = models.FloatField(null=True, blank=True, verbose_name="Score risque burnout")
    satisfaction_score = models.FloatField(null=True, blank=True, verbose_name="Score satisfaction")
    turnover_risk_score = models.FloatField(null=True, blank=True, verbose_name="Score risque turnover")
    
    # Métadonnées
    team_size = models.IntegerField(verbose_name="Taille équipe")
    calculation_date = models.DateTimeField(auto_now_add=True, verbose_name="Date calcul")
    data_quality_score = models.FloatField(default=1.0, verbose_name="Score qualité données")
    
    class Meta:
        verbose_name = "Métriques équipe"
        verbose_name_plural = "Métriques équipes"
        unique_together = ['team_hash', 'period_start', 'period_end']
        ordering = ['-period_end', 'team_hash']
        
    def __str__(self):
        return f"Équipe {self.team_hash[:8]} - {self.period_start} à {self.period_end}"
    
    @property
    def productivity_score(self):
        """Score de productivité calculé"""
        if self.tasks_completed == 0:
            return 0
        
        completion_rate = self.tasks_completed / (self.tasks_completed + self.tasks_in_progress + self.tasks_overdue)
        on_time_rate = 1 - (self.tasks_overdue / max(1, self.tasks_completed + self.tasks_overdue))
        
        return round((completion_rate * 0.6 + on_time_rate * 0.4) * 100, 2)
    
    @property
    def efficiency_score(self):
        """Score d'efficacité calculé"""
        if not self.avg_completion_time or not self.avg_task_complexity:
            return None
        
        # Score basé sur le ratio temps/complexité et le taux de reprise
        time_efficiency = max(0, 100 - (self.avg_completion_time / max(1, self.avg_task_complexity) * 10))
        quality_efficiency = max(0, 100 - self.rework_rate)
        
        return round((time_efficiency * 0.7 + quality_efficiency * 0.3), 2)


class WorkloadAnalysis(models.Model):
    """Analyse de charge de travail anonymisée"""
    
    RISK_LEVELS = [
        ('low', 'Faible'),
        ('medium', 'Moyen'),
        ('high', 'Élevé'),
        ('critical', 'Critique')
    ]
    
    # Identification anonymisée
    user_hash = models.CharField(max_length=64, verbose_name="Hash utilisateur")
    team_hash = models.CharField(max_length=64, verbose_name="Hash équipe")
    analysis_date = models.DateField(verbose_name="Date analyse")
    
    # Métriques de charge
    current_task_count = models.IntegerField(verbose_name="Nombre tâches actuelles")
    avg_daily_hours = models.FloatField(verbose_name="Heures moyennes par jour")
    peak_hours_ratio = models.FloatField(verbose_name="Ratio heures de pointe")
    
    # Indicateurs de stress
    overdue_tasks_ratio = models.FloatField(verbose_name="Ratio tâches en retard")
    context_switching_score = models.FloatField(verbose_name="Score changement contexte")
    urgency_pressure_score = models.FloatField(verbose_name="Score pression urgence")
    
    # Évaluation des risques
    burnout_risk_level = models.CharField(max_length=20, choices=RISK_LEVELS, verbose_name="Niveau risque burnout")
    performance_decline_risk = models.FloatField(verbose_name="Risque baisse performance")
    
    # Recommandations (codes anonymes)
    recommended_actions = models.JSONField(default=list, verbose_name="Actions recommandées")
    workload_adjustment_needed = models.BooleanField(default=False, verbose_name="Ajustement charge nécessaire")
    
    # Tendances
    trend_last_30_days = models.CharField(max_length=20, 
                                         choices=[('improving', 'Amélioration'), 
                                                 ('stable', 'Stable'), 
                                                 ('declining', 'Dégradation')],
                                         verbose_name="Tendance 30 jours")
    
    class Meta:
        verbose_name = "Analyse charge travail"
        verbose_name_plural = "Analyses charge travail"
        unique_together = ['user_hash', 'analysis_date']
        ordering = ['-analysis_date']
        
    def __str__(self):
        return f"Analyse {self.user_hash[:8]} - {self.analysis_date}"


class PerformanceTrend(models.Model):
    """Tendances de performance agrégées"""
    
    METRIC_TYPES = [
        ('productivity', 'Productivité'),
        ('quality', 'Qualité'),
        ('efficiency', 'Efficacité'),
        ('collaboration', 'Collaboration'),
        ('satisfaction', 'Satisfaction')
    ]
    
    AGGREGATION_LEVELS = [
        ('individual', 'Individuel'),
        ('team', 'Équipe'),
        ('department', 'Département'),
        ('organization', 'Organisation')
    ]
    
    # Identification
    entity_hash = models.CharField(max_length=64, verbose_name="Hash entité")
    aggregation_level = models.CharField(max_length=20, choices=AGGREGATION_LEVELS, verbose_name="Niveau agrégation")
    metric_type = models.CharField(max_length=20, choices=METRIC_TYPES, verbose_name="Type métrique")
    
    # Période
    date = models.DateField(verbose_name="Date")
    
    # Valeurs
    current_value = models.FloatField(verbose_name="Valeur actuelle")
    previous_value = models.FloatField(null=True, blank=True, verbose_name="Valeur précédente")
    baseline_value = models.FloatField(null=True, blank=True, verbose_name="Valeur référence")
    
    # Calculs
    change_percentage = models.FloatField(null=True, blank=True, verbose_name="Pourcentage changement")
    trend_direction = models.CharField(max_length=20, 
                                     choices=[('up', 'Hausse'), ('down', 'Baisse'), ('stable', 'Stable')],
                                     verbose_name="Direction tendance")
    
    # Contexte
    sample_size = models.IntegerField(verbose_name="Taille échantillon")
    confidence_score = models.FloatField(verbose_name="Score confiance")
    
    class Meta:
        verbose_name = "Tendance performance"
        verbose_name_plural = "Tendances performance"
        unique_together = ['entity_hash', 'aggregation_level', 'metric_type', 'date']
        ordering = ['-date', 'aggregation_level', 'metric_type']
        
    def __str__(self):
        return f"{self.get_metric_type_display()} - {self.entity_hash[:8]} ({self.date})"


class BurnoutRiskAssessment(models.Model):
    """Évaluation du risque de burnout (anonymisée)"""
    
    RISK_FACTORS = [
        ('workload', 'Charge de travail'),
        ('time_pressure', 'Pression temporelle'),
        ('role_ambiguity', 'Ambiguïté du rôle'),
        ('lack_control', 'Manque de contrôle'),
        ('social_support', 'Support social'),
        ('work_life_balance', 'Équilibre vie pro/perso')
    ]
    
    # Identification anonymisée
    user_hash = models.CharField(max_length=64, verbose_name="Hash utilisateur")
    assessment_date = models.DateField(verbose_name="Date évaluation")
    
    # Facteurs de risque (scores 0-100)
    workload_score = models.FloatField(verbose_name="Score charge travail")
    time_pressure_score = models.FloatField(verbose_name="Score pression temps")
    role_clarity_score = models.FloatField(verbose_name="Score clarté rôle")
    autonomy_score = models.FloatField(verbose_name="Score autonomie")
    social_support_score = models.FloatField(verbose_name="Score support social")
    work_life_balance_score = models.FloatField(verbose_name="Score équilibre vie")
    
    # Score global
    overall_risk_score = models.FloatField(verbose_name="Score risque global")
    risk_level = models.CharField(max_length=20, 
                                 choices=[('low', 'Faible'), ('moderate', 'Modéré'), 
                                         ('high', 'Élevé'), ('severe', 'Sévère')],
                                 verbose_name="Niveau risque")
    
    # Indicateurs comportementaux
    productivity_decline = models.BooleanField(default=False, verbose_name="Baisse productivité")
    increased_errors = models.BooleanField(default=False, verbose_name="Augmentation erreurs")
    communication_changes = models.BooleanField(default=False, verbose_name="Changements communication")
    
    # Recommandations
    intervention_recommended = models.BooleanField(default=False, verbose_name="Intervention recommandée")
    recommended_actions = models.JSONField(default=list, verbose_name="Actions recommandées")
    follow_up_date = models.DateField(null=True, blank=True, verbose_name="Date suivi")
    
    class Meta:
        verbose_name = "Évaluation risque burnout"
        verbose_name_plural = "Évaluations risque burnout"
        unique_together = ['user_hash', 'assessment_date']
        ordering = ['-assessment_date', '-overall_risk_score']
        
    def __str__(self):
        return f"Burnout {self.user_hash[:8]} - {self.get_risk_level_display()} ({self.assessment_date})"
    
    def calculate_overall_risk(self):
        """Calcule le score de risque global"""
        # Pondération des facteurs
        weights = {
            'workload': 0.25,
            'time_pressure': 0.20,
            'role_clarity': 0.15,
            'autonomy': 0.15,
            'social_support': 0.15,
            'work_life_balance': 0.10
        }
        
        # Calcul pondéré (scores inversés pour certains facteurs positifs)
        risk_score = (
            self.workload_score * weights['workload'] +
            self.time_pressure_score * weights['time_pressure'] +
            (100 - self.role_clarity_score) * weights['role_clarity'] +
            (100 - self.autonomy_score) * weights['autonomy'] +
            (100 - self.social_support_score) * weights['social_support'] +
            (100 - self.work_life_balance_score) * weights['work_life_balance']
        )
        
        self.overall_risk_score = round(risk_score, 2)
        
        # Détermination du niveau de risque
        if risk_score < 25:
            self.risk_level = 'low'
        elif risk_score < 50:
            self.risk_level = 'moderate'
        elif risk_score < 75:
            self.risk_level = 'high'
        else:
            self.risk_level = 'severe'


class TeamOptimizationRecommendation(models.Model):
    """Recommandations d'optimisation d'équipe"""
    
    RECOMMENDATION_TYPES = [
        ('workload_rebalancing', 'Rééquilibrage charge'),
        ('skill_development', 'Développement compétences'),
        ('process_improvement', 'Amélioration processus'),
        ('team_restructuring', 'Restructuration équipe'),
        ('resource_allocation', 'Allocation ressources'),
        ('communication_enhancement', 'Amélioration communication')
    ]
    
    PRIORITY_LEVELS = [
        ('low', 'Faible'),
        ('medium', 'Moyenne'),
        ('high', 'Élevée'),
        ('urgent', 'Urgente')
    ]
    
    # Identification
    team_hash = models.CharField(max_length=64, verbose_name="Hash équipe")
    recommendation_date = models.DateField(verbose_name="Date recommandation")
    
    # Recommandation
    recommendation_type = models.CharField(max_length=30, choices=RECOMMENDATION_TYPES, verbose_name="Type recommandation")
    title = models.CharField(max_length=200, verbose_name="Titre")
    description = models.TextField(verbose_name="Description")
    
    # Priorité et impact
    priority_level = models.CharField(max_length=20, choices=PRIORITY_LEVELS, verbose_name="Niveau priorité")
    expected_impact_score = models.FloatField(verbose_name="Score impact attendu")
    implementation_effort = models.IntegerField(verbose_name="Effort implémentation (jours)")
    
    # Métriques ciblées
    target_metrics = models.JSONField(default=list, verbose_name="Métriques ciblées")
    success_criteria = models.JSONField(default=list, verbose_name="Critères succès")
    
    # Suivi
    status = models.CharField(max_length=20, 
                             choices=[('pending', 'En attente'), ('in_progress', 'En cours'), 
                                     ('completed', 'Terminée'), ('dismissed', 'Rejetée')],
                             default='pending', verbose_name="Statut")
    
    implementation_date = models.DateField(null=True, blank=True, verbose_name="Date implémentation")
    completion_date = models.DateField(null=True, blank=True, verbose_name="Date completion")
    actual_impact_score = models.FloatField(null=True, blank=True, verbose_name="Score impact réel")
    
    class Meta:
        verbose_name = "Recommandation optimisation"
        verbose_name_plural = "Recommandations optimisation"
        ordering = ['-recommendation_date', '-priority_level', '-expected_impact_score']
        
    def __str__(self):
        return f"{self.title} - Équipe {self.team_hash[:8]}"


class HRDashboardSettings(models.Model):
    """Configuration du dashboard RH"""
    
    # Paramètres d'anonymisation
    anonymization_level = models.CharField(max_length=20, 
                                          choices=[('basic', 'Basique'), ('advanced', 'Avancé'), ('full', 'Complet')],
                                          default='advanced', verbose_name="Niveau anonymisation")
    
    hash_salt = models.CharField(max_length=64, verbose_name="Salt pour hachage")
    
    # Paramètres de calcul
    metrics_calculation_frequency = models.CharField(max_length=20,
                                                    choices=[('daily', 'Quotidien'), ('weekly', 'Hebdomadaire'), 
                                                            ('monthly', 'Mensuel')],
                                                    default='weekly', verbose_name="Fréquence calcul métriques")
    
    burnout_assessment_frequency = models.IntegerField(default=30, verbose_name="Fréquence évaluation burnout (jours)")
    
    # Seuils d'alerte
    burnout_risk_threshold = models.FloatField(default=70.0, verbose_name="Seuil alerte burnout")
    performance_decline_threshold = models.FloatField(default=20.0, verbose_name="Seuil baisse performance (%)")
    workload_imbalance_threshold = models.FloatField(default=30.0, verbose_name="Seuil déséquilibre charge (%)")
    
    # Notifications
    enable_alerts = models.BooleanField(default=True, verbose_name="Activer alertes")
    alert_recipients = models.JSONField(default=list, verbose_name="Destinataires alertes")
    
    # Rétention des données
    data_retention_days = models.IntegerField(default=730, verbose_name="Rétention données (jours)")  # 2 ans
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Configuration Dashboard RH"
        verbose_name_plural = "Configuration Dashboard RH"
        
    def __str__(self):
        return "Configuration Dashboard RH"
    
    def save(self, *args, **kwargs):
        # Assurer qu'il n'y ait qu'une seule instance
        if not self.pk and HRDashboardSettings.objects.exists():
            raise ValueError("Il ne peut y avoir qu'une seule configuration Dashboard RH")
        super().save(*args, **kwargs)
