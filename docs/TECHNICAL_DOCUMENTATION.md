# Documentation technique PTDL

## 🏗️ Architecture du système

### Vue d'ensemble
PTDL suit une architecture modulaire basée sur Django, avec séparation claire des responsabilités entre les différentes applications.

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │   Database      │
│                 │    │                 │    │                 │
│ • Bootstrap 5   │◄──►│ • Django 5.2    │◄──►│ • SQLite/PgSQL  │
│ • Chart.js      │    │ • REST patterns │    │ • Migrations    │
│ • Vanilla JS    │    │ • Class views   │    │ • Indexes       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Applications Django

#### `apps.users` - Gestion des utilisateurs
**Modèles principaux :**
- `UserProfile` : Profil étendu avec rôle et équipe
- `Team` : Équipes avec chef d'équipe
- `SkillTag` : Compétences des utilisateurs
- `Feedback` : Système de feedback entre utilisateurs

**Fonctionnalités :**
- Authentification Django intégrée
- Profils utilisateur étendus
- Gestion des équipes hiérarchiques
- Système de compétences

#### `apps.tasks` - Gestion des tâches
**Modèles principaux :**
- `Task` : Tâche avec statut, priorité, assignation
- `Comment` : Commentaires sur les tâches
- `Evaluation` : Évaluations des performances

**Workflow :**
```
TODO → IN_PROGRESS → REVIEW → DONE
  ↓         ↓          ↓       ↓
Créée   En cours   Révision  Terminée
```

#### `apps.notifications` - Système de notifications
**Modèles principaux :**
- `Notification` : Notification avec canal et statut
- `NotificationPreference` : Préférences utilisateur
- `DeliveryLog` : Historique des envois

**Canaux supportés :**
- `IN_APP` : Notifications dans l'interface
- `EMAIL` : Notifications par email HTML

#### `apps.audit_log` - Audit et traçabilité
**Modèles principaux :**
- `AuditEntry` : Entrée d'audit avec action et changements

**Actions trackées :**
- `CREATE` : Création d'objet
- `UPDATE` : Modification d'objet
- `DELETE` : Suppression d'objet
- `STATUS` : Changement de statut
- `APPROVAL` : Approbation/rejet

## 🔐 Système de permissions

### Architecture des permissions

```python
# Hiérarchie des rôles
ADMIN > LEAD > MEMBER

# Permissions par contexte
can_view_task(user, task)     # Lecture
can_manage_task(user, task)   # Modification
can_create_task(user)         # Création
```

### Matrice des permissions

| Action | ADMIN | LEAD | MEMBER |
|--------|-------|------|--------|
| Voir toutes les tâches | ✅ | ❌ | ❌ |
| Voir tâches équipe | ✅ | ✅ | ✅ |
| Créer tâche | ✅ | ✅ | ✅ |
| Modifier tâche équipe | ✅ | ✅ | ❌ |
| Évaluer équipe | ✅ | ✅ | ❌ |
| Voir audit logs | ✅ | ✅ | ❌ |

### Implémentation

```python
# utils/permissions.py
def can_view_task(user, task):
    if user.is_superuser:
        return True
    
    try:
        profile = user.userprofile
        
        # Admin voit tout
        if profile.role == 'ADMIN':
            return True
            
        # Lead voit son équipe
        if profile.role == 'LEAD':
            return task.assigned_to.userprofile.team == profile.team
            
        # Member voit ses tâches
        return task.assigned_to == user
        
    except UserProfile.DoesNotExist:
        return False
```

## 📧 Système de notifications

### Architecture des notifications

```
Événement → Vérification préférences → Création notification → Envoi → Log
    ↓              ↓                        ↓              ↓      ↓
task_assigned → email_enabled=True → Notification(EMAIL) → SMTP → DeliveryLog
```

### Service de notifications

```python
# apps/notifications/services.py
class NotificationService:
    @staticmethod
    def notify_task_assigned(task, assigned_by):
        """Notifie l'assignation d'une tâche"""
        user = task.assigned_to
        
        # Vérifier les préférences
        prefs = NotificationPreference.objects.filter(
            user=user, event_type='task_assigned'
        ).first()
        
        notifications = []
        
        # Notification in-app
        if not prefs or prefs.in_app_enabled:
            notifications.append(
                NotificationService.create_notification(
                    user=user,
                    verb='task_assigned',
                    content_object=task,
                    channel='IN_APP',
                    payload={
                        'task_title': task.title,
                        'assigner_name': assigned_by.get_full_name(),
                        'due_date': task.due_date
                    }
                )
            )
        
        # Notification email
        if not prefs or prefs.email_enabled:
            notifications.append(
                NotificationService.create_notification(
                    user=user,
                    verb='task_assigned',
                    content_object=task,
                    channel='EMAIL',
                    payload={
                        'task_title': task.title,
                        'assigner_name': assigned_by.get_full_name(),
                        'due_date': task.due_date
                    }
                )
            )
        
        return notifications
```

### Système d'escalade

```python
# Escalade automatique après 48h
def process_escalations():
    delay_threshold = timezone.now() - timedelta(hours=48)
    
    delayed_notifications = Notification.objects.filter(
        created_at__lt=delay_threshold,
        status__in=['QUEUED', 'SENT'],
        verb='task_assigned'
    )
    
    for notification in delayed_notifications:
        escalation_target = find_escalation_target(notification.user)
        
        if escalation_target:
            NotificationService.notify_escalated_task_assigned(
                task=notification.content_object,
                escalated_from=notification.user,
                escalated_to=escalation_target,
                reason="Notification non lue depuis 48h"
            )
```

## 🔍 Système d'audit

### Modèle d'audit

```python
class AuditEntry(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=16, choices=ACTION_CHOICES)
    
    # Relation générique vers l'objet audité
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    # Données de l'audit
    changes = models.JSONField(default=dict)
    message = models.CharField(max_length=255)
    request_id = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
```

### Service d'audit

```python
# apps/audit_log/services.py
class AuditLogger:
    @staticmethod
    def log_update(obj, actor=None, changes=None, message=""):
        """Log une modification d'objet"""
        return AuditLogger._create_entry(
            action='UPDATE',
            obj=obj,
            actor=actor,
            message=message,
            changes=changes or {}
        )
    
    @staticmethod
    def log_assignment(obj, old_assignee, new_assignee, actor):
        """Log un changement d'assignation"""
        changes = {
            'assigned_to': {
                'old': old_assignee.username if old_assignee else None,
                'new': new_assignee.username if new_assignee else None
            }
        }
        
        return AuditLogger.log_update(
            obj=obj,
            actor=actor,
            changes=changes,
            message=f"Réassigné de {old_assignee} à {new_assignee}"
        )
```

### Intégration dans les vues

```python
# apps/tasks/views.py
@require_task_management
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    
    if request.method == 'POST':
        # Sauvegarder les valeurs originales
        original_status = task.status
        original_assigned_to = task.assigned_to
        
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            updated_task = form.save()
            
            # Audit des changements
            changes = {}
            if original_status != updated_task.status:
                changes['status'] = {
                    'old': original_status, 
                    'new': updated_task.status
                }
            
            if changes:
                AuditLogger.log_update(
                    updated_task,
                    actor=request.user,
                    changes=changes,
                    request_id=getattr(request, 'audit_request_id', None)
                )
```

## 📊 Système d'évaluation

### Modèle d'évaluation

```python
class Evaluation(models.Model):
    evaluator = models.ForeignKey(User, related_name='given_evaluations')
    evaluated_member = models.ForeignKey(User, related_name='received_evaluations', null=True)
    evaluated_team = models.ForeignKey(Team, related_name='team_evaluations', null=True)
    
    score = models.PositiveSmallIntegerField()  # 1-10
    comment = models.TextField(blank=True)
    date = models.DateTimeField(auto_now_add=True)
    task = models.ForeignKey('Task', null=True, on_delete=models.SET_NULL)
```

### Statistiques et analytics

```python
# apps/tasks/views.py
def evaluation_list(request):
    # Statistiques par membre
    member_stats = Evaluation.objects.filter(
        evaluated_member__isnull=False
    ).values(
        'evaluated_member__username'
    ).annotate(
        avg_score=Avg('score'),
        count=Count('id')
    )
    
    # Statistiques par équipe
    team_stats = Evaluation.objects.filter(
        evaluated_team__isnull=False
    ).values(
        'evaluated_team__name'
    ).annotate(
        avg_score=Avg('score'),
        count=Count('id')
    )
    
    # Données pour Chart.js
    chart_data = {
        'member_labels': [stat['evaluated_member__username'] for stat in member_stats],
        'member_scores': [float(stat['avg_score']) for stat in member_stats],
        'team_labels': [stat['evaluated_team__name'] for stat in team_stats],
        'team_scores': [float(stat['avg_score']) for stat in team_stats]
    }
```

## 🎨 Frontend et UI

### Structure des templates

```
templates/
├── base.html                 # Template de base
├── dashboard/
│   └── index.html           # Tableau de bord
├── tasks/
│   ├── task_list.html       # Liste des tâches
│   ├── task_detail.html     # Détail d'une tâche
│   └── evaluation_list.html # Liste des évaluations
├── notifications/
│   ├── list.html           # Centre de notifications
│   └── preferences.html    # Préférences
└── audit_log/
    ├── list.html           # Journal d'audit
    └── object_history.html # Historique d'un objet
```

### Intégration Chart.js

```javascript
// static/js/dashboard_charts.js
function createEvaluationChart(canvasId, data) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.labels,
            datasets: [{
                label: 'Score moyen',
                data: data.scores,
                backgroundColor: 'rgba(54, 162, 235, 0.6)',
                borderColor: 'rgba(54, 162, 235, 1)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 10
                }
            }
        }
    });
}
```

### Injection sécurisée des données

```html
<!-- templates/tasks/evaluation_list.html -->
{{ member_chart_data|json_script:"member-chart-data" }}
<script>
    const memberData = JSON.parse(document.getElementById('member-chart-data').textContent);
    createEvaluationChart('memberChart', memberData);
</script>
```

## 🧪 Tests et qualité

### Structure des tests

```
tests/
├── __init__.py
├── test_permissions.py      # Tests des permissions
├── test_notifications.py    # Tests des notifications
├── test_tasks.py           # Tests des tâches
├── test_audit_log.py       # Tests de l'audit
└── test_users.py           # Tests des utilisateurs
```

### Exemple de test de permissions

```python
class PermissionsTestCase(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_user(
            username='admin', password='test123'
        )
        self.member_user = User.objects.create_user(
            username='member', password='test123'
        )
        
        self.team = Team.objects.create(name='Test Team')
        
        UserProfile.objects.create(
            user=self.admin_user, role='ADMIN', team=self.team
        )
        UserProfile.objects.create(
            user=self.member_user, role='MEMBER', team=self.team
        )
        
        self.task = Task.objects.create(
            title='Test Task',
            assigned_to=self.member_user,
            created_by=self.admin_user
        )
    
    def test_admin_can_view_all_tasks(self):
        self.assertTrue(can_view_task(self.admin_user, self.task))
    
    def test_member_can_view_own_tasks(self):
        self.assertTrue(can_view_task(self.member_user, self.task))
```

### Couverture de tests

```bash
# Installation de coverage
pip install coverage

# Exécution avec couverture
coverage run --source='.' manage.py test

# Rapport de couverture
coverage report

# Rapport HTML
coverage html
```

## 🚀 Déploiement et production

### Configuration production

```python
# settings/production.py
DEBUG = False
ALLOWED_HOSTS = ['votre-domaine.com']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('DB_NAME'),
        'USER': os.environ.get('DB_USER'),
        'PASSWORD': os.environ.get('DB_PASSWORD'),
        'HOST': os.environ.get('DB_HOST'),
        'PORT': os.environ.get('DB_PORT', '5432'),
    }
}

# Configuration email
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD')

# Sécurité
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
```

### Commandes de déploiement

```bash
# Collecte des fichiers statiques
python manage.py collectstatic --noinput

# Application des migrations
python manage.py migrate

# Création du cache
python manage.py createcachetable

# Vérification du déploiement
python manage.py check --deploy
```

### Tâches cron recommandées

```bash
# Traitement des notifications (toutes les 5 minutes)
*/5 * * * * /path/to/venv/bin/python /path/to/manage.py process_notifications

# Traitement des escalades (toutes les heures)
0 * * * * /path/to/venv/bin/python /path/to/manage.py process_escalations

# Nettoyage des logs anciens (quotidien)
0 2 * * * /path/to/venv/bin/python /path/to/manage.py cleanup_audit_logs
```

## 🔧 Maintenance et monitoring

### Commandes utiles

```bash
# Statistiques système
python manage.py shell -c "
from apps.tasks.models import Task
from apps.notifications.models import Notification
from apps.audit_log.models import AuditEntry

print(f'Tâches: {Task.objects.count()}')
print(f'Notifications: {Notification.objects.count()}')
print(f'Audit entries: {AuditEntry.objects.count()}')
"

# Vérification de l'intégrité
python manage.py check

# Nettoyage des sessions expirées
python manage.py clearsessions
```

### Logs à surveiller

```python
# settings.py
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': '/var/log/ptdl/django.log',
        },
        'mail_admins': {
            'level': 'ERROR',
            'class': 'django.utils.log.AdminEmailHandler',
        }
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'mail_admins'],
            'level': 'INFO',
            'propagate': True,
        },
        'apps.notifications': {
            'handlers': ['file'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}
```

## 📈 Performance et optimisation

### Optimisations de requêtes

```python
# Utilisation de select_related et prefetch_related
tasks = Task.objects.select_related(
    'assigned_to', 'created_by', 'assigned_to__userprofile'
).prefetch_related('comments__author')

# Index de base de données
class Task(models.Model):
    # ...
    class Meta:
        indexes = [
            models.Index(fields=['status', 'due_date']),
            models.Index(fields=['assigned_to', 'status']),
        ]
```

### Cache

```python
# Cache des statistiques
from django.core.cache import cache

def get_dashboard_stats(user):
    cache_key = f'dashboard_stats_{user.id}'
    stats = cache.get(cache_key)
    
    if stats is None:
        stats = calculate_dashboard_stats(user)
        cache.set(cache_key, stats, 300)  # 5 minutes
    
    return stats
```

### Pagination

```python
# Pagination efficace
from django.core.paginator import Paginator

def task_list(request):
    tasks = Task.objects.select_related('assigned_to').order_by('-created_at')
    paginator = Paginator(tasks, 25)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    return render(request, 'tasks/task_list.html', {
        'page_obj': page_obj,
        'tasks': page_obj.object_list
    })
```

---

Cette documentation technique fournit une vue complète de l'architecture et de l'implémentation de PTDL. Elle doit être maintenue à jour avec les évolutions du système.
