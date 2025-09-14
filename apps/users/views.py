from django.shortcuts import render, get_object_or_404
from django.db import models
from .models import Team, UserProfile, Feedback
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import FeedbackForm
from django.contrib.auth import get_user_model

def is_feedback_author(user):
    return user.is_superuser or user.groups.filter(name__in=["Admin", "Manager", "Chef de projet", "Responsable RH", "Membre"]).exists()

@user_passes_test(is_feedback_author)
@login_required
def feedback_create(request, user_id):
    User = get_user_model()
    target_user = get_object_or_404(User, pk=user_id)
    if request.method == 'POST':
        form = FeedbackForm(request.POST, user=request.user)
        if form.is_valid():
            feedback = form.save(commit=False)
            feedback.author = request.user
            feedback.target_user = target_user
            feedback.save()
            # Créer une notification in-app pour le destinataire
            from apps.notifications.models import Notification
            Notification.objects.create(
                user=target_user,
                verb=f"Nouveau feedback reçu de {request.user.get_full_name() or request.user.username}",
                content_object=feedback,
                payload={
                    'score': feedback.score,
                    'comment': feedback.comment,
                    'author': request.user.get_full_name() or request.user.username,
                },
                channel='IN_APP',
                status='QUEUED',
                priority='NORMAL',
            )
            return redirect('users:profile')
    else:
        form = FeedbackForm(user=request.user)
    return render(request, 'users/feedback_form.html', {'form': form, 'target_user': target_user})

@login_required
def team_list(request):  # Affichage public, pas de restriction supplémentaire
    teams = Team.objects.filter(is_active=True)
    return render(request, 'users/team_list.html', {'teams': teams})

from django import forms
from django.shortcuts import redirect, get_object_or_404


# Seuls Admin, Manager, Chef de projet peuvent gérer les membres d'équipe
def can_manage_team(user, team=None):
    if user.is_superuser:
        return True
    try:
        profile = user.profile
        if profile.role == 'ADMIN':
            return True
        if profile.role == 'LEAD' and team is not None:
            return team.lead == user
    except Exception:
        pass
    return False

@login_required
def team_detail(request, pk):
    team = Team.objects.get(pk=pk)
    if not can_manage_team(request.user, team):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Accès refusé.")
    members = team.members.select_related('user').all()
    return render(request, 'users/team_detail.html', {'team': team, 'members': members})

from .models import UserProfile

class TeamMembersForm(forms.Form):
    def __init__(self, *args, **kwargs):
        team = kwargs.pop('team', None)
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Détermination du profil utilisateur
        user_profile = getattr(user, 'profile', None)
        # Détermination du queryset des membres selon le rôle
        if user and getattr(user, 'is_superuser', False):
            members_qs = UserProfile.objects.filter(is_active=True)
            role_choices = UserProfile.ROLE_CHOICES
        elif user_profile and user_profile.role == 'ADMIN':
            members_qs = UserProfile.objects.filter(is_active=True)
            role_choices = UserProfile.ROLE_CHOICES
        elif user_profile and user_profile.role == 'LEAD' and team is not None:
            members_qs = team.members.filter(is_active=True)
            role_choices = [c for c in UserProfile.ROLE_CHOICES if c[0] in ('LEAD', 'MEMBER')]
        elif user_profile and user_profile.role == 'MEMBER':
            members_qs = UserProfile.objects.filter(pk=user_profile.pk)
            role_choices = [c for c in UserProfile.ROLE_CHOICES if c[0] == 'MEMBER']
        else:
            members_qs = UserProfile.objects.none()
            role_choices = []
        self.fields['members'] = forms.ModelMultipleChoiceField(
            queryset=members_qs,
            widget=forms.SelectMultiple(attrs={'class': 'form-select form-select-sm', 'size': 10})
        )
        if team:
            for member in team.members.all():
                # On adapte les choix de rôle pour chaque membre selon le contexte
                self.fields[f'role_{member.pk}'] = forms.ChoiceField(
                    choices=role_choices,
                    initial=member.role,
                    label=f"Rôle pour {member.user.get_full_name() or member.user.username}",
                    widget=forms.Select(attrs={'class': 'form-select form-select-sm d-inline w-auto ms-2'})
                )

from django.contrib.auth.decorators import user_passes_test

# Seuls Admin, Manager, Chef de projet peuvent gérer les membres d'équipe
def can_manage_team(user, team=None):
    if user.is_superuser:
        return True
    try:
        profile = user.profile
        if profile.role == 'ADMIN':
            return True
        if profile.role == 'LEAD' and team is not None:
            return team.lead == user
    except Exception:
        pass
    return False

# Pour la création/suppression d'équipe
from django.views.decorators.http import require_http_methods

@login_required
@require_http_methods(["GET", "POST"])
def team_create(request):
    from .forms import TeamEditForm
    # Seul un admin peut créer une équipe
    profile = getattr(request.user, 'userprofile', None)
    if not (request.user.is_superuser or (profile and profile.role == 'ADMIN')):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Seuls les administrateurs peuvent créer une équipe.")
    if request.method == 'POST':
        form = TeamEditForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('users:team_list')
    else:
        form = TeamEditForm()
    return render(request, 'users/team_form.html', {'form': form, 'is_edit': False})

@login_required
def team_edit(request, pk):
    from .forms import TeamEditForm
    team = get_object_or_404(Team, pk=pk)
    if not can_manage_team(request.user, team):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Accès refusé.")
    if request.method == 'POST':
        form = TeamEditForm(request.POST, instance=team)
        if form.is_valid():
            form.save()
            return redirect('users:team_detail', pk=team.pk)
    else:
        form = TeamEditForm(instance=team)
    return render(request, 'users/team_form.html', {'form': form, 'is_edit': True, 'team': team})

@login_required
@require_http_methods(["POST"])
def team_delete(request, pk):
    team = get_object_or_404(Team, pk=pk)
    if not can_manage_team(request.user, team):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Accès refusé.")
    team.delete()
    return redirect('users:team_list')

@login_required
def team_members_edit(request, pk):
    team = get_object_or_404(Team, pk=pk)
    if not can_manage_team(request.user, team):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Accès refusé.")
    if request.method == 'POST':
        form = TeamMembersForm(request.POST, team=team, user=request.user)
        if form.is_valid():
            selected_members = form.cleaned_data['members']
            # Retirer l'équipe de tous les anciens membres
            UserProfile.objects.filter(team=team).exclude(pk__in=selected_members).update(team=None)
            # Ajouter l'équipe aux nouveaux membres et mettre à jour leur rôle
            for member in selected_members:
                member.team = team
                role_field = f'role_{member.pk}'
                if role_field in form.cleaned_data:
                    member.role = form.cleaned_data[role_field]
                member.save()
            return redirect('users:team_detail', pk=team.pk)
    else:
        initial = {'members': UserProfile.objects.filter(team=team)}
        form = TeamMembersForm(initial=initial, team=team, user=request.user)
    members = team.members.select_related('user').all()
    member_fields = [(member, form[f'role_{member.pk}']) for member in members]
    return render(request, 'users/team_members_edit.html', {
        'form': form,
        'team': team,
        'members': members,
        'member_fields': member_fields,
    })

from .models import SkillTag
from django.contrib import messages

@login_required
@user_passes_test(lambda u: u.is_superuser or u.groups.filter(name__in=["Admin", "Manager"]).exists())
def skilltag_list(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        category = request.POST.get('category', '')
        if name:
            tag, created = SkillTag.objects.get_or_create(name=name.strip(), defaults={'category': category.strip()})
            if not created:
                messages.warning(request, f'Le tag "{name}" existe déjà.')
            else:
                messages.success(request, f'Tag "{name}" ajouté.')
    tags = SkillTag.objects.all().order_by('name')
    return render(request, 'users/skilltag_list.html', {'tags': tags})

@login_required
@user_passes_test(lambda u: u.is_superuser or u.groups.filter(name__in=["Admin", "Manager"]).exists())
def skilltag_edit(request, pk):
    tag = get_object_or_404(SkillTag, pk=pk)
    if request.method == 'POST':
        name = request.POST.get('name')
        category = request.POST.get('category', '')
        if name:
            tag.name = name.strip()
            tag.category = category.strip()
            tag.save()
            messages.success(request, f'Tag "{name}" modifié.')
            return redirect('users:skilltag_list')
    return render(request, 'users/skilltag_edit.html', {'tag': tag})

@login_required
@user_passes_test(lambda u: u.is_superuser or u.groups.filter(name__in=["Admin", "Manager"]).exists())
def skilltag_delete(request, pk):
    tag = get_object_or_404(SkillTag, pk=pk)
    if request.method == 'POST':
        tag.delete()
        messages.success(request, 'Tag supprimé.')
        return redirect('users:skilltag_list')
    return render(request, 'users/skilltag_delete.html', {'tag': tag})

class UserSkillsForm(forms.Form):
    skills = forms.ModelMultipleChoiceField(
        queryset=SkillTag.objects.all(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select form-select-sm', 'size': 8}),
        required=False,
        label="Compétences"
    )

@login_required
def user_skills_edit_any(request, user_id):
    # Seuls les Admins peuvent modifier les compétences d'un autre utilisateur
    profile = getattr(request.user, 'userprofile', None)
    if not (request.user.is_superuser or (profile and profile.role == 'ADMIN')):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied("Accès réservé aux administrateurs.")
    user_profile = get_object_or_404(UserProfile, pk=user_id)
    if request.method == 'POST':
        form = UserSkillsForm(request.POST)
        if form.is_valid():
            user_profile.skills.set(form.cleaned_data['skills'])
            user_profile.save()
            return redirect('users:user_detail', pk=user_profile.pk)
    else:
        form = UserSkillsForm(initial={'skills': user_profile.skills.all()})
    return render(request, 'users/user_skills_edit.html', {'form': form, 'user_profile': user_profile})

@login_required
def user_skills_edit(request):
    user_profile = request.user.userprofile
    if request.method == 'POST':
        form = UserSkillsForm(request.POST)
        if form.is_valid():
            user_profile.skills.set(form.cleaned_data['skills'])
            user_profile.save()
            return redirect('users:profile')
    else:
        form = UserSkillsForm(initial={'skills': user_profile.skills.all()})
    return render(request, 'users/user_skills_edit.html', {'form': form})

@login_required
def profile_view(request):
    user = request.user
    feedbacks = Feedback.objects.filter(target_user=user).select_related('author').order_by('-created_at')
    feedback_count = feedbacks.count()
    avg_score = feedbacks.aggregate(models.Avg('score'))['score__avg'] or 0
    return render(request, 'users/profile.html', {
        'feedbacks': feedbacks,
        'feedback_count': feedback_count,
        'avg_score': avg_score,
    })

from django.contrib import messages
from django.contrib.auth.forms import UserChangeForm
from django.shortcuts import redirect

@login_required
def edit_profile(request):
    if request.method == 'POST':
        form = UserChangeForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profil mis à jour avec succès.')
            return redirect('profile')
    else:
        form = UserChangeForm(instance=request.user)
    return render(request, 'users/edit_profile.html', {'form': form})

