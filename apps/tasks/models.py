from django.db import models

from django.contrib.auth import get_user_model
from apps.users.models import Team

User = get_user_model()


class Project(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    owner = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='owned_projects'
    )
    team = models.ForeignKey(
        Team, null=True, blank=True, on_delete=models.SET_NULL, related_name='projects'
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=50, default='active')
    percent_complete = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    risk_level = models.CharField(max_length=20, default='normal')
    external_ref = models.CharField(max_length=100, blank=True, help_text='Référence externe (Odoo/Jira)')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self) -> str:
        return self.name


class Label(models.Model):
    name = models.CharField(max_length=64)
    color = models.CharField(max_length=7, default='#6c757d', help_text='Hex color')

    class Meta:
        unique_together = ('name', 'color')

    def __str__(self) -> str:
        return self.name


class Task(models.Model):
    APPROVAL_STATUS_CHOICES = [
        ('PENDING', 'À valider'),
        ('APPROVED', 'Validée'),
        ('REJECTED', 'Refusée'),
    ]
    PRIORITY_CHOICES = [
        ('LOW', 'Basse'),
        ('MED', 'Moyenne'),
        ('HIGH', 'Haute'),
        ('CRIT', 'Critique'),
    ]

    TYPE_CHOICES = [
        ('FEATURE', 'Feature'),
        ('BUG', 'Bug'),
        ('CHORE', 'Chore'),
        ('TASK', 'Tâche'),
    ]

    STATUS_CHOICES = [
        ('TODO', 'À faire'),
        ('INPR', 'En cours'),
        ('BLKD', 'Bloquée'),
        ('PEND', 'En attente de validation'),
        ('DONE', 'Terminée'),
    ]

    project = models.ForeignKey(
        Project, null=True, blank=True, on_delete=models.CASCADE, related_name='tasks'
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    priority = models.CharField(max_length=5, choices=PRIORITY_CHOICES, default='MED')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='TASK')
    status = models.CharField(max_length=4, choices=STATUS_CHOICES, default='TODO')
    sequence = models.PositiveIntegerField(default=0, help_text='Ordre dans Kanban')

    CATEGORY_CHOICES = [
        ('DAILY', 'Quotidienne récurrente'),
        ('PROJ', 'Liée à un projet'),
    ]

    category = models.CharField(max_length=5, choices=CATEGORY_CHOICES, default='PROJ')

    start_date = models.DateField(null=True, blank=True)
    due_date = models.DateField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    justification = models.TextField(blank=True)

    needs_approval = models.BooleanField(default=False)
    approval_status = models.CharField(max_length=10, choices=APPROVAL_STATUS_CHOICES, default='PENDING')
    validator = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='tasks_to_validate'
    )

    created_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='created_tasks'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    assignees = models.ManyToManyField(User, through='TaskAssignee', related_name='assigned_tasks')
    labels = models.ManyToManyField(Label, blank=True, related_name='tasks')

    estimated_hours = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    remaining_hours = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    progress_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    is_blocked = models.BooleanField(default=False)
    blocked_reason = models.CharField(max_length=255, blank=True)
    business_value = models.PositiveIntegerField(default=0, help_text='Valeur métier relative')
    risk_level = models.CharField(max_length=20, default='normal')
    external_ref = models.CharField(max_length=100, blank=True)

    # Récurrence (pour tâches quotidiennes et autres périodiques)
    is_recurring = models.BooleanField(default=False)
    recurrence_rule = models.CharField(
        max_length=255,
        blank=True,
        help_text="RRULE iCal (ex: FREQ=DAILY;INTERVAL=1)",
    )
    recurrence_end_date = models.DateField(null=True, blank=True)
    next_occurrence = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"[{self.project}] {self.title}"


class TaskDependency(models.Model):
    task = models.ForeignKey('Task', on_delete=models.CASCADE, related_name='dependencies')
    blocked_by = models.ForeignKey('Task', on_delete=models.CASCADE, related_name='blocking_tasks')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('task', 'blocked_by')
        indexes = [
            models.Index(fields=['task', 'blocked_by']),
        ]

    def __str__(self):
        return f"{self.task} dépend de {self.blocked_by}"


class TaskFile(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='files')
    file = models.FileField(upload_to='task_files/')
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.file.name} ({self.task})"

class TaskAssignee(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='assignee_links')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_links')
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('task', 'user')
        indexes = [
            models.Index(fields=['task', 'user']),
            models.Index(fields=['assigned_at']),
        ]

    def __str__(self) -> str:
        return f"{self.user} -> {self.task}"


class Comment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='task_comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_internal = models.BooleanField(default=False, help_text="Commentaire interne (non visible par le client)")

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['task', '-created_at']),
            models.Index(fields=['author', '-created_at']),
        ]

    def __str__(self):
        return f"Commentaire de {self.author} sur {self.task}"
