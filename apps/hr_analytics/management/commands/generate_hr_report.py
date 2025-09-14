from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.hr_analytics.models import TeamPerformanceMetrics, WorkloadAnalysis, BurnoutRiskAssessment, PerformanceTrend
from apps.feedback.models import TaskFeedback
from django.contrib.auth import get_user_model
from django.conf import settings
import os
from datetime import timedelta
from django.template.loader import render_to_string
import tempfile

# PDF generation (WeasyPrint preferred, fallback to ReportLab if unavailable)
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except ImportError:
    WEASYPRINT_AVAILABLE = False

class Command(BaseCommand):
    help = 'Génère un rapport mensuel RH (PDF et HTML) pour les équipes et membres, base pour les primes.'

    def add_arguments(self, parser):
        parser.add_argument('--mois', type=int, help='Mois du rapport (1-12), défaut = mois courant')
        parser.add_argument('--annee', type=int, help='Année du rapport, défaut = année courante')
        parser.add_argument('--output', type=str, help='Chemin de sortie du PDF (défaut: media/hr_reports/)')

    def handle(self, *args, **options):
        mois = options.get('mois') or timezone.now().month
        annee = options.get('annee') or timezone.now().year
        output_dir = options.get('output') or os.path.join(settings.MEDIA_ROOT, 'hr_reports')
        os.makedirs(output_dir, exist_ok=True)
        date_debut = timezone.datetime(annee, mois, 1, tzinfo=timezone.get_current_timezone())
        if mois == 12:
            date_fin = timezone.datetime(annee+1, 1, 1, tzinfo=timezone.get_current_timezone())
        else:
            date_fin = timezone.datetime(annee, mois+1, 1, tzinfo=timezone.get_current_timezone())

        # Collecte des données
        equipes = TeamPerformanceMetrics.objects.filter(period_start__gte=date_debut, period_end__lt=date_fin)
        workloads = WorkloadAnalysis.objects.filter(analysis_date__gte=date_debut, analysis_date__lt=date_fin)
        burnouts = BurnoutRiskAssessment.objects.filter(assessment_date__gte=date_debut, assessment_date__lt=date_fin)
        trends = PerformanceTrend.objects.filter(date__gte=date_debut, date__lt=date_fin)
        feedbacks = TaskFeedback.objects.filter(created_at__gte=date_debut, created_at__lt=date_fin)
        User = get_user_model()
        users = User.objects.filter(is_active=True)

        # Récupérer le mapping hash -> nom d'équipe
        from apps.users.models import Team
        team_hash_to_name = {}
        for team in Team.objects.all():
            from apps.hr_analytics.services import AnonymizationService
            team_hash = AnonymizationService.hash_team(team.id)
            team_hash_to_name[team_hash] = team.name

        # Calcul score pondéré et prime estimée pour chaque utilisateur
        user_scores = {}
        PRIME_BASE = 1000  # Exemple, à ajuster selon politique RH
        for user in users:
            # Exemple de récupération de scores (à adapter selon modèles réels)
            perf = 0
            feedback = 0
            presence = 0
            # Recherche des scores dans les métriques d'équipe ou feedbacks
            # (Remplacer par la logique réelle de calcul)
            for eq in equipes:
                if hasattr(eq, 'team_members') and user in eq.team_members.all():
                    perf = eq.productivity_score or 0
            feedback = feedbacks.filter(target_user=user).count() * 5  # 5 pts par feedback reçu
            # Présence fictive (à remplacer par présence réelle)
            presence = 100  # 100% présent
            score_pondere = round(perf * 0.5 + feedback * 0.3 + presence * 0.2, 2)
            prime = round(PRIME_BASE * (score_pondere / 100), 2)
            user_scores[user.id] = {
                'score_pondere': score_pondere,
                'prime': prime,
            }
        # Préparation du contexte pour le template
        context = {
            'mois': mois,
            'annee': annee,
            'date_debut': date_debut,
            'date_fin': date_fin,
            'equipes': equipes,
            'workloads': workloads,
            'burnouts': burnouts,
            'trends': trends,
            'feedbacks': feedbacks,
            'users': users,
            'user_scores': user_scores,
            'team_names': team_hash_to_name,
        }

        # Génération HTML
        html_content = render_to_string('hr_analytics/rapport_mensuel.html', context)
        pdf_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.pdf")
        html_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.html")
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_content)

        # Génération PDF
        if WEASYPRINT_AVAILABLE:
            HTML(string=html_content).write_pdf(pdf_path)
            self.stdout.write(self.style.SUCCESS(f"PDF généré: {pdf_path}"))
        else:
            self.stdout.write(self.style.WARNING("WeasyPrint non disponible. Seul le HTML a été généré."))
        self.stdout.write(self.style.SUCCESS(f"HTML généré: {html_path}"))
