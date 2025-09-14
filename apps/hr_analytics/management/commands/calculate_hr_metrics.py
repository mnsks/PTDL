from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, timedelta
import logging

from apps.hr_analytics.services import HRDashboardService, TeamMetricsService, BurnoutAnalysisService
from apps.hr_analytics.models import HRDashboardSettings, TeamPerformanceMetrics
from apps.tasks.models import Team
from apps.users.models import UserProfile

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Calcule les métriques RH pour toutes les équipes'

    def add_arguments(self, parser):
        parser.add_argument(
            '--period-days',
            type=int,
            default=30,
            help='Nombre de jours pour la période d\'analyse (défaut: 30)'
        )
        parser.add_argument(
            '--team-hash',
            type=str,
            help='Hash d\'équipe spécifique à analyser (optionnel)'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Forcer le recalcul même si des métriques récentes existent'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulation sans sauvegarde en base'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🚀 Début du calcul des métriques RH'))
        
        period_days = options['period_days']
        team_hash = options.get('team_hash')
        force = options['force']
        dry_run = options['dry_run']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation activé - aucune sauvegarde'))
        
        # Obtenir les paramètres
        try:
            settings = HRDashboardSettings.objects.first()
            if not settings:
                self.stdout.write(self.style.WARNING('⚠️  Configuration RH non trouvée, utilisation des défauts'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Erreur configuration: {e}'))
            return
        
        # Définir la période d'analyse
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=period_days)
        
        self.stdout.write(f'📅 Période: {start_date} à {end_date} ({period_days} jours)')
        
        # Obtenir les équipes à analyser
        teams_to_analyze = self._get_teams_to_analyze(team_hash, start_date, end_date, force)
        
        if not teams_to_analyze:
            self.stdout.write(self.style.WARNING('⚠️  Aucune équipe à analyser'))
            return
        
        self.stdout.write(f'👥 {len(teams_to_analyze)} équipes à analyser')
        
        # Traiter chaque équipe
        success_count = 0
        error_count = 0
        
        for team_data in teams_to_analyze:
            try:
                result = self._process_team(team_data, start_date, end_date, dry_run)
                if result:
                    success_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Équipe {team_data["hash"][:8]}: métriques calculées')
                    )
                else:
                    error_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'❌ Équipe {team_data["hash"][:8]}: échec du calcul')
                    )
            except Exception as e:
                error_count += 1
                logger.error(f'Erreur équipe {team_data["hash"][:8]}: {e}')
                self.stdout.write(
                    self.style.ERROR(f'❌ Équipe {team_data["hash"][:8]}: {str(e)}')
                )
        
        # Résumé final
        self.stdout.write('\n' + '='*50)
        self.stdout.write(f'📊 RÉSUMÉ:')
        self.stdout.write(f'   ✅ Succès: {success_count}')
        self.stdout.write(f'   ❌ Erreurs: {error_count}')
        self.stdout.write(f'   📈 Total traité: {success_count + error_count}')
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation - aucune donnée sauvegardée'))
        else:
            self.stdout.write(self.style.SUCCESS('💾 Données sauvegardées en base'))
        
        self.stdout.write(self.style.SUCCESS('🎉 Calcul des métriques RH terminé'))

    def _get_teams_to_analyze(self, team_hash, start_date, end_date, force):
        """Obtenir la liste des équipes à analyser"""
        teams = []
        
        if team_hash:
            # Équipe spécifique
            try:
                team = Team.objects.get(id=team_hash)  # Assuming team_hash is actually team ID
                teams.append({
                    'hash': TeamMetricsService.generate_team_hash(team.id),
                    'id': team.id,
                    'name': team.name,
                    'size': team.members.count()
                })
            except Team.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'❌ Équipe {team_hash} non trouvée'))
                return []
        else:
            # Toutes les équipes actives
            active_teams = Team.objects.filter(
                members__isnull=False
            ).distinct()
            
            for team in active_teams:
                team_hash_generated = TeamMetricsService.generate_team_hash(team.id)
                
                # Vérifier si des métriques récentes existent
                if not force:
                    recent_metrics = TeamPerformanceMetrics.objects.filter(
                        team_hash=team_hash_generated,
                        period_start__gte=start_date,
                        period_end__lte=end_date
                    ).exists()
                    
                    if recent_metrics:
                        self.stdout.write(f'⏭️  Équipe {team_hash_generated[:8]}: métriques récentes trouvées, ignorée')
                        continue
                
                teams.append({
                    'hash': team_hash_generated,
                    'id': team.id,
                    'name': team.name,
                    'size': team.members.count()
                })
        
        return teams

    def _process_team(self, team_data, start_date, end_date, dry_run):
        """Traiter une équipe spécifique"""
        try:
            # Calculer les métriques
            metrics_data = TeamMetricsService.calculate_team_metrics(
                team_data['hash'],
                start_date,
                end_date
            )
            
            if not metrics_data:
                return False
            
            # Ajouter les données de base
            metrics_data.update({
                'team_hash': team_data['hash'],
                'team_size': team_data['size'],
                'period_start': start_date,
                'period_end': end_date
            })
            
            if not dry_run:
                # Créer ou mettre à jour les métriques
                metric_obj, created = TeamPerformanceMetrics.objects.update_or_create(
                    team_hash=team_data['hash'],
                    period_start=start_date,
                    period_end=end_date,
                    defaults=metrics_data
                )
                
                if created:
                    self.stdout.write(f'   📝 Nouvelles métriques créées')
                else:
                    self.stdout.write(f'   🔄 Métriques mises à jour')
            else:
                self.stdout.write(f'   🔍 Métriques calculées (simulation)')
                self.stdout.write(f'      Productivité: {metrics_data.get("productivity_score", "N/A")}%')
                self.stdout.write(f'      Tâches terminées: {metrics_data.get("tasks_completed", "N/A")}')
            
            return True
            
        except Exception as e:
            logger.error(f'Erreur traitement équipe {team_data["hash"][:8]}: {e}')
            raise e

    def _log_metrics_summary(self, metrics_data):
        """Afficher un résumé des métriques calculées"""
        summary_items = [
            ('Productivité', f'{metrics_data.get("productivity_score", "N/A")}%'),
            ('Efficacité', f'{metrics_data.get("efficiency_score", "N/A")}%'),
            ('Tâches terminées', metrics_data.get("tasks_completed", "N/A")),
            ('Heures/membre', f'{metrics_data.get("avg_hours_per_member", "N/A")}h'),
            ('Risque burnout', f'{metrics_data.get("burnout_risk_score", "N/A")}%')
        ]
        
        for label, value in summary_items:
            self.stdout.write(f'      {label}: {value}')
