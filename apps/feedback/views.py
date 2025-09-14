from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.shortcuts import redirect, render, get_object_or_404
from django.urls import reverse
from django.http import JsonResponse
from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import datetime, timedelta
import json

from .forms import TaskFeedbackForm, CustomUserCreationForm, EditProfileForm
from .models import Feedback360Campaign, Feedback360Entry, Feedback360Response, Feedback360Summary
from .services import Feedback360Service
from apps.users.models import UserProfile
from django.urls import reverse_lazy

@login_required
def profile(request):
    if request.method == "POST":
        form = EditProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour avec succès.")
    else:
        form = EditProfileForm(instance=request.user)
    return render(request, "registration/profile.html", {"user": request.user, "form": form})

def signup(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Votre compte a été créé avec succès. Vous pouvez maintenant vous connecter.")
            return redirect(reverse_lazy("login"))
    else:
        form = CustomUserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


@login_required
def create_feedback(request):
    if request.method == 'POST':
        form = TaskFeedbackForm(request.POST, user=request.user)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.author = request.user
            feedback.save()
            messages.success(request, "Feedback enregistré.")
            return redirect(request.GET.get('next') or reverse('dashboard:index'))
    else:
        initial = {}
        task_id = request.GET.get('task')
        if task_id:
            initial['task'] = task_id
        form = TaskFeedbackForm(initial=initial, user=request.user)
    return render(request, 'feedback/form.html', {'form': form})


# Vues pour le système Feedback 360°

def is_hr_manager(user):
    """Vérifie si l'utilisateur a les droits RH"""
    return user.is_staff or (hasattr(user, 'userprofile') and user.userprofile.role == 'ADMIN')

@login_required
@user_passes_test(is_hr_manager)
def hr_dashboard(request):
    """Dashboard RH avec métriques agrégées et anonymisées"""
    
    # Récupérer les métriques via le service
    metrics = Feedback360Service.get_hr_dashboard_metrics()
    
    # Données pour les graphiques
    chart_data = {
        'engagement_by_role': Feedback360Service.get_engagement_by_role(),
        'sentiment_trends': Feedback360Service.get_sentiment_trends(),
        'competency_averages': Feedback360Service.get_competency_averages(),
        'participation_rates': Feedback360Service.get_participation_rates()
    }
    
    context = {
        'metrics': metrics,
        'chart_data': json.dumps(chart_data),
        'title': 'Dashboard RH - Feedback 360°'
    }
    
    return render(request, 'feedback/hr_dashboard.html', context)

@login_required
@user_passes_test(is_hr_manager)
def hr_dashboard_api(request):
    """API pour les données du dashboard RH"""
    
    data_type = request.GET.get('type', 'overview')
    
    if data_type == 'overview':
        data = Feedback360Service.get_hr_dashboard_metrics()
    elif data_type == 'engagement':
        data = Feedback360Service.get_engagement_by_role()
    elif data_type == 'sentiment':
        data = Feedback360Service.get_sentiment_trends()
    elif data_type == 'competencies':
        data = Feedback360Service.get_competency_averages()
    elif data_type == 'participation':
        data = Feedback360Service.get_participation_rates()
    else:
        data = {'error': 'Type de données non reconnu'}
    
    return JsonResponse(data)

@login_required
def feedback360_campaigns(request):
    """Liste des campagnes de feedback 360°"""
    
    # Campagnes où l'utilisateur peut donner du feedback
    available_entries = Feedback360Entry.objects.filter(
        evaluator=request.user,
        status='PENDING'
    ).select_related('campaign', 'evaluated_user')
    
    # Campagnes où l'utilisateur est évalué
    user_campaigns = Feedback360Campaign.objects.filter(
        feedback360entry__evaluated_user=request.user
    ).distinct().order_by('-created_at')
    
    context = {
        'available_entries': available_entries,
        'user_campaigns': user_campaigns,
        'title': 'Feedback 360°'
    }
    
    return render(request, 'feedback/campaigns.html', context)

@login_required
def feedback360_form(request, entry_id):
    """Formulaire de feedback 360°"""
    
    entry = get_object_or_404(
        Feedback360Entry,
        id=entry_id,
        evaluator=request.user,
        status='PENDING'
    )
    
    if request.method == 'POST':
        # Traiter les réponses
        competencies = [
            'leadership', 'communication', 'teamwork', 'problem_solving',
            'adaptability', 'technical_skills', 'time_management', 'creativity'
        ]
        
        responses_data = []
        for competency in competencies:
            rating = request.POST.get(f'rating_{competency}')
            comment = request.POST.get(f'comment_{competency}', '')
            
            if rating:
                responses_data.append({
                    'competency': competency,
                    'rating': int(rating),
                    'comment': comment
                })
        
        # Commentaires généraux
        strengths = request.POST.get('strengths', '')
        improvements = request.POST.get('improvements', '')
        general_comment = request.POST.get('general_comment', '')
        
        # Sauvegarder les réponses
        for response_data in responses_data:
            Feedback360Response.objects.create(
                entry=entry,
                competency=response_data['competency'],
                rating=response_data['rating'],
                comment=response_data['comment']
            )
        
        # Mettre à jour l'entrée
        entry.status = 'COMPLETED'
        entry.completed_at = timezone.now()
        entry.strengths_feedback = strengths
        entry.improvements_feedback = improvements
        entry.general_comment = general_comment
        entry.save()
        
        # Générer le résumé si toutes les évaluations sont terminées
        Feedback360Service.generate_summary_if_complete(entry.campaign, entry.evaluated_user)
        
        messages.success(request, 'Votre feedback a été enregistré avec succès.')
        return redirect('feedback:campaigns')
    
    # Préparer les compétences pour le formulaire
    competencies = [
        {'key': 'leadership', 'label': 'Leadership'},
        {'key': 'communication', 'label': 'Communication'},
        {'key': 'teamwork', 'label': 'Travail d\'équipe'},
        {'key': 'problem_solving', 'label': 'Résolution de problèmes'},
        {'key': 'adaptability', 'label': 'Adaptabilité'},
        {'key': 'technical_skills', 'label': 'Compétences techniques'},
        {'key': 'time_management', 'label': 'Gestion du temps'},
        {'key': 'creativity', 'label': 'Créativité'},
    ]
    
    context = {
        'entry': entry,
        'competencies': competencies,
        'title': f'Évaluation de {entry.evaluated_user.get_full_name()}'
    }
    
    return render(request, 'feedback/360_form.html', context)

@login_required
def feedback360_results(request):
    """Résultats du feedback 360° pour l'utilisateur connecté"""
    
    summaries = Feedback360Summary.objects.filter(
        user=request.user
    ).order_by('-campaign__created_at')
    
    context = {
        'summaries': summaries,
        'title': 'Mes résultats Feedback 360°'
    }
    
    return render(request, 'feedback/360_results.html', context)

@login_required
@user_passes_test(is_hr_manager)
def create_feedback360_campaign(request):
    """Créer une nouvelle campagne de feedback 360°"""
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        end_date = request.POST.get('end_date')
        
        if title and end_date:
            campaign = Feedback360Campaign.objects.create(
                title=title,
                description=description,
                end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
                created_by=request.user
            )
            
            # Créer automatiquement les entrées
            Feedback360Service.create_campaign_entries(campaign)
            
            messages.success(request, f'Campagne "{title}" créée avec succès.')
            return redirect('feedback:hr_dashboard')
    
    context = {
        'title': 'Créer une campagne Feedback 360°'
    }
    
    return render(request, 'feedback/create_campaign.html', context)
