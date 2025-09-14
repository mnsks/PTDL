from django.db import models

from django.contrib.auth import get_user_model

User = get_user_model()


class Team(models.Model):
    name = models.CharField(max_length=150, unique=True)
    lead = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='led_teams',
    )
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='sub_teams'
    )
    weekly_capacity_hours = models.PositiveIntegerField(default=40)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.name


class SkillTag(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True)

    def __str__(self) -> str:
        return self.name


class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('ADMIN', "Admin"),
        ('LEAD', "Chef d'Équipe"),
        ('MEMBER', 'Membre'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile',
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='MEMBER')
    team = models.ForeignKey(
        Team,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='members',
    )
    skills = models.ManyToManyField(SkillTag, blank=True, related_name='users')
    manager = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='reports'
    )
    job_title = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    timezone = models.CharField(max_length=64, default='Europe/Paris')
    workload_capacity_hours = models.PositiveIntegerField(null=True, blank=True)
    date_onboarded = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    notify_email = models.BooleanField(default=True)
    notify_in_app = models.BooleanField(default=True)
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)

    def __str__(self) -> str:
        return f"{self.user.get_username()}"


class Feedback(models.Model):
    target_user = models.ForeignKey(User, related_name='feedbacks_received', on_delete=models.CASCADE)
    author = models.ForeignKey(User, related_name='feedbacks_given', on_delete=models.CASCADE)
    score = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 6)], default=5)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Feedback'
        verbose_name_plural = 'Feedbacks'
        ordering = ['-created_at']

    def __str__(self):
        return f"Feedback {self.score}/5 à {self.target_user} par {self.author}"


