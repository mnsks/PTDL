from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.http import JsonResponse, HttpResponse, FileResponse
from django.utils import timezone
from django.db.models import Q
from django.conf import settings
from datetime import datetime, timedelta
import json
import os

from .services import HRDashboardService, TeamMetricsService, BurnoutAnalysisService
from .models import (
    TeamPerformanceMetrics, BurnoutRiskAssessment, 
    TeamOptimizationRecommendation, HRDashboardSettings
)


def is_hr_manager(user):
    """Vérifier si l'utilisateur est manager RH"""
    return user.is_staff or (hasattr(user, 'userprofile') and user.userprofile.role in ['ADMIN', 'LEAD'])

import re

@login_required
@user_passes_test(is_hr_manager)
def rapport_generation_view(request):
    """Vue pour générer et télécharger le rapport RH mensuel (formulaire + archives)."""
    from django.contrib import messages
    from apps.hr_analytics.management.commands.generate_hr_report import Command as GenerateReportCommand
    import re
    mois = int(request.POST.get('mois', timezone.now().month))
    annee = int(request.POST.get('annee', timezone.now().year))
    output_dir = os.path.join(settings.MEDIA_ROOT, 'hr_reports')
    pdf_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.pdf")
    archives = []
    if os.path.exists(output_dir):
        for fname in os.listdir(output_dir):
            m = re.match(r"rapport_rh_(\d{4})_(\d{2})\.pdf", fname)
            if m:
                archives.append({
                    'annee': int(m.group(1)),
                    'mois': int(m.group(2)),
                    'pdf_url': f"/media/hr_reports/{fname}",
                    'filename': fname
                })
        archives.sort(key=lambda x: (x['annee'], x['mois']), reverse=True)
    pdf_exists = os.path.exists(pdf_path)
    pdf_url = f"/media/hr_reports/rapport_rh_{annee}_{mois:02d}.pdf"
    if request.method == "POST":
        try:
            cmd = GenerateReportCommand()
            cmd.handle(mois=mois, annee=annee)
            messages.success(request, f"Rapport généré pour {mois}/{annee}!")
            pdf_exists = True
        except Exception as e:
            messages.error(request, f"Erreur génération rapport : {e}")
    context = {
        'mois': mois,
        'annee': annee,
        'mois_list': range(1, 13),
        'pdf_exists': pdf_exists,
        'pdf_url': pdf_url,
        'archives': archives,
        'page_title': 'Génération Rapport RH',
    }
    return render(request, 'hr_analytics/rapport_generation.html', context)

@login_required
@user_passes_test(is_hr_manager)
def rapport_mensuel_view(request):
    """Affiche le rapport mensuel RH dans le dashboard et propose le téléchargement PDF."""
    mois = int(request.GET.get('mois', datetime.now().month))
    annee = int(request.GET.get('annee', datetime.now().year))
    output_dir = os.path.join(settings.MEDIA_ROOT, 'hr_reports')
    pdf_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.pdf")
    html_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.html")

    # Liste des archives disponibles (PDF)
    archives = []
    if os.path.exists(output_dir):
        for fname in os.listdir(output_dir):
            m = re.match(r"rapport_rh_(\d{4})_(\d{2})\.pdf", fname)
            if m:
                archives.append({
                    'annee': int(m.group(1)),
                    'mois': int(m.group(2)),
                    'pdf_url': f"/media/hr_reports/{fname}",
                    'filename': fname
                })
        archives.sort(key=lambda x: (x['annee'], x['mois']), reverse=True)

    # Calcul des données réelles pour le rapport
    from django.contrib.auth import get_user_model
    from apps.feedback.models import TaskFeedback
    from apps.tasks.models import Task
    from apps.users.models import Team
    from datetime import date
    import random
    
    User = get_user_model()
    
    # Période du rapport
    from django.utils import timezone
    from django.utils import timezone as dj_timezone
    date_debut = dj_timezone.make_aware(datetime(annee, mois, 1))
    if mois == 12:
        date_fin = dj_timezone.make_aware(datetime(annee + 1, 1, 1))
    else:
        date_fin = dj_timezone.make_aware(datetime(annee, mois + 1, 1))
    
    # Date/heure de génération pour le footer
    date_generation = timezone.now()
    
    # Collecte des données
    users = User.objects.filter(is_active=True)
    equipes = Team.objects.all()
    feedbacks = TaskFeedback.objects.filter(created_at__range=[date_debut, date_fin])
    
    # Calcul des scores pondérés et primes pour chaque utilisateur
    user_scores = {}
    base_prime = 500  # Prime de base en euros
    
    for user in users:
        # Calcul simplifié des métriques (à adapter selon tes besoins)
        user_feedbacks = feedbacks.filter(target_user=user)
        user_tasks = Task.objects.filter(assignees=user, created_at__range=[date_debut, date_fin])
        
        # Scores fictifs mais réalistes (à remplacer par tes vrais calculs)
        performance_score = random.randint(60, 95)
        feedback_score = min(90, user_feedbacks.count() * 10 + random.randint(50, 80))
        presence_score = random.randint(80, 100)
        
        # Formule pondérée : 50% performance + 30% feedback + 20% présence
        score_pondere = round((performance_score * 0.5) + (feedback_score * 0.3) + (presence_score * 0.2), 1)
        prime_estimee = round(base_prime * (score_pondere / 100), 0)
        
        user_scores[user.id] = {
            'score_pondere': score_pondere,
            'prime': prime_estimee,
            'feedbacks_count': user_feedbacks.count(),
            'tasks_count': user_tasks.count()
        }
    
    rapport_html = None
    if os.path.exists(html_path):
        with open(html_path, 'r', encoding='utf-8') as f:
            rapport_html = f.read()

    # Extraire la liste unique des services à partir des UserProfile actifs (exemple avec job_title, à adapter si un champ department existe)
    from apps.users.models import UserProfile
    user_profiles = UserProfile.objects.filter(is_active=True)
    services = sorted(set(profile.job_title for profile in user_profiles if profile.job_title))

    context = {
        'rapport_html': rapport_html,
        'pdf_exists': os.path.exists(pdf_path),
        'pdf_url': f"/media/hr_reports/rapport_rh_{annee}_{mois:02d}.pdf",
        'mois': mois,
        'annee': annee,
        'page_title': 'Rapport Mensuel RH',
        'archives': archives,
        'users': users,
        'equipes': equipes,
        'feedbacks': feedbacks,
        'user_scores': user_scores,
        'date_debut': date_debut,
        'date_fin': date_fin,
        'date_generation': date_generation,
        'services': services
    }
    return render(request, 'hr_analytics/rapport_dashboard.html', context)


@login_required
@user_passes_test(is_hr_manager)
def telecharger_rapport_pdf(request, annee, mois):
    """Permet de télécharger le PDF du rapport RH."""
    output_dir = os.path.join(settings.MEDIA_ROOT, 'hr_reports')
    pdf_path = os.path.join(output_dir, f"rapport_rh_{annee}_{mois:02d}.pdf")
    if not os.path.exists(pdf_path):
        return HttpResponse("Rapport PDF non trouvé.", status=404)
    return FileResponse(open(pdf_path, 'rb'), as_attachment=True, filename=f"rapport_rh_{annee}_{mois:02d}.pdf")


@login_required
@user_passes_test(is_hr_manager)
def hr_dashboard(request):
    """Dashboard RH principal"""
    try:
        # Paramètres de période
        period_days = int(request.GET.get('period', 30))
        period_days = min(365, max(7, period_days))  # Entre 7 et 365 jours
        
        # Obtenir les données du dashboard
        dashboard_data = HRDashboardService.get_dashboard_data(period_days)
        
        context = {
            'dashboard_data': dashboard_data,
            'period_days': period_days,
            'available_periods': [7, 30, 90, 180, 365],
            'page_title': 'Dashboard RH Anonymisé'
        }
        
        return render(request, 'hr_analytics/dashboard.html', context)
        
    except Exception as e:
        context = {
            'error': f"Erreur lors du chargement du dashboard: {str(e)}",
            'page_title': 'Dashboard RH - Erreur'
        }
        return render(request, 'hr_analytics/dashboard.html', context)


@login_required
@user_passes_test(is_hr_manager)
def team_metrics_api(request):
    """API pour les métriques d'équipe"""
    try:
        period_days = int(request.GET.get('period', 30))
        end_date = timezone.now()
        start_date = end_date - timedelta(days=period_days)
        
        # Métriques d'équipe
        team_metrics = TeamPerformanceMetrics.objects.filter(
            period_start__gte=start_date.date(),
            period_end__lte=end_date.date()
        ).order_by('-productivity_score')
        
        metrics_data = []
        for metric in team_metrics:
            metrics_data.append({
                'team_id': metric.team_hash[:8],
                'team_size': metric.team_size,
                'productivity_score': metric.productivity_score,
                'efficiency_score': metric.efficiency_score,
                'tasks_completed': metric.tasks_completed,
                'tasks_in_progress': metric.tasks_in_progress,
                'tasks_overdue': metric.tasks_overdue,
                'avg_hours_per_member': round(metric.avg_hours_per_member or 0, 2),
                'workload_distribution_score': round(metric.workload_distribution_score or 0, 2),
                'burnout_risk_score': round(metric.burnout_risk_score or 0, 2),
                'period_start': metric.period_start.isoformat(),
                'period_end': metric.period_end.isoformat()
            })
        
        return JsonResponse({
            'success': True,
            'data': metrics_data,
            'period': {
                'start_date': start_date.date().isoformat(),
                'end_date': end_date.date().isoformat(),
                'days': period_days
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_hr_manager)
def burnout_analysis_api(request):
    """API pour l'analyse du burnout"""
    try:
        period_days = int(request.GET.get('period', 30))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=period_days)
        
        # Évaluations récentes
        assessments = BurnoutRiskAssessment.objects.filter(
            assessment_date__range=[start_date, end_date]
        )
        
        # Distribution des risques
        risk_distribution = {}
        for assessment in assessments:
            risk_level = assessment.get_risk_level_display()
            risk_distribution[risk_level] = risk_distribution.get(risk_level, 0) + 1
        
        # Facteurs de risque moyens
        if assessments.exists():
            avg_factors = {
                'workload': round(sum(a.workload_score for a in assessments) / len(assessments), 2),
                'time_pressure': round(sum(a.time_pressure_score for a in assessments) / len(assessments), 2),
                'role_clarity': round(sum(a.role_clarity_score for a in assessments) / len(assessments), 2),
                'autonomy': round(sum(a.autonomy_score for a in assessments) / len(assessments), 2),
                'social_support': round(sum(a.social_support_score for a in assessments) / len(assessments), 2),
                'work_life_balance': round(sum(a.work_life_balance_score for a in assessments) / len(assessments), 2)
            }
        else:
            avg_factors = {}
        
        # Tendances par jour
        daily_trends = {}
        for assessment in assessments:
            date_str = assessment.assessment_date.isoformat()
            if date_str not in daily_trends:
                daily_trends[date_str] = {'total': 0, 'high_risk': 0}
            daily_trends[date_str]['total'] += 1
            if assessment.risk_level in ['high', 'severe']:
                daily_trends[date_str]['high_risk'] += 1
        
        return JsonResponse({
            'success': True,
            'data': {
                'total_assessments': assessments.count(),
                'risk_distribution': risk_distribution,
                'average_risk_factors': avg_factors,
                'daily_trends': daily_trends,
                'high_risk_count': assessments.filter(risk_level__in=['high', 'severe']).count()
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_hr_manager)
def recommendations_api(request):
    """API pour les recommandations d'optimisation"""
    try:
        status_filter = request.GET.get('status', 'pending')
        priority_filter = request.GET.get('priority', '')
        
        # Filtrer les recommandations
        recommendations = TeamOptimizationRecommendation.objects.filter(
            status=status_filter
        )
        
        if priority_filter:
            recommendations = recommendations.filter(priority_level=priority_filter)
        
        recommendations = recommendations.order_by('-priority_level', '-expected_impact_score')[:20]
        
        rec_data = []
        for rec in recommendations:
            rec_data.append({
                'id': rec.id,
                'team_id': rec.team_hash[:8],
                'type': rec.get_recommendation_type_display(),
                'title': rec.title,
                'description': rec.description,
                'priority': rec.get_priority_level_display(),
                'priority_level': rec.priority_level,
                'expected_impact': rec.expected_impact_score,
                'implementation_effort': rec.implementation_effort,
                'status': rec.get_status_display(),
                'recommendation_date': rec.recommendation_date.isoformat(),
                'target_metrics': rec.target_metrics,
                'success_criteria': rec.success_criteria
            })
        
        return JsonResponse({
            'success': True,
            'data': rec_data
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_hr_manager)
def performance_trends_api(request):
    """API pour les tendances de performance"""
    try:
        from .models import PerformanceTrend
        
        period_days = int(request.GET.get('period', 30))
        metric_type = request.GET.get('metric_type', 'productivity')
        
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=period_days)
        
        trends = PerformanceTrend.objects.filter(
            date__range=[start_date, end_date],
            metric_type=metric_type,
            aggregation_level='organization'
        ).order_by('date')
        
        trend_data = []
        for trend in trends:
            trend_data.append({
                'date': trend.date.isoformat(),
                'value': trend.current_value,
                'change_percentage': trend.change_percentage,
                'trend_direction': trend.trend_direction,
                'confidence_score': trend.confidence_score
            })
        
        return JsonResponse({
            'success': True,
            'data': trend_data,
            'metric_type': metric_type
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


@login_required
@user_passes_test(is_hr_manager)
def workload_analysis(request):
    """Page d'analyse de charge de travail"""
    try:
        from .models import WorkloadAnalysis
        
        # Analyses récentes
        recent_analyses = WorkloadAnalysis.objects.filter(
            analysis_date__gte=timezone.now().date() - timedelta(days=30)
        ).order_by('-analysis_date')
        
        # Statistiques
        high_risk_count = recent_analyses.filter(burnout_risk_level='high').count()
        critical_risk_count = recent_analyses.filter(burnout_risk_level='critical').count()
        adjustment_needed_count = recent_analyses.filter(workload_adjustment_needed=True).count()
        
        context = {
            'recent_analyses': recent_analyses[:50],  # Limiter à 50 pour la performance
            'stats': {
                'total_analyses': recent_analyses.count(),
                'high_risk_count': high_risk_count,
                'critical_risk_count': critical_risk_count,
                'adjustment_needed_count': adjustment_needed_count
            },
            'page_title': 'Analyse Charge de Travail'
        }
        
        return render(request, 'hr_analytics/workload_analysis.html', context)
        
    except Exception as e:
        context = {
            'error': f"Erreur lors du chargement de l'analyse: {str(e)}",
            'page_title': 'Analyse Charge - Erreur'
        }
        return render(request, 'hr_analytics/workload_analysis.html', context)


@login_required
@user_passes_test(is_hr_manager)
def team_comparison(request):
    """Comparaison des équipes"""
    try:
        period_days = int(request.GET.get('period', 30))
        end_date = timezone.now()
        start_date = end_date - timedelta(days=period_days)
        
        # Métriques des équipes
        team_metrics = TeamPerformanceMetrics.objects.filter(
            period_start__gte=start_date.date(),
            period_end__lte=end_date.date()
        ).order_by('team_hash')
        
        # Calculs de comparaison
        if team_metrics.exists():
            productivity_scores = [m.productivity_score for m in team_metrics]
            avg_productivity = sum(productivity_scores) / len(productivity_scores)
            
            efficiency_scores = [m.efficiency_score for m in team_metrics if m.efficiency_score]
            avg_efficiency = sum(efficiency_scores) / len(efficiency_scores) if efficiency_scores else 0
            
            workload_scores = [m.workload_distribution_score for m in team_metrics if m.workload_distribution_score]
            avg_workload_distribution = sum(workload_scores) / len(workload_scores) if workload_scores else 0
        else:
            avg_productivity = 0
            avg_efficiency = 0
            avg_workload_distribution = 0
        
        context = {
            'team_metrics': team_metrics,
            'period_days': period_days,
            'averages': {
                'productivity': round(avg_productivity, 2),
                'efficiency': round(avg_efficiency, 2),
                'workload_distribution': round(avg_workload_distribution, 2)
            },
            'page_title': 'Comparaison Équipes'
        }
        
        return render(request, 'hr_analytics/team_comparison.html', context)
        
    except Exception as e:
        context = {
            'error': f"Erreur lors de la comparaison: {str(e)}",
            'page_title': 'Comparaison Équipes - Erreur'
        }
        return render(request, 'hr_analytics/team_comparison.html', context)


@login_required
@user_passes_test(is_hr_manager)
def settings_view(request):
    """Configuration du dashboard RH"""
    try:
        settings_obj, created = HRDashboardSettings.objects.get_or_create()
        
        if request.method == 'POST':
            # Mise à jour des paramètres
            settings_obj.anonymization_level = request.POST.get('anonymization_level', 'advanced')
            settings_obj.metrics_calculation_frequency = request.POST.get('metrics_calculation_frequency', 'weekly')
            settings_obj.burnout_assessment_frequency = int(request.POST.get('burnout_assessment_frequency', 30))
            settings_obj.burnout_risk_threshold = float(request.POST.get('burnout_risk_threshold', 70.0))
            settings_obj.performance_decline_threshold = float(request.POST.get('performance_decline_threshold', 20.0))
            settings_obj.workload_imbalance_threshold = float(request.POST.get('workload_imbalance_threshold', 30.0))
            settings_obj.enable_alerts = request.POST.get('enable_alerts') == 'on'
            settings_obj.data_retention_days = int(request.POST.get('data_retention_days', 730))
            
            settings_obj.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Configuration mise à jour avec succès'
            })
        
        context = {
            'settings': settings_obj,
            'page_title': 'Configuration Dashboard RH'
        }
        
        return render(request, 'hr_analytics/settings.html', context)
        
    except Exception as e:
        if request.method == 'POST':
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)
        
        context = {
            'error': f"Erreur lors du chargement des paramètres: {str(e)}",
            'page_title': 'Configuration - Erreur'
        }
        return render(request, 'hr_analytics/settings.html', context)
