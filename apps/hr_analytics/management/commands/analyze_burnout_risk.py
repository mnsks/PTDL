from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Q
from datetime import datetime, timedelta
import logging

from apps.hr_analytics.services import BurnoutAnalysisService, HRDashboardService
from apps.hr_analytics.models import HRDashboardSettings, BurnoutRiskAssessment, WorkloadAnalysis
from apps.users.models import UserProfile
from apps.tasks.models import Task, WorkLog

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Analyse le risque de burnout pour tous les utilisateurs actifs'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=int,
            help='ID utilisateur spécifique à analyser (optionnel)'
        )
        parser.add_argument(
            '--days-back',
            type=int,
            default=30,
            help='Nombre de jours d\'historique à analyser (défaut: 30)'
        )
        parser.add_argument(
            '--min-activity',
            type=int,
            default=5,
            help='Nombre minimum d\'activités pour déclencher l\'analyse (défaut: 5)'
        )
        parser.add_argument(
            '--force-all',
            action='store_true',
            help='Forcer l\'analyse pour tous les utilisateurs, même inactifs'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulation sans sauvegarde en base'
        )
        parser.add_argument(
            '--alert-threshold',
            type=float,
            default=70.0,
            help='Seuil de score pour déclencher une alerte (défaut: 70.0)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🔍 Début de l\'analyse du risque de burnout'))
        
        user_id = options.get('user_id')
        days_back = options['days_back']
        min_activity = options['min_activity']
        force_all = options['force_all']
        dry_run = options['dry_run']
        alert_threshold = options['alert_threshold']
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation activé - aucune sauvegarde'))
        
        # Obtenir les paramètres
        try:
            settings = HRDashboardSettings.objects.first()
            if settings:
                alert_threshold = settings.burnout_risk_threshold
            else:
                self.stdout.write(self.style.WARNING('⚠️  Configuration RH non trouvée, utilisation des défauts'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Erreur configuration: {e}'))
        
        # Définir la période d'analyse
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        self.stdout.write(f'📅 Période d\'analyse: {start_date} à {end_date}')
        self.stdout.write(f'🚨 Seuil d\'alerte: {alert_threshold}%')
        
        # Obtenir les utilisateurs à analyser
        users_to_analyze = self._get_users_to_analyze(
            user_id, start_date, end_date, min_activity, force_all
        )
        
        if not users_to_analyze:
            self.stdout.write(self.style.WARNING('⚠️  Aucun utilisateur à analyser'))
            return
        
        self.stdout.write(f'👤 {len(users_to_analyze)} utilisateurs à analyser')
        
        # Traiter chaque utilisateur
        success_count = 0
        error_count = 0
        high_risk_count = 0
        alerts_sent = 0
        
        for user_data in users_to_analyze:
            try:
                result = self._process_user_burnout(
                    user_data, start_date, end_date, alert_threshold, dry_run
                )
                
                if result:
                    success_count += 1
                    if result.get('high_risk'):
                        high_risk_count += 1
                    if result.get('alert_sent'):
                        alerts_sent += 1
                    
                    risk_level = result.get('risk_level', 'unknown')
                    score = result.get('score', 0)
                    
                    if risk_level in ['high', 'severe']:
                        self.stdout.write(
                            self.style.ERROR(f'🚨 Utilisateur {user_data["hash"][:8]}: {risk_level.upper()} ({score}%)')
                        )
                    elif risk_level == 'moderate':
                        self.stdout.write(
                            self.style.WARNING(f'⚠️  Utilisateur {user_data["hash"][:8]}: {risk_level} ({score}%)')
                        )
                    else:
                        self.stdout.write(
                            self.style.SUCCESS(f'✅ Utilisateur {user_data["hash"][:8]}: {risk_level} ({score}%)')
                        )
                else:
                    error_count += 1
                    
            except Exception as e:
                error_count += 1
                logger.error(f'Erreur utilisateur {user_data["hash"][:8]}: {e}')
                self.stdout.write(
                    self.style.ERROR(f'❌ Utilisateur {user_data["hash"][:8]}: {str(e)}')
                )
        
        # Résumé final
        self.stdout.write('\n' + '='*60)
        self.stdout.write(f'📊 RÉSUMÉ ANALYSE BURNOUT:')
        self.stdout.write(f'   ✅ Analyses réussies: {success_count}')
        self.stdout.write(f'   ❌ Erreurs: {error_count}')
        self.stdout.write(f'   🚨 Utilisateurs à risque élevé: {high_risk_count}')
        self.stdout.write(f'   📧 Alertes envoyées: {alerts_sent}')
        self.stdout.write(f'   📈 Total traité: {success_count + error_count}')
        
        if high_risk_count > 0:
            self.stdout.write(
                self.style.ERROR(f'⚠️  ATTENTION: {high_risk_count} utilisateurs nécessitent une intervention!')
            )
        
        if dry_run:
            self.stdout.write(self.style.WARNING('⚠️  Mode simulation - aucune donnée sauvegardée'))
        else:
            self.stdout.write(self.style.SUCCESS('💾 Analyses sauvegardées en base'))
        
        self.stdout.write(self.style.SUCCESS('🎉 Analyse du burnout terminée'))

    def _get_users_to_analyze(self, user_id, start_date, end_date, min_activity, force_all):
        """Obtenir la liste des utilisateurs à analyser"""
        users = []
        
        if user_id:
            # Utilisateur spécifique
            try:
                user = UserProfile.objects.get(user__id=user_id)
                users.append({
                    'id': user.user.id,
                    'hash': BurnoutAnalysisService.generate_user_hash(user.user.id),
                    'username': user.user.username,
                    'role': user.role
                })
            except UserProfile.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'❌ Utilisateur {user_id} non trouvé'))
                return []
        else:
            # Tous les utilisateurs actifs
            if force_all:
                active_users = UserProfile.objects.filter(user__is_active=True)
            else:
                # Utilisateurs avec activité récente
                recent_activity_users = UserProfile.objects.filter(
                    user__is_active=True,
                    user__task_assignments__created_at__gte=start_date
                ).distinct()
                
                # Filtrer par nombre minimum d'activités
                active_users = []
                for user_profile in recent_activity_users:
                    activity_count = Task.objects.filter(
                        assigned_to=user_profile.user,
                        created_at__gte=start_date
                    ).count()
                    
                    worklog_count = WorkLog.objects.filter(
                        user=user_profile.user,
                        date__gte=start_date
                    ).count()
                    
                    total_activity = activity_count + worklog_count
                    
                    if total_activity >= min_activity:
                        active_users.append(user_profile)
                    else:
                        self.stdout.write(
                            f'⏭️  Utilisateur {user_profile.user.username}: activité insuffisante ({total_activity} < {min_activity})'
                        )
            
            for user_profile in active_users:
                users.append({
                    'id': user_profile.user.id,
                    'hash': BurnoutAnalysisService.generate_user_hash(user_profile.user.id),
                    'username': user_profile.user.username,
                    'role': user_profile.role
                })
        
        return users

    def _process_user_burnout(self, user_data, start_date, end_date, alert_threshold, dry_run):
        """Analyser le risque de burnout pour un utilisateur"""
        try:
            # Calculer l'analyse de charge de travail
            workload_data = BurnoutAnalysisService.analyze_user_workload(
                user_data['hash'],
                start_date,
                end_date
            )
            
            if not workload_data:
                self.stdout.write(f'   ⚠️  Pas de données de charge pour {user_data["username"]}')
                return None
            
            # Calculer l'évaluation du risque de burnout
            burnout_data = BurnoutAnalysisService.assess_burnout_risk(
                user_data['hash'],
                workload_data
            )
            
            if not burnout_data:
                self.stdout.write(f'   ⚠️  Impossible de calculer le risque pour {user_data["username"]}')
                return None
            
            result = {
                'risk_level': burnout_data.get('risk_level', 'unknown'),
                'score': burnout_data.get('overall_score', 0),
                'high_risk': burnout_data.get('overall_score', 0) >= alert_threshold,
                'alert_sent': False
            }
            
            if not dry_run:
                # Sauvegarder l'analyse de charge
                workload_obj, created = WorkloadAnalysis.objects.update_or_create(
                    user_hash=user_data['hash'],
                    analysis_date=end_date,
                    defaults=workload_data
                )
                
                # Sauvegarder l'évaluation burnout
                burnout_obj, created = BurnoutRiskAssessment.objects.update_or_create(
                    user_hash=user_data['hash'],
                    assessment_date=end_date,
                    defaults=burnout_data
                )
                
                # Envoyer une alerte si nécessaire
                if result['high_risk']:
                    try:
                        alert_sent = self._send_burnout_alert(user_data, burnout_data)
                        result['alert_sent'] = alert_sent
                    except Exception as e:
                        logger.error(f'Erreur envoi alerte pour {user_data["username"]}: {e}')
            
            return result
            
        except Exception as e:
            logger.error(f'Erreur analyse burnout {user_data["username"]}: {e}')
            raise e

    def _send_burnout_alert(self, user_data, burnout_data):
        """Envoyer une alerte pour risque de burnout élevé"""
        try:
            # Obtenir les paramètres de notification
            settings = HRDashboardSettings.objects.first()
            if not settings or not settings.enable_alerts:
                return False
            
            # Créer une notification dans le système
            from apps.notifications.models import Notification
            
            risk_level = burnout_data.get('risk_level', 'unknown')
            score = burnout_data.get('overall_score', 0)
            
            message = f"Risque de burnout {risk_level.upper()} détecté pour l'utilisateur {user_data['hash'][:8]} (score: {score}%)"
            
            # Notification pour les admins/RH
            admin_users = UserProfile.objects.filter(
                role__in=['ADMIN', 'LEAD'],
                user__is_active=True
            )
            
            for admin in admin_users:
                Notification.objects.create(
                    user=admin.user,
                    title="Alerte Burnout",
                    message=message,
                    notification_type="alert",
                    priority="high"
                )
            
            self.stdout.write(f'   📧 Alerte envoyée pour {user_data["username"]}')
            return True
            
        except Exception as e:
            logger.error(f'Erreur envoi alerte: {e}')
            return False

    def _log_burnout_details(self, burnout_data):
        """Afficher les détails de l'analyse burnout"""
        factors = [
            ('Charge travail', burnout_data.get('workload_score', 0)),
            ('Pression temps', burnout_data.get('time_pressure_score', 0)),
            ('Clarté rôle', burnout_data.get('role_clarity_score', 0)),
            ('Autonomie', burnout_data.get('autonomy_score', 0)),
            ('Support social', burnout_data.get('social_support_score', 0)),
            ('Équilibre vie', burnout_data.get('work_life_balance_score', 0))
        ]
        
        for factor, score in factors:
            if score > 70:
                self.stdout.write(f'      🔴 {factor}: {score}%')
            elif score > 50:
                self.stdout.write(f'      🟡 {factor}: {score}%')
            else:
                self.stdout.write(f'      🟢 {factor}: {score}%')
