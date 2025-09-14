from django import forms
from .models import Team, UserProfile, Feedback

class TeamEditForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        from .models import UserProfile
        # Seuls les utilisateurs ayant le rôle LEAD ou ADMIN peuvent être sélectionnés comme chef d'équipe
        qs = User.objects.filter(profile__role__in=['LEAD', 'ADMIN'], profile__is_active=True)
        if user and getattr(user, 'is_superuser', False):
            qs = User.objects.filter(profile__is_active=True)
        self.fields['lead'].queryset = qs
    class Meta:
        model = Team
        fields = ['name', 'lead', 'description', 'parent', 'weekly_capacity_hours', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'lead': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'description': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
            'parent': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'weekly_capacity_hours': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class FeedbackForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        User = get_user_model()
        from .models import UserProfile
        if user is not None:
            try:
                user_profile = user.profile
            except Exception:
                user_profile = None
            if user.is_superuser or (user_profile and user_profile.role == 'ADMIN'):
                members_qs = User.objects.filter(profile__is_active=True).exclude(id=user.id)
                self.fields['target_user'].queryset = members_qs
            elif user_profile and user_profile.team:
                members_qs = User.objects.filter(profile__team=user_profile.team, profile__is_active=True).exclude(id=user.id)
                self.fields['target_user'].queryset = members_qs
            else:
                self.fields['target_user'].queryset = User.objects.none()
    class Meta:
        model = Feedback
        fields = ['target_user', 'score', 'comment']
        widgets = {
            'target_user': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'score': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'min': 1, 'max': 5}),
            'comment': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 2}),
        }

class TeamMembersForm(forms.Form):
    def __init__(self, *args, **kwargs):
        team = kwargs.pop('team', None)
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Détermination du profil utilisateur
        user_profile = getattr(user, 'userprofile', None)
        # Détermination du queryset des membres selon le rôle
        if user and user.is_superuser:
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
