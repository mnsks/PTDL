from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth.models import User
from datetime import datetime, timedelta
import random
import hashlib

from apps.hr_analytics.models import (
    TeamPerformanceMetrics, WorkloadAnalysis, BurnoutRiskAssessment,
    TeamOptimizationRecommendation, PerformanceTrend, HRDashboardSettings
)
from apps.hr_analytics.services import TeamMetricsService, BurnoutAnalysisService
from apps.tasks.models import Team
from apps.users.models import UserProfile


class Command(BaseCommand):
    help = 'Crée des données de test pour le module HR Analytics'

    def add_arguments(self, parser):
        parser.add_argument(
            '--teams',
            type=int,
            default=5,
            help='Nombre d\'équipes à créer (défaut: 5)'
        )
        parser.add_argument(
            '--users-per-team',
            type=int,
            default=4,
            help='Nombre d\'utilisateurs par équipe (défaut: 4)'
        )
        parser.add_argument(
            '--days-back',
            type=int,
            default=90,
            help='Nombre de jours d\'historique à générer (défaut: 90)'
        )
        parser.add_argument(
            '--clear-existing',
            action='store_true',
            help='Supprimer les données existantes avant création'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Creation des donnees de test HR Analytics'))
        
        teams_count = options['teams']
        users_per_team = options['users_per_team']
        days_back = options['days_back']
        clear_existing = options['clear_existing']
        
        if clear_existing:
            self._clear_existing_data()
        
        # Créer la configuration par défaut
        self._create_default_settings()
        
        # Créer des équipes et utilisateurs de test
        teams_data = self._create_test_teams(teams_count, users_per_team)
        
        # Générer des métriques historiques
        self._generate_team_metrics(teams_data, days_back)
        
        # Générer des analyses de charge
        self._generate_workload_analyses(teams_data, days_back)
        
        # Générer des évaluations burnout
        self._generate_burnout_assessments(teams_data, days_back)
        
        # Générer des recommandations
        self._generate_recommendations(teams_data)
        
        # Générer des tendances de performance
        self._generate_performance_trends(days_back)
        
        self.stdout.write(self.style.SUCCESS('Donnees de test creees avec succes'))
        self._display_summary()

    def _clear_existing_data(self):
        """Supprimer les données existantes"""
        self.stdout.write('Suppression des donnees existantes...')
        
        models_to_clear = [
            TeamPerformanceMetrics,
            WorkloadAnalysis,
            BurnoutRiskAssessment,
            TeamOptimizationRecommendation,
            PerformanceTrend
        ]
        
        for model in models_to_clear:
            count = model.objects.count()
            model.objects.all().delete()
            self.stdout.write(f'   Supprimé {count} enregistrements de {model.__name__}')

    def _create_default_settings(self):
        """Créer la configuration par défaut"""
        settings, created = HRDashboardSettings.objects.get_or_create()
        if created:
            self.stdout.write('Configuration par defaut creee')
        else:
            self.stdout.write('Configuration existante trouvee')

    def _create_test_teams(self, teams_count, users_per_team):
        """Créer des équipes et utilisateurs de test"""
        self.stdout.write(f'Creation de {teams_count} equipes avec {users_per_team} utilisateurs chacune...')
        
        teams_data = []
        
        for i in range(teams_count):
            # Générer un hash d'équipe
            team_id = f"team_{i+1}"
            team_hash = hashlib.sha256(team_id.encode()).hexdigest()
            
            # Créer des utilisateurs pour cette équipe
            users = []
            for j in range(users_per_team):
                user_id = f"user_{i+1}_{j+1}"
                user_hash = hashlib.sha256(user_id.encode()).hexdigest()
                users.append({
                    'id': user_id,
                    'hash': user_hash
                })
            
            teams_data.append({
                'id': team_id,
                'hash': team_hash,
                'size': users_per_team,
                'users': users
            })
        
        self.stdout.write(f'   {len(teams_data)} equipes creees')
        return teams_data

    def _generate_team_metrics(self, teams_data, days_back):
        """Générer des métriques d'équipe"""
        self.stdout.write(f'Generation des metriques d\'equipe pour {days_back} jours...')
        
        end_date = timezone.now().date()
        metrics_count = 0
        
        # Générer des métriques hebdomadaires
        for week in range(0, days_back, 7):
            period_end = end_date - timedelta(days=week)
            period_start = period_end - timedelta(days=6)
            
            for team in teams_data:
                # Générer des métriques réalistes avec variations
                base_productivity = random.uniform(60, 90)
                trend_factor = 1 + (week / days_back) * random.uniform(-0.2, 0.1)  # Légère tendance
                
                metrics = TeamPerformanceMetrics.objects.create(
                    team_hash=team['hash'],
                    team_size=team['size'],
                    period_start=period_start,
                    period_end=period_end,
                    
                    # Métriques de productivité
                    tasks_completed=random.randint(15, 40),
                    tasks_in_progress=random.randint(5, 15),
                    tasks_overdue=random.randint(0, 8),
                    
                    # Métriques de qualité
                    avg_completion_time=random.uniform(2.0, 8.0),
                    avg_task_complexity=random.uniform(3.0, 7.0),
                    rework_rate=random.uniform(0.0, 15.0),
                    
                    # Métriques de charge
                    total_hours_logged=random.uniform(120, 200),
                    avg_hours_per_member=random.uniform(30, 50),
                    workload_distribution_score=random.uniform(50, 95),
                    
                    # Métriques de collaboration
                    cross_team_tasks=random.randint(2, 10),
                    internal_communications=random.randint(20, 60),
                    knowledge_sharing_score=random.uniform(60, 90),
                    
                    # Indicateurs de bien-être
                    burnout_risk_score=random.uniform(20, 80),
                    satisfaction_score=random.uniform(60, 90),
                    turnover_risk_score=random.uniform(10, 50),
                    
                    # Métadonnées
                    data_quality_score=random.uniform(0.8, 1.0)
                )
                metrics_count += 1
        
        self.stdout.write(f'   {metrics_count} metriques d\'equipe generees')

    def _generate_workload_analyses(self, teams_data, days_back):
        """Générer des analyses de charge de travail"""
        self.stdout.write(f'Generation des analyses de charge pour {days_back} jours...')
        
        end_date = timezone.now().date()
        analyses_count = 0
        
        # Générer des analyses toutes les 2 semaines
        for week in range(0, days_back, 14):
            analysis_date = end_date - timedelta(days=week)
            
            for team in teams_data:
                for user in team['users']:
                    # Générer des métriques de charge réalistes
                    daily_hours = random.uniform(6.0, 10.0)
                    task_count = random.randint(3, 12)
                    
                    # Déterminer le niveau de risque
                    risk_factors = [
                        daily_hours > 8.5,  # Surcharge horaire
                        task_count > 8,     # Trop de tâches
                        random.random() < 0.2  # Facteur aléatoire
                    ]
                    
                    if sum(risk_factors) >= 2:
                        risk_level = 'high'
                    elif sum(risk_factors) == 1:
                        risk_level = 'medium'
                    else:
                        risk_level = 'low'
                    
                    WorkloadAnalysis.objects.create(
                        user_hash=user['hash'],
                        team_hash=team['hash'],
                        analysis_date=analysis_date,
                        
                        # Métriques de charge
                        current_task_count=task_count,
                        avg_daily_hours=daily_hours,
                        peak_hours_ratio=random.uniform(1.0, 2.0),
                        
                        # Indicateurs de stress
                        overdue_tasks_ratio=random.uniform(0.0, 0.4),
                        context_switching_score=random.uniform(20, 80),
                        urgency_pressure_score=random.uniform(30, 90),
                        
                        # Évaluation des risques
                        burnout_risk_level=risk_level,
                        performance_decline_risk=random.uniform(10, 70),
                        
                        # Recommandations
                        recommended_actions=[f"action_{random.randint(1, 5)}" for _ in range(random.randint(1, 3))],
                        workload_adjustment_needed=risk_level in ['high', 'critical'],
                        
                        # Tendances
                        trend_last_30_days=random.choice(['improving', 'stable', 'declining'])
                    )
                    analyses_count += 1
        
        self.stdout.write(f'   {analyses_count} analyses de charge generees')

    def _generate_burnout_assessments(self, teams_data, days_back):
        """Générer des évaluations de burnout"""
        self.stdout.write(f'Generation des evaluations burnout pour {days_back} jours...')
        
        end_date = timezone.now().date()
        assessments_count = 0
        
        # Générer des évaluations mensuelles
        for month in range(0, days_back, 30):
            assessment_date = end_date - timedelta(days=month)
            
            for team in teams_data:
                for user in team['users']:
                    # Créer l'assessment avec des scores temporaires
                    workload_score = random.uniform(30, 90)
                    time_pressure_score = random.uniform(20, 80)
                    role_clarity_score = random.uniform(40, 90)
                    autonomy_score = random.uniform(30, 85)
                    social_support_score = random.uniform(35, 90)
                    work_life_balance_score = random.uniform(25, 85)
                    
                    # Calculer le score global manuellement
                    weights = {
                        'workload': 0.25,
                        'time_pressure': 0.20,
                        'role_clarity': 0.15,
                        'autonomy': 0.15,
                        'social_support': 0.15,
                        'work_life_balance': 0.10
                    }
                    
                    risk_score = (
                        workload_score * weights['workload'] +
                        time_pressure_score * weights['time_pressure'] +
                        (100 - role_clarity_score) * weights['role_clarity'] +
                        (100 - autonomy_score) * weights['autonomy'] +
                        (100 - social_support_score) * weights['social_support'] +
                        (100 - work_life_balance_score) * weights['work_life_balance']
                    )
                    
                    overall_risk_score = round(risk_score, 2)
                    
                    # Déterminer le niveau de risque
                    if risk_score < 25:
                        risk_level = 'low'
                    elif risk_score < 50:
                        risk_level = 'moderate'
                    elif risk_score < 75:
                        risk_level = 'high'
                    else:
                        risk_level = 'severe'
                    
                    assessment = BurnoutRiskAssessment.objects.create(
                        user_hash=user['hash'],
                        assessment_date=assessment_date,
                        
                        # Scores de facteurs (0-100)
                        workload_score=workload_score,
                        time_pressure_score=time_pressure_score,
                        role_clarity_score=role_clarity_score,
                        autonomy_score=autonomy_score,
                        social_support_score=social_support_score,
                        work_life_balance_score=work_life_balance_score,
                        
                        # Score global calculé
                        overall_risk_score=overall_risk_score,
                        risk_level=risk_level,
                        
                        # Indicateurs comportementaux
                        productivity_decline=random.random() < 0.3,
                        increased_errors=random.random() < 0.2,
                        communication_changes=random.random() < 0.25,
                        
                        # Recommandations
                        intervention_recommended=overall_risk_score > 60,
                        recommended_actions=[f"action_{random.randint(1, 5)}" for _ in range(random.randint(1, 3))],
                        follow_up_date=assessment_date + timedelta(days=30) if random.random() < 0.3 else None
                    )
                    
                    assessments_count += 1
        
        self.stdout.write(f'   {assessments_count} evaluations burnout generees')

    def _generate_recommendations(self, teams_data):
        """Générer des recommandations d'optimisation"""
        
        recommendations_count = 0
        recommendation_types = [
            'workload_rebalancing', 'skill_development', 'process_improvement',
            'team_restructuring', 'resource_allocation', 'communication_enhancement'
        ]
        
        for team in teams_data:
            # Générer 2-4 recommandations par équipe
            num_recommendations = random.randint(2, 4)
            
            for _ in range(num_recommendations):
                rec_type = random.choice(recommendation_types)
                priority = random.choice(['low', 'medium', 'high', 'urgent'])
                
                TeamOptimizationRecommendation.objects.create(
                    team_hash=team['hash'],
                    recommendation_date=timezone.now().date() - timedelta(days=random.randint(1, 30)),
                    
                    recommendation_type=rec_type,
                    title=f"Recommandation {rec_type} pour équipe {team['id']}",
                    description=f"Description détaillée de la recommandation {rec_type}",
                    
                    priority_level=priority,
                    expected_impact_score=random.uniform(40, 95),
                    implementation_effort=random.randint(5, 30),
                    
                    target_metrics={'productivity': random.randint(70, 90)},
                    success_criteria=f"Amélioration de {random.randint(10, 30)}% des métriques ciblées",
                    
                    status=random.choice(['pending', 'implemented', 'completed']),
                    implementation_date=timezone.now().date() - timedelta(days=random.randint(1, 15)) if random.random() < 0.6 else None,
                    completion_date=timezone.now().date() - timedelta(days=random.randint(1, 10)) if random.random() < 0.3 else None,
                    actual_impact_score=random.uniform(30, 80) if random.random() < 0.3 else None
                )
                recommendations_count += 1
        
        self.stdout.write(f'   {recommendations_count} recommandations generees')

    def _generate_performance_trends(self, days_back):
        """Générer des tendances de performance"""
        self.stdout.write(f'Generation des tendances de performance pour {days_back} jours...')
        
        end_date = timezone.now().date()
        trends_count = 0
        
        metric_types = ['productivity', 'quality', 'efficiency', 'collaboration', 'satisfaction']
        aggregation_levels = ['team', 'organization']
        
        # Générer des tendances quotidiennes
        for day in range(0, days_back, 3):  # Tous les 3 jours
            trend_date = end_date - timedelta(days=day)
            
            for metric_type in metric_types:
                for agg_level in aggregation_levels:
                    # Générer une valeur avec tendance
                    base_value = random.uniform(60, 85)
                    trend_factor = 1 + (day / days_back) * random.uniform(-0.1, 0.05)
                    current_value = base_value * trend_factor
                    
                    # Calculer le changement par rapport à la période précédente
                    change_percentage = random.uniform(-5, 5)
                    
                    # Déterminer la direction de la tendance
                    if change_percentage > 1:
                        trend_direction = 'up'
                    elif change_percentage < -1:
                        trend_direction = 'down'
                    else:
                        trend_direction = 'stable'
                    
                    PerformanceTrend.objects.create(
                        entity_hash=f"entity_{agg_level}_{random.randint(1, 5)}",
                        aggregation_level=agg_level,
                        metric_type=metric_type,
                        date=trend_date,
                        
                        current_value=round(current_value, 2),
                        previous_value=round(current_value - change_percentage, 2),
                        baseline_value=round(base_value, 2),
                        
                        change_percentage=round(change_percentage, 2),
                        trend_direction=trend_direction,
                        sample_size=random.randint(50, 200),
                        confidence_score=random.uniform(70, 95)
                    )
                    trends_count += 1
        
        self.stdout.write(f'   {trends_count} tendances de performance generees')

    def _display_summary(self):
        """Afficher un résumé des données créées"""
        self.stdout.write('\n' + '='*60)
        self.stdout.write('RESUME DES DONNEES CREEES:')
        
        models_summary = [
            (TeamPerformanceMetrics, 'Métriques d\'équipe'),
            (WorkloadAnalysis, 'Analyses de charge'),
            (BurnoutRiskAssessment, 'Évaluations burnout'),
            (TeamOptimizationRecommendation, 'Recommandations'),
            (PerformanceTrend, 'Tendances de performance'),
            (HRDashboardSettings, 'Configuration')
        ]
        
        for model, description in models_summary:
            count = model.objects.count()
            self.stdout.write(f'   {description}: {count}')
        
        self.stdout.write('\nPROCHAINES ETAPES:')
        self.stdout.write('   1. Accéder au dashboard: /hr-analytics/')
        self.stdout.write('   2. Consulter l\'admin Django: /admin/')
        self.stdout.write('   3. Tester les commandes de calcul:')
        self.stdout.write('      - python manage.py calculate_hr_metrics')
        self.stdout.write('      - python manage.py analyze_burnout_risk')
        self.stdout.write('      - python manage.py generate_hr_recommendations')
        
        self.stdout.write(self.style.SUCCESS('\nModule HR Analytics pret a utiliser!'))
