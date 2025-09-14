from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import datetime, timedelta

from apps.tasks.models import Task
from apps.users.models import Team

User = get_user_model()


class TaskFeedback(models.Model):
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='feedbacks')
    author = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='given_feedbacks')
    target_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='received_feedbacks')
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    comment = models.TextField(blank=True)
    feedback_type = models.CharField(
        max_length=32,
        choices=[
            ("manager", "Manager"),
            ("peer", "Pair"),
            ("self", "Auto-évaluation"),
            ("client", "Client")
        ],
        default="peer"
    )
    is_anonymous = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['task']),
            models.Index(fields=['target_user']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Feedback {self.rating} on {self.task_id}"


class Feedback360Campaign(models.Model):
    """
    Campagne de feedback 360° pour une période donnée
    """
    STATUS_CHOICES = [
        ('DRAFT', 'Brouillon'),
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Terminée'),
        ('CANCELLED', 'Annulée'),
    ]
    
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='DRAFT')
    
    # Période de la campagne
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Participants
    target_users = models.ManyToManyField(
        User, 
        related_name='feedback360_campaigns_as_target',
        help_text="Utilisateurs qui recevront des feedbacks"
    )
    teams = models.ManyToManyField(
        Team,
        blank=True,
        help_text="Équipes participantes (optionnel)"
    )
    
    # Configuration
    allow_self_feedback = models.BooleanField(default=True)
    require_manager_feedback = models.BooleanField(default=True)
    min_peer_feedbacks = models.PositiveIntegerField(default=2)
    is_anonymous = models.BooleanField(default=True)
    
    # Métadonnées
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_campaigns')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['end_date']),
        ]
    
    def __str__(self):
        return f"Campagne 360° - {self.name}"
    
    @property
    def is_active(self):
        now = timezone.now().date()
        return self.status == 'ACTIVE' and self.start_date <= now <= self.end_date
    
    @property
    def completion_rate(self):
        """Calcule le taux de completion de la campagne"""
        total_expected = self.feedback360_entries.count()
        completed = self.feedback360_entries.filter(status='COMPLETED').count()
        return (completed / total_expected * 100) if total_expected > 0 else 0


class Feedback360Entry(models.Model):
    """
    Entrée individuelle de feedback 360° dans une campagne
    """
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('IN_PROGRESS', 'En cours'),
        ('COMPLETED', 'Terminé'),
        ('SKIPPED', 'Ignoré'),
    ]
    
    campaign = models.ForeignKey(
        Feedback360Campaign, 
        on_delete=models.CASCADE, 
        related_name='feedback360_entries'
    )
    evaluator = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='given_360_feedbacks'
    )
    target_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='received_360_feedbacks'
    )
    
    feedback_type = models.CharField(
        max_length=20,
        choices=[
            ('SELF', 'Auto-évaluation'),
            ('MANAGER', 'Manager'),
            ('PEER', 'Collègue'),
            ('SUBORDINATE', 'Subordonné'),
        ]
    )
    
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='PENDING')
    
    # Dates
    assigned_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        unique_together = ('campaign', 'evaluator', 'target_user')
        indexes = [
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['target_user', 'feedback_type']),
        ]
    
    def __str__(self):
        return f"{self.evaluator} → {self.target_user} ({self.feedback_type})"


class Feedback360Response(models.Model):
    """
    Réponses détaillées pour un feedback 360°
    """
    entry = models.OneToOneField(
        Feedback360Entry, 
        on_delete=models.CASCADE, 
        related_name='response'
    )
    
    # Évaluations par compétence
    technical_skills = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Compétences techniques"
    )
    communication = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Communication"
    )
    teamwork = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Travail d'équipe"
    )
    leadership = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Leadership",
        null=True, blank=True
    )
    problem_solving = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Résolution de problèmes"
    )
    reliability = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Fiabilité"
    )
    
    # Commentaires qualitatifs
    strengths = models.TextField(
        blank=True,
        help_text="Points forts"
    )
    areas_for_improvement = models.TextField(
        blank=True,
        help_text="Axes d'amélioration"
    )
    additional_comments = models.TextField(
        blank=True,
        help_text="Commentaires additionnels"
    )
    
    # Score global
    overall_rating = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)],
        help_text="Évaluation globale"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['entry', 'created_at']),
        ]
    
    def __str__(self):
        return f"Réponse 360° - {self.entry}"
    
    @property
    def average_score(self):
        """Calcule la moyenne des scores (hors leadership si null)"""
        scores = [self.technical_skills, self.communication, self.teamwork, 
                 self.problem_solving, self.reliability]
        if self.leadership:
            scores.append(self.leadership)
        return sum(scores) / len(scores)


class Feedback360Summary(models.Model):
    """
    Résumé agrégé et anonymisé des feedbacks 360° pour un utilisateur
    """
    campaign = models.ForeignKey(
        Feedback360Campaign, 
        on_delete=models.CASCADE,
        related_name='summaries'
    )
    target_user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='feedback360_summaries'
    )
    
    # Moyennes par type de feedback
    self_avg_score = models.FloatField(null=True, blank=True)
    manager_avg_score = models.FloatField(null=True, blank=True)
    peer_avg_score = models.FloatField(null=True, blank=True)
    subordinate_avg_score = models.FloatField(null=True, blank=True)
    
    # Moyennes par compétence (tous feedbacks confondus)
    technical_skills_avg = models.FloatField()
    communication_avg = models.FloatField()
    teamwork_avg = models.FloatField()
    leadership_avg = models.FloatField(null=True, blank=True)
    problem_solving_avg = models.FloatField()
    reliability_avg = models.FloatField()
    overall_avg = models.FloatField()
    
    # Statistiques
    total_responses = models.PositiveIntegerField()
    response_rate = models.FloatField()  # Pourcentage de réponses reçues
    
    # Commentaires agrégés (anonymisés)
    top_strengths = models.JSONField(default=list)  # Liste des forces les plus mentionnées
    top_improvements = models.JSONField(default=list)  # Liste des améliorations les plus mentionnées
    
    generated_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('campaign', 'target_user')
        indexes = [
            models.Index(fields=['campaign', 'overall_avg']),
            models.Index(fields=['target_user', 'generated_at']),
        ]
    
    def __str__(self):
        return f"Résumé 360° - {self.target_user} ({self.campaign.name})"
