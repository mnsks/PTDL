from django import forms
from django.db import models
from apps.users.models import UserProfile
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class EditProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("email", "first_name", "last_name")

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Adresse e-mail")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


from .models import TaskFeedback


class TaskFeedbackForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        from apps.tasks.models import Task
        User = get_user_model()
        from apps.users.models import UserProfile
        if user is not None:
            # Tâches accessibles :
            if user.is_superuser or (hasattr(user, 'profile') and getattr(user.profile, 'role', None) == 'ADMIN'):
                self.fields['task'].queryset = Task.objects.all()
            else:
                self.fields['task'].queryset = Task.objects.filter(
                    models.Q(created_by=user) | models.Q(assignees=user)
                ).distinct()
            # Membres de la même équipe (hors soi-même)
            try:
                user_profile = user.profile
            except Exception:
                user_profile = None
            if user.is_superuser or (user_profile and user_profile.role == 'ADMIN'):
                from apps.users.models import UserProfile
                user_ids = UserProfile.objects.filter(is_active=True).exclude(user=user).values_list('user_id', flat=True)
                self.fields['target_user'].queryset = User.objects.filter(id__in=user_ids)
            elif user_profile and user_profile.team:
                members_qs = UserProfile.objects.filter(team=user_profile.team, is_active=True).exclude(pk=user_profile.pk)
                self.fields['target_user'].queryset = User.objects.filter(pk__in=[profile.user.pk for profile in members_qs])
            else:
                self.fields['target_user'].queryset = User.objects.none()
    class Meta:
        model = TaskFeedback
        fields = [
            'task',
            'target_user',
            'rating',
            'comment',
            'feedback_type',
            'is_anonymous',
        ]
        widgets = {
            'task': forms.Select(attrs={'class': 'form-select'}),
            'target_user': forms.Select(attrs={'class': 'form-select'}),
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'comment': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'feedback_type': forms.Select(attrs={'class': 'form-select'}),
            'is_anonymous': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
