import hashlib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from django.db.models import Avg, Count, Sum, Q, F
from django.contrib.auth.models import User
from django.utils import timezone
from django.apps import apps
import logging

from .models import (
    TeamPerformanceMetrics, WorkloadAnalysis, PerformanceTrend,
    BurnoutRiskAssessment, TeamOptimizationRecommendation, HRDashboardSettings
)

logger = logging.getLogger(__name__)


class AnonymizationService:
    """Service d'anonymisation des données RH"""
    
    @staticmethod
    def get_settings():
        """Obtenir les paramètres d'anonymisation"""
        settings, created = HRDashboardSettings.objects.get_or_create(
            defaults={'hash_salt': hashlib.sha256(str(timezone.now()).encode()).hexdigest()[:32]}
        )
        return settings
    
    @staticmethod
    def hash_entity(entity_id: str, entity_type: str = 'user') -> str:
        """Créer un hash anonyme pour une entité"""
        settings = AnonymizationService.get_settings()
        combined = f"{entity_type}_{entity_id}_{settings.hash_salt}"
        return hashlib.sha256(combined.encode()).hexdigest()
    
    @staticmethod
    def hash_user(user: User) -> str:
        """Hash anonyme pour un utilisateur"""
        return AnonymizationService.hash_entity(str(user.id), 'user')
    
    @staticmethod
    def hash_team(team_id: int) -> str:
        """Hash anonyme pour une équipe"""
        return AnonymizationService.hash_entity(str(team_id), 'team')


class TeamMetricsService:
    """Service de calcul des métriques d'équipe"""
    
    @staticmethod
    def calculate_team_metrics(team_id: int, start_date: datetime, end_date: datetime) -> TeamPerformanceMetrics:
        """Calculer les métriques pour une équipe"""
        try:
            Task = apps.get_model('tasks', 'Task')
            Worklog = apps.get_model('workload', 'Worklog')
            Team = apps.get_model('users', 'Team')
            
            team = Team.objects.get(id=team_id)
            team_hash = AnonymizationService.hash_team(team_id)
            team_members = team.members.all()
            
            # Métriques de tâches
            team_tasks = Task.objects.filter(
                assigned_to__in=team_members,
                created_at__range=[start_date, end_date]
            )
            
            tasks_completed = team_tasks.filter(status='completed').count()
            tasks_in_progress = team_tasks.filter(status='in_progress').count()
            tasks_overdue = team_tasks.filter(
                due_date__lt=timezone.now().date(),
                status__in=['pending', 'in_progress']
            ).count()
            
            # Métriques de temps
            worklogs = Worklog.objects.filter(
                user__in=team_members,
                date__range=[start_date.date(), end_date.date()]
            )
            
            total_hours = worklogs.aggregate(total=Sum('hours_worked'))['total'] or 0
            avg_hours_per_member = total_hours / max(1, team_members.count())
            
            # Calcul temps moyen de completion
            completed_tasks = team_tasks.filter(status='completed')
            if completed_tasks.exists():
                completion_times = []
                for task in completed_tasks:
                    if task.completed_at and task.created_at:
                        delta = task.completed_at - task.created_at
                        completion_times.append(delta.total_seconds() / 3600)  # en heures
                avg_completion_time = sum(completion_times) / len(completion_times)
            else:
                avg_completion_time = None
            
            # Score de distribution de charge
            if worklogs.exists():
                hours_by_member = worklogs.values('user').annotate(total=Sum('hours_worked'))
                hours_list = [item['total'] for item in hours_by_member]
                if len(hours_list) > 1:
                    avg_hours = sum(hours_list) / len(hours_list)
                    variance = sum((h - avg_hours) ** 2 for h in hours_list) / len(hours_list)
                    workload_distribution_score = max(0, 100 - (variance / avg_hours * 100))
                else:
                    workload_distribution_score = 100
            else:
                workload_distribution_score = None
            
            # Créer ou mettre à jour les métriques
            metrics, created = TeamPerformanceMetrics.objects.update_or_create(
                team_hash=team_hash,
                period_start=start_date.date(),
                period_end=end_date.date(),
                defaults={
                    'tasks_completed': tasks_completed,
                    'tasks_in_progress': tasks_in_progress,
                    'tasks_overdue': tasks_overdue,
                    'avg_completion_time': avg_completion_time,
                    'total_hours_logged': total_hours,
                    'avg_hours_per_member': avg_hours_per_member,
                    'workload_distribution_score': workload_distribution_score,
                    'team_size': team_members.count(),
                }
            )
            
            return metrics
            
        except Exception as e:
            logger.error(f"Erreur calcul métriques équipe {team_id}: {e}")
            raise


class BurnoutAnalysisService:
    """Service d'analyse du risque de burnout"""
    
    @staticmethod
    def assess_user_burnout_risk(user: User, assessment_date: datetime = None) -> BurnoutRiskAssessment:
        """Évaluer le risque de burnout pour un utilisateur"""
        if not assessment_date:
            assessment_date = timezone.now()
        
        try:
            user_hash = AnonymizationService.hash_user(user)
            
            # Calculer les scores de facteurs de risque
            workload_score = BurnoutAnalysisService._calculate_workload_score(user, assessment_date)
            time_pressure_score = BurnoutAnalysisService._calculate_time_pressure_score(user, assessment_date)
            role_clarity_score = BurnoutAnalysisService._calculate_role_clarity_score(user)
            autonomy_score = BurnoutAnalysisService._calculate_autonomy_score(user)
            social_support_score = BurnoutAnalysisService._calculate_social_support_score(user)
            work_life_balance_score = BurnoutAnalysisService._calculate_work_life_balance_score(user, assessment_date)
            
            # Créer l'évaluation
            assessment, created = BurnoutRiskAssessment.objects.update_or_create(
                user_hash=user_hash,
                assessment_date=assessment_date.date(),
                defaults={
                    'workload_score': workload_score,
                    'time_pressure_score': time_pressure_score,
                    'role_clarity_score': role_clarity_score,
                    'autonomy_score': autonomy_score,
                    'social_support_score': social_support_score,
                    'work_life_balance_score': work_life_balance_score,
                }
            )
            
            # Calculer le score global
            assessment.calculate_overall_risk()
            assessment.save()
            
            return assessment
            
        except Exception as e:
            logger.error(f"Erreur évaluation burnout utilisateur {user.id}: {e}")
            raise
    
    @staticmethod
    def _calculate_workload_score(user: User, date: datetime) -> float:
        """Calculer le score de charge de travail"""
        try:
            Task = apps.get_model('tasks', 'Task')
            
            # Tâches actuelles
            current_tasks = Task.objects.filter(
                assigned_to=user,
                status__in=['pending', 'in_progress']
            ).count()
            
            # Tâches en retard
            overdue_tasks = Task.objects.filter(
                assigned_to=user,
                due_date__lt=date.date(),
                status__in=['pending', 'in_progress']
            ).count()
            
            # Score basé sur le nombre de tâches et les retards
            base_score = min(100, current_tasks * 5)  # 5 points par tâche
            overdue_penalty = overdue_tasks * 15  # 15 points par tâche en retard
            
            return min(100, base_score + overdue_penalty)
            
        except Exception:
            return 50  # Score neutre en cas d'erreur
    
    @staticmethod
    def _calculate_time_pressure_score(user: User, date: datetime) -> float:
        """Calculer le score de pression temporelle"""
        try:
            Task = apps.get_model('tasks', 'Task')
            
            # Tâches avec échéances proches (7 jours)
            upcoming_deadline = date + timedelta(days=7)
            urgent_tasks = Task.objects.filter(
                assigned_to=user,
                due_date__lte=upcoming_deadline.date(),
                due_date__gte=date.date(),
                status__in=['pending', 'in_progress']
            ).count()
            
            return min(100, urgent_tasks * 20)  # 20 points par tâche urgente
            
        except Exception:
            return 30  # Score faible par défaut
    
    @staticmethod
    def _calculate_role_clarity_score(user: User) -> float:
        """Calculer le score de clarté du rôle"""
        # Score basé sur la définition du profil utilisateur
        score = 70  # Score de base
        
        if hasattr(user, 'userprofile'):
            profile = user.userprofile
            if profile.role and profile.role.strip():
                score += 15
            if profile.skills.exists():
                score += 15
        
        return min(100, score)
    
    @staticmethod
    def _calculate_autonomy_score(user: User) -> float:
        """Calculer le score d'autonomie"""
        # Score basé sur le rôle et les permissions
        score = 60  # Score de base
        
        if hasattr(user, 'userprofile'):
            profile = user.userprofile
            if profile.role in ['ADMIN', 'LEAD']:
                score += 30
            elif profile.role == 'MEMBER':
                score += 10
        
        return min(100, score)
    
    @staticmethod
    def _calculate_social_support_score(user: User) -> float:
        """Calculer le score de support social"""
        try:
            # Score basé sur l'appartenance à une équipe et les interactions
            score = 50  # Score de base
            
            if hasattr(user, 'userprofile') and user.userprofile.team:
                score += 25  # Appartenance à une équipe
                
                # Interactions récentes (commentaires, collaborations)
                TaskComment = apps.get_model('tasks', 'TaskComment')
                recent_comments = TaskComment.objects.filter(
                    author=user,
                    created_at__gte=timezone.now() - timedelta(days=30)
                ).count()
                
                if recent_comments > 0:
                    score += min(25, recent_comments * 2)
            
            return min(100, score)
            
        except Exception:
            return 60  # Score neutre
    
    @staticmethod
    def _calculate_work_life_balance_score(user: User, date: datetime) -> float:
        """Calculer le score d'équilibre vie pro/perso"""
        try:
            Worklog = apps.get_model('workload', 'Worklog')
            
            # Heures travaillées les 30 derniers jours
            start_date = date - timedelta(days=30)
            worklogs = Worklog.objects.filter(
                user=user,
                date__range=[start_date.date(), date.date()]
            )
            
            if worklogs.exists():
                avg_daily_hours = worklogs.aggregate(avg=Avg('hours_worked'))['avg']
                
                # Score inversement proportionnel aux heures
                if avg_daily_hours <= 7:
                    score = 100
                elif avg_daily_hours <= 8:
                    score = 80
                elif avg_daily_hours <= 9:
                    score = 60
                elif avg_daily_hours <= 10:
                    score = 40
                else:
                    score = 20
                
                return score
            
            return 70  # Score neutre si pas de données
            
        except Exception:
            return 70


class HRDashboardService:
    """Service principal du dashboard RH"""
    
    @staticmethod
    def get_dashboard_data(period_days: int = 30) -> Dict[str, Any]:
        """Obtenir les données du dashboard RH"""
        end_date = timezone.now()
        start_date = end_date - timedelta(days=period_days)
        
        try:
            # Métriques globales
            global_metrics = HRDashboardService._get_global_metrics(start_date, end_date)
            
            # Métriques par équipe
            team_metrics = HRDashboardService._get_team_metrics(start_date, end_date)
            
            # Analyses de burnout
            burnout_analysis = HRDashboardService._get_burnout_analysis()
            
            # Recommandations
            recommendations = HRDashboardService._get_recommendations()
            
            # Tendances
            trends = HRDashboardService._get_performance_trends(period_days)
            
            return {
                'period': {
                    'start_date': start_date.date(),
                    'end_date': end_date.date(),
                    'days': period_days
                },
                'global_metrics': global_metrics,
                'team_metrics': team_metrics,
                'burnout_analysis': burnout_analysis,
                'recommendations': recommendations,
                'trends': trends,
                'generated_at': timezone.now()
            }
            
        except Exception as e:
            logger.error(f"Erreur génération dashboard RH: {e}")
            raise
    
    @staticmethod
    def _get_global_metrics(start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Métriques globales de l'organisation"""
        try:
            User = apps.get_model('auth', 'User')
            
            total_users = User.objects.filter(is_active=True).count()
            
            # Métriques agrégées des équipes
            team_metrics = TeamPerformanceMetrics.objects.filter(
                period_start__gte=start_date.date(),
                period_end__lte=end_date.date()
            )
            
            if team_metrics.exists():
                avg_productivity = team_metrics.aggregate(
                    avg_prod=Avg('productivity_score')
                )['avg_prod'] or 0
                
                total_tasks_completed = team_metrics.aggregate(
                    total=Sum('tasks_completed')
                )['total'] or 0
                
                avg_hours_per_user = team_metrics.aggregate(
                    avg_hours=Avg('avg_hours_per_member')
                )['avg_hours'] or 0
            else:
                avg_productivity = 0
                total_tasks_completed = 0
                avg_hours_per_user = 0
            
            # Risques de burnout
            high_risk_count = BurnoutRiskAssessment.objects.filter(
                assessment_date__gte=start_date.date(),
                risk_level__in=['high', 'severe']
            ).count()
            
            return {
                'total_active_users': total_users,
                'avg_productivity_score': round(avg_productivity, 2),
                'total_tasks_completed': total_tasks_completed,
                'avg_hours_per_user': round(avg_hours_per_user, 2),
                'high_burnout_risk_count': high_risk_count,
                'burnout_risk_percentage': round((high_risk_count / max(1, total_users)) * 100, 2)
            }
            
        except Exception as e:
            logger.error(f"Erreur métriques globales: {e}")
            return {}
    
    @staticmethod
    def _get_team_metrics(start_date: datetime, end_date: datetime) -> List[Dict[str, Any]]:
        """Métriques par équipe (anonymisées)"""
        try:
            team_metrics = TeamPerformanceMetrics.objects.filter(
                period_start__gte=start_date.date(),
                period_end__lte=end_date.date()
            ).order_by('-productivity_score')
            
            metrics_list = []
            for metric in team_metrics:
                metrics_list.append({
                    'team_id': metric.team_hash[:8],  # ID anonymisé court
                    'team_size': metric.team_size,
                    'productivity_score': metric.productivity_score,
                    'efficiency_score': metric.efficiency_score,
                    'tasks_completed': metric.tasks_completed,
                    'tasks_overdue': metric.tasks_overdue,
                    'avg_hours_per_member': metric.avg_hours_per_member,
                    'workload_distribution_score': metric.workload_distribution_score,
                    'burnout_risk_score': metric.burnout_risk_score,
                })
            
            return metrics_list
            
        except Exception as e:
            logger.error(f"Erreur métriques équipes: {e}")
            return []
    
    @staticmethod
    def _get_burnout_analysis() -> Dict[str, Any]:
        """Analyse des risques de burnout"""
        try:
            recent_assessments = BurnoutRiskAssessment.objects.filter(
                assessment_date__gte=timezone.now().date() - timedelta(days=30)
            )
            
            risk_distribution = recent_assessments.values('risk_level').annotate(
                count=Count('id')
            )
            
            # Facteurs de risque moyens
            avg_factors = recent_assessments.aggregate(
                avg_workload=Avg('workload_score'),
                avg_time_pressure=Avg('time_pressure_score'),
                avg_role_clarity=Avg('role_clarity_score'),
                avg_autonomy=Avg('autonomy_score'),
                avg_social_support=Avg('social_support_score'),
                avg_work_life_balance=Avg('work_life_balance_score')
            )
            
            return {
                'total_assessments': recent_assessments.count(),
                'risk_distribution': list(risk_distribution),
                'average_risk_factors': {
                    'workload': round(avg_factors['avg_workload'] or 0, 2),
                    'time_pressure': round(avg_factors['avg_time_pressure'] or 0, 2),
                    'role_clarity': round(avg_factors['avg_role_clarity'] or 0, 2),
                    'autonomy': round(avg_factors['avg_autonomy'] or 0, 2),
                    'social_support': round(avg_factors['avg_social_support'] or 0, 2),
                    'work_life_balance': round(avg_factors['avg_work_life_balance'] or 0, 2)
                }
            }
            
        except Exception as e:
            logger.error(f"Erreur analyse burnout: {e}")
            return {}
    
    @staticmethod
    def _get_recommendations() -> List[Dict[str, Any]]:
        """Recommandations d'optimisation"""
        try:
            recommendations = TeamOptimizationRecommendation.objects.filter(
                status='pending'
            ).order_by('-priority_level', '-expected_impact_score')[:10]
            
            rec_list = []
            for rec in recommendations:
                rec_list.append({
                    'id': rec.id,
                    'team_id': rec.team_hash[:8],
                    'type': rec.get_recommendation_type_display(),
                    'title': rec.title,
                    'priority': rec.get_priority_level_display(),
                    'expected_impact': rec.expected_impact_score,
                    'implementation_effort': rec.implementation_effort
                })
            
            return rec_list
            
        except Exception as e:
            logger.error(f"Erreur recommandations: {e}")
            return []
    
    @staticmethod
    def _get_performance_trends(period_days: int) -> Dict[str, Any]:
        """Tendances de performance"""
        try:
            end_date = timezone.now().date()
            start_date = end_date - timedelta(days=period_days)
            
            trends = PerformanceTrend.objects.filter(
                date__range=[start_date, end_date],
                aggregation_level='organization'
            ).order_by('date', 'metric_type')
            
            trend_data = {}
            for trend in trends:
                metric_type = trend.metric_type
                if metric_type not in trend_data:
                    trend_data[metric_type] = []
                
                trend_data[metric_type].append({
                    'date': trend.date,
                    'value': trend.current_value,
                    'change': trend.change_percentage,
                    'direction': trend.trend_direction
                })
            
            return trend_data
            
        except Exception as e:
            logger.error(f"Erreur tendances: {e}")
            return {}
