from django import forms
from django.db import models
from .models import Task, User, Label, TaskFile, Comment
from .evaluation import Evaluation

class EvaluationForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        from django.contrib.auth import get_user_model
        from apps.users.models import Team
        from .models import Task
        User = get_user_model()
        if user is not None:
            # L'évaluateur est toujours l'utilisateur courant
            self.fields['evaluator'].queryset = User.objects.filter(id=user.id)
            self.fields['evaluator'].initial = user.id
            self.fields['evaluator'].empty_label = None
            # Les membres évalués : même équipe, hors soi-même
            from apps.users.models import UserProfile
            try:
                user_profile = user.profile
            except Exception:
                user_profile = None
            if user.is_superuser or (user_profile and user_profile.role == 'ADMIN'):
                # Admin : tous les membres actifs sauf lui-même, toutes les équipes
                from apps.users.models import UserProfile, Team
                members_qs = UserProfile.objects.filter(is_active=True).exclude(user=user)
                self.fields['evaluated_member'].queryset = User.objects.filter(id__in=[profile.user.id for profile in members_qs])
                self.fields['evaluated_team'].queryset = Team.objects.all()
            elif user_profile:
                teams = Team.objects.filter(members=user_profile)
                members_qs = UserProfile.objects.filter(team__in=teams).exclude(user=user).select_related('user')
                from django.contrib.auth import get_user_model
                User = get_user_model()
                self.fields['evaluated_member'].queryset = User.objects.filter(id__in=[profile.user.id for profile in members_qs])
                self.fields['evaluated_team'].queryset = teams
            else:
                # Aucun profil : pas d'équipe ni de membres évaluables
                self.fields['evaluated_member'].queryset = User.objects.none()
                self.fields['evaluated_team'].queryset = Team.objects.none()
            # Les tâches accessibles :
            if user.is_superuser or (user_profile and user_profile.role == 'ADMIN'):
                self.fields['task'].queryset = Task.objects.all()
            else:
                self.fields['task'].queryset = Task.objects.filter(
                    models.Q(created_by=user) | models.Q(assignees=user)
                ).distinct()
    class Meta:
        model = Evaluation
        fields = ['evaluator', 'evaluated_member', 'evaluated_team', 'score', 'comment', 'task']
        widgets = {
            'evaluator': forms.Select(attrs={'class': 'form-select'}),
            'evaluated_member': forms.Select(attrs={'class': 'form-select'}),
            'evaluated_team': forms.Select(attrs={'class': 'form-select'}),
            'score': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'task': forms.Select(attrs={'class': 'form-select'}),
        }

class TaskFileUploadForm(forms.ModelForm):
    MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 Mo
    ALLOWED_EXTENSIONS = ['pdf', 'png', 'jpg', 'jpeg', 'docx']

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if file:
            ext = file.name.split('.')[-1].lower()
            if ext not in self.ALLOWED_EXTENSIONS:
                raise forms.ValidationError("Type de fichier non autorisé. Formats acceptés : PDF, PNG, JPG, JPEG, DOCX.")
            if file.size > self.MAX_FILE_SIZE:
                raise forms.ValidationError("Fichier trop volumineux (max 10 Mo).")
        return file

    class Meta:
        model = TaskFile
        fields = ['file']

class TaskForm(forms.ModelForm):
    def clean_dependencies(self):
        dependencies = self.cleaned_data.get('dependencies')
        task = self.instance if self.instance and self.instance.pk else None
        if task and dependencies:
            # Détection de cycle : pour chaque dépendance sélectionnée, vérifier qu'elle ne dépend pas (directement ou indirectement) de la tâche courante
            def has_cycle(start_task, search_for, visited=None):
                if visited is None:
                    visited = set()
                if start_task.pk in visited:
                    return False
                visited.add(start_task.pk)
                from .models import TaskDependency
                for dep in TaskDependency.objects.filter(task=start_task):
                    if dep.blocked_by == search_for:
                        return True
                    if has_cycle(dep.blocked_by, search_for, visited):
                        return True
                return False
            for dep in dependencies:
                if has_cycle(dep, task):
                    raise forms.ValidationError(f"Dépendance circulaire détectée : {dep} dépend déjà (directement ou indirectement) de cette tâche.")
        return dependencies

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        # Exclure la tâche elle-même du champ dépendances
        if self.instance and self.instance.pk:
            self.fields['dependencies'].queryset = Task.objects.exclude(pk=self.instance.pk).order_by('title')
        else:
            self.fields['dependencies'].queryset = Task.objects.all().order_by('title')
        # Filtrage dynamique des assignés et validateurs
        from django.contrib.auth import get_user_model
        from apps.users.models import Team
        User = get_user_model()
        if user is not None:
            try:
                user_profile = user.profile
            except Exception:
                user_profile = None
            if user.is_superuser:
                # Superuser : tous les membres actifs
                from apps.users.models import UserProfile
                team_members = User.objects.filter(profile__is_active=True)
                self.fields['assignees'].queryset = team_members
                self.fields['validator'].queryset = team_members
            elif user_profile and user_profile.role == 'ADMIN':
                # Admin : tous les membres actifs
                team_members = User.objects.filter(profile__is_active=True)
                self.fields['assignees'].queryset = team_members
                self.fields['validator'].queryset = team_members
            elif user_profile and user_profile.role == 'LEAD':
                # Lead : membres de son équipe
                if user_profile.team:
                    team_members = User.objects.filter(profile__team=user_profile.team, profile__is_active=True)
                    self.fields['assignees'].queryset = team_members
                    self.fields['validator'].queryset = team_members
                else:
                    self.fields['assignees'].queryset = User.objects.filter(id=user.id)
                    self.fields['validator'].queryset = User.objects.filter(id=user.id)
            elif user_profile and user_profile.role == 'MEMBER':
                # Membre : lui-même uniquement
                self.fields['assignees'].queryset = User.objects.filter(id=user.id)
                self.fields['validator'].queryset = User.objects.filter(id=user.id)
            else:
                self.fields['assignees'].queryset = User.objects.none()
                self.fields['validator'].queryset = User.objects.none()

    dependencies = forms.ModelMultipleChoiceField(
        queryset=Task.objects.none(),
        required=False,
        widget=forms.SelectMultiple(attrs={'class': 'form-select form-select-sm', 'size': 8, 'style': 'min-width:300px'})
    )
    class Meta:
        model = Task
        fields = [
            'project', 'title', 'description', 'priority', 'type', 'status', 'category',
            'start_date', 'due_date', 'assignees', 'labels', 'needs_approval',
            'validator', 'estimated_hours', 'business_value', 'risk_level',
            'is_blocked', 'blocked_reason', 'is_recurring', 'recurrence_rule',
            'recurrence_end_date', 'dependencies'
        ]
        widgets = {
            'project': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'title': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'description': forms.Textarea(attrs={'class': 'form-control form-control-sm', 'rows': 3}),
            'priority': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'type': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'status': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'category': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
            'due_date': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
            'assignees': forms.SelectMultiple(attrs={'class': 'form-select form-select-sm', 'size': 5}),
            'labels': forms.SelectMultiple(attrs={'class': 'form-select form-select-sm', 'size': 4}),
            'validator': forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'estimated_hours': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'business_value': forms.NumberInput(attrs={'class': 'form-control form-control-sm'}),
            'risk_level': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'blocked_reason': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'recurrence_rule': forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
            'recurrence_end_date': forms.DateInput(attrs={'class': 'form-control form-control-sm', 'type': 'date'}),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content', 'is_internal']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control', 
                'rows': 3, 
                'placeholder': 'Ajouter un commentaire...'
            }),
            'is_internal': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'content': 'Commentaire',
            'is_internal': 'Commentaire interne (non visible par le client)',
        }
