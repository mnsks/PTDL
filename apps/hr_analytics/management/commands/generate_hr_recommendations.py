from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q, Avg
from datetime import datetime, timedelta
import logging

from apps.hr_analytics.services import TeamMetricsService, BurnoutAnalysisService
from apps.hr_analytics.models import (
    TeamPerformanceMetrics, BurnoutRiskAssessment, TeamOptimizationRecommendation,
    HRDashboardSettings
)

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Génère des recommandations d\'optimisation pour les équipes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--team-hash',
            type=str,
            help='Hash d\'équipe spécifique (optionnel)'
        )
        parser.add_argument(
            '--min-score-threshold',
            type=float,
            default=60.0,
            help='Seuil minimum de performance pour générer des recommandations (défaut: 60.0)'
        )
        parser.add_argument(
            '--days-back',
            type=int,
            default=30,
            help='Nombre de jours d\'historique à analyser (défaut: 30)'
        )
        parser.add_argument(
            '--max-recommendations',
            type=int,
            default=5,
            help='Nombre maximum de recommandations par équipe (défaut: 5)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulation sans sauvegarde en base'
        )
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Remplacer les recommandations existantes'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('💡 Début de la génération des recommandations RH'))
        
        team_hash = options.get('team_hash')
        min_threshold = options['min_score_threshold']
        days_back = options['days_back']
        max_recommendations = options['max_recommendations']
        dry_run = options['dry_run']
        overwrite = options['overwrite']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation activé - aucune sauvegarde'))
        
        # Période d'analyse
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        self.stdout.write(f'📅 Analyse des métriques depuis: {start_date}')
        self.stdout.write(f'🎯 Seuil de performance: {min_threshold}%')
        
        # Obtenir les métriques d'équipe à analyser
        metrics_query = TeamPerformanceMetrics.objects.filter(
            period_start__gte=start_date
        )
        
        if team_hash:
            metrics_query = metrics_query.filter(team_hash=team_hash)
        
        team_metrics = metrics_query.order_by('-created_at')
        
        if not team_metrics.exists():
            self.stdout.write(self.style.WARNING('⚠️  Aucune métrique d\'équipe trouvée'))
            return
        
        # Grouper par équipe (prendre les métriques les plus récentes)
        teams_data = {}
        for metric in team_metrics:
            if metric.team_hash not in teams_data:
                teams_data[metric.team_hash] = metric
        
        self.stdout.write(f'👥 {len(teams_data)} équipes à analyser')
        
        # Traiter chaque équipe
        total_recommendations = 0
        teams_processed = 0
        teams_with_recommendations = 0
        
        for team_hash, latest_metric in teams_data.items():
            try:
                recommendations = self._generate_team_recommendations(
                    latest_metric, min_threshold, max_recommendations
                )
                
                if recommendations:
                    teams_with_recommendations += 1
                    
                    if not dry_run:
                        saved_count = self._save_recommendations(
                            team_hash, recommendations, overwrite
                        )
                        total_recommendations += saved_count
                        
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'✅ Équipe {team_hash[:8]}: {saved_count} recommandations sauvegardées'
                            )
                        )
                    else:
                        total_recommendations += len(recommendations)
                        self.stdout.write(
                            self.style.SUCCESS(
                                f'🔍 Équipe {team_hash[:8]}: {len(recommendations)} recommandations générées (simulation)'
                            )
                        )
                        
                        # Afficher les recommandations en mode simulation
                        for i, rec in enumerate(recommendations[:3], 1):
                            self.stdout.write(f'   {i}. {rec["title"]} (Priorité: {rec["priority_level"]})')
                else:
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Équipe {team_hash[:8]}: performance satisfaisante, aucune recommandation')
                    )
                
                teams_processed += 1
                
            except Exception as e:
                logger.error(f'Erreur génération recommandations équipe {team_hash[:8]}: {e}')
                self.stdout.write(
                    self.style.ERROR(f'❌ Équipe {team_hash[:8]}: {str(e)}')
                )
        
        # Résumé final
        self.stdout.write('\n' + '='*60)
        self.stdout.write(f'📊 RÉSUMÉ GÉNÉRATION RECOMMANDATIONS:')
        self.stdout.write(f'   👥 Équipes traitées: {teams_processed}')
        self.stdout.write(f'   💡 Équipes avec recommandations: {teams_with_recommendations}')
        self.stdout.write(f'   📝 Total recommandations: {total_recommendations}')
        
        if teams_with_recommendations > 0:
            avg_rec_per_team = total_recommendations / teams_with_recommendations
            self.stdout.write(f'   📈 Moyenne par équipe: {avg_rec_per_team:.1f}')
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation - aucune donnée sauvegardée'))
        else:
            self.stdout.write(self.style.SUCCESS('💾 Recommandations sauvegardées en base'))
        
        self.stdout.write(self.style.SUCCESS('🎉 Génération des recommandations terminée'))

    def _generate_team_recommendations(self, team_metric, min_threshold, max_recommendations):
        """Générer des recommandations pour une équipe"""
        recommendations = []
        
        # Analyser la productivité
        if team_metric.productivity_score < min_threshold:
            recommendations.extend(self._get_productivity_recommendations(team_metric))
        
        # Analyser l'efficacité
        if team_metric.efficiency_score and team_metric.efficiency_score < min_threshold:
            recommendations.extend(self._get_efficiency_recommendations(team_metric))
        
        # Analyser la distribution de charge
        if (team_metric.workload_distribution_score and 
            team_metric.workload_distribution_score < min_threshold):
            recommendations.extend(self._get_workload_recommendations(team_metric))
        
        # Analyser le risque de burnout
        if team_metric.burnout_risk_score and team_metric.burnout_risk_score > 70:
            recommendations.extend(self._get_burnout_recommendations(team_metric))
        
        # Analyser les tâches en retard
        if team_metric.tasks_overdue > 0:
            recommendations.extend(self._get_overdue_recommendations(team_metric))
        
        # Trier par priorité et impact
        recommendations.sort(key=lambda x: (
            self._get_priority_weight(x['priority_level']),
            -x['expected_impact_score']
        ))
        
        return recommendations[:max_recommendations]

    def _get_productivity_recommendations(self, metric):
        """Recommandations pour améliorer la productivité"""
        recommendations = []
        
        if metric.productivity_score < 40:
            recommendations.append({
                'recommendation_type': 'productivity',
                'title': 'Restructuration complète des processus',
                'description': 'Revoir entièrement l\'organisation du travail et les méthodes de l\'équipe',
                'priority_level': 'urgent',
                'expected_impact_score': 85,
                'implementation_effort': 'high',
                'target_metrics': {'productivity_score': 70},
                'success_criteria': 'Augmentation de 30% de la productivité en 3 mois'
            })
        elif metric.productivity_score < 60:
            recommendations.append({
                'recommendation_type': 'productivity',
                'title': 'Optimisation des processus existants',
                'description': 'Identifier et éliminer les goulots d\'étranglement dans les processus actuels',
                'priority_level': 'high',
                'expected_impact_score': 70,
                'implementation_effort': 'medium',
                'target_metrics': {'productivity_score': 75},
                'success_criteria': 'Réduction de 20% du temps de cycle des tâches'
            })
        
        # Recommandation formation
        if metric.avg_completion_time and metric.avg_completion_time > 5:  # Plus de 5 jours en moyenne
            recommendations.append({
                'recommendation_type': 'training',
                'title': 'Formation aux outils de productivité',
                'description': 'Organiser des formations sur les outils et techniques d\'efficacité',
                'priority_level': 'medium',
                'expected_impact_score': 60,
                'implementation_effort': 'low',
                'target_metrics': {'avg_completion_time': 3},
                'success_criteria': 'Réduction de 40% du temps moyen de completion'
            })
        
        return recommendations

    def _get_efficiency_recommendations(self, metric):
        """Recommandations pour améliorer l'efficacité"""
        recommendations = []
        
        if metric.efficiency_score < 50:
            recommendations.append({
                'recommendation_type': 'efficiency',
                'title': 'Automatisation des tâches répétitives',
                'description': 'Identifier et automatiser les tâches manuelles récurrentes',
                'priority_level': 'high',
                'expected_impact_score': 80,
                'implementation_effort': 'medium',
                'target_metrics': {'efficiency_score': 75},
                'success_criteria': 'Automatisation de 50% des tâches répétitives'
            })
        
        recommendations.append({
            'recommendation_type': 'process',
            'title': 'Révision des workflows',
            'description': 'Analyser et optimiser les flux de travail pour réduire les temps morts',
            'priority_level': 'medium',
            'expected_impact_score': 65,
            'implementation_effort': 'medium',
            'target_metrics': {'efficiency_score': 70},
            'success_criteria': 'Réduction de 30% des temps d\'attente'
        })
        
        return recommendations

    def _get_workload_recommendations(self, metric):
        """Recommandations pour équilibrer la charge de travail"""
        recommendations = []
        
        if metric.workload_distribution_score < 40:
            recommendations.append({
                'recommendation_type': 'workload',
                'title': 'Rééquilibrage urgent des charges',
                'description': 'Redistribuer immédiatement les tâches pour équilibrer la charge de travail',
                'priority_level': 'urgent',
                'expected_impact_score': 90,
                'implementation_effort': 'low',
                'target_metrics': {'workload_distribution_score': 80},
                'success_criteria': 'Écart de charge < 20% entre membres'
            })
        
        recommendations.append({
            'recommendation_type': 'resource',
            'title': 'Analyse des compétences et réallocation',
            'description': 'Mapper les compétences et réallouer les tâches selon les expertises',
            'priority_level': 'medium',
            'expected_impact_score': 75,
            'implementation_effort': 'medium',
            'target_metrics': {'workload_distribution_score': 85},
            'success_criteria': 'Amélioration de 40% de l\'équilibrage des charges'
        })
        
        return recommendations

    def _get_burnout_recommendations(self, metric):
        """Recommandations pour réduire le risque de burnout"""
        recommendations = []
        
        if metric.burnout_risk_score > 85:
            recommendations.append({
                'recommendation_type': 'wellbeing',
                'title': 'Intervention immédiate anti-burnout',
                'description': 'Mise en place urgente de mesures de prévention du burnout',
                'priority_level': 'urgent',
                'expected_impact_score': 95,
                'implementation_effort': 'high',
                'target_metrics': {'burnout_risk_score': 60},
                'success_criteria': 'Réduction de 30% du score de risque en 1 mois'
            })
        elif metric.burnout_risk_score > 70:
            recommendations.append({
                'recommendation_type': 'wellbeing',
                'title': 'Programme de bien-être au travail',
                'description': 'Mettre en place des initiatives de bien-être et de gestion du stress',
                'priority_level': 'high',
                'expected_impact_score': 80,
                'implementation_effort': 'medium',
                'target_metrics': {'burnout_risk_score': 50},
                'success_criteria': 'Amélioration de 25% du bien-être équipe'
            })
        
        return recommendations

    def _get_overdue_recommendations(self, metric):
        """Recommandations pour gérer les retards"""
        recommendations = []
        
        if metric.tasks_overdue > 5:
            recommendations.append({
                'recommendation_type': 'planning',
                'title': 'Révision urgente de la planification',
                'description': 'Revoir la planification et prioriser les tâches en retard',
                'priority_level': 'urgent',
                'expected_impact_score': 85,
                'implementation_effort': 'low',
                'target_metrics': {'tasks_overdue': 2},
                'success_criteria': 'Réduction de 70% des tâches en retard'
            })
        elif metric.tasks_overdue > 2:
            recommendations.append({
                'recommendation_type': 'planning',
                'title': 'Amélioration du suivi des échéances',
                'description': 'Mettre en place un meilleur système de suivi et d\'alertes',
                'priority_level': 'medium',
                'expected_impact_score': 70,
                'implementation_effort': 'low',
                'target_metrics': {'tasks_overdue': 1},
                'success_criteria': 'Réduction de 50% des retards'
            })
        
        return recommendations

    def _get_priority_weight(self, priority_level):
        """Obtenir le poids numérique de la priorité pour le tri"""
        weights = {
            'urgent': 4,
            'high': 3,
            'medium': 2,
            'low': 1
        }
        return weights.get(priority_level, 0)

    def _save_recommendations(self, team_hash, recommendations, overwrite):
        """Sauvegarder les recommandations en base"""
        saved_count = 0
        
        if overwrite:
            # Supprimer les recommandations existantes en attente
            TeamOptimizationRecommendation.objects.filter(
                team_hash=team_hash,
                status='pending'
            ).delete()
        
        for rec_data in recommendations:
            # Vérifier si une recommandation similaire existe déjà
            existing = TeamOptimizationRecommendation.objects.filter(
                team_hash=team_hash,
                recommendation_type=rec_data['recommendation_type'],
                title=rec_data['title'],
                status='pending'
            ).exists()
            
            if not existing or overwrite:
                TeamOptimizationRecommendation.objects.create(
                    team_hash=team_hash,
                    recommendation_date=timezone.now().date(),
                    **rec_data
                )
                saved_count += 1
        
        return saved_count
