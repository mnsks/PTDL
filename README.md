# PTDL - Plateforme de Gestion de Projets et de Tâches

## 📋 Vue d'ensemble

PTDL est une plateforme complète de gestion de projets et de tâches développée avec Django. Elle offre un système robuste de gestion des équipes, des permissions granulaires, des notifications intelligentes avec escalade, et un système d'audit complet.

## 🚀 Fonctionnalités principales

### 🔐 Système de permissions granulaires
- **Rôles hiérarchiques** : ADMIN, LEAD, MEMBER
- **Permissions par équipe** : Accès contrôlé selon l'appartenance à l'équipe
- **Permissions contextuelles** : Droits différents selon le type d'action (voir, modifier, créer)

### 📧 Système de notifications avancé
- **Notifications multi-canaux** : In-app et email
- **Escalade automatique** : Remontée vers les managers en cas de non-lecture
- **Préférences utilisateur** : Configuration personnalisée par type d'événement
- **Templates HTML** : Emails professionnels et responsive

### 📊 Gestion des tâches et évaluations
- **Workflow complet** : TODO → IN_PROGRESS → DONE
- **Système d'évaluation** : Notation des membres et équipes
- **Statistiques visuelles** : Graphiques Chart.js intégrés
- **Commentaires et feedback** : Collaboration en temps réel

### 🔍 Audit et traçabilité
- **Historique complet** : Toutes les actions sont tracées
- **Audit log détaillé** : Qui, quoi, quand, pourquoi
- **Interface de consultation** : Recherche et filtrage avancés

## 🛠️ Architecture technique

### Stack technologique
- **Backend** : Django 5.2
- **Frontend** : Bootstrap 5 + Chart.js
- **Base de données** : SQLite (dev) / PostgreSQL (prod)
- **Email** : Django Email Backend
- **Tests** : Django TestCase

### Structure du projet
```
PTDL/
├── apps/
│   ├── audit_log/          # Système d'audit
│   ├── analytics/          # Analyses et statistiques
│   ├── collaboration/      # Outils collaboratifs
│   ├── dashboard/          # Tableau de bord
│   ├── feedback/           # Système de feedback
│   ├── notifications/      # Notifications et escalade
│   ├── tasks/              # Gestion des tâches
│   └── users/              # Gestion des utilisateurs
├── templates/              # Templates Django
├── static/                 # Fichiers statiques
├── tests/                  # Tests unitaires
└── utils/                  # Utilitaires partagés
```

## 📦 Installation

### Prérequis
- Python 3.8+
- pip
- virtualenv (recommandé)

### Installation locale
```bash
# Cloner le projet
git clone <repository-url>
cd PTDL

# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# Installer les dépendances
pip install -r requirements.txt

# Configurer la base de données
python manage.py migrate

# Créer un superutilisateur
python manage.py createsuperuser

# Lancer le serveur de développement
python manage.py runserver
```

### Variables d'environnement
Créer un fichier `.env` avec :
```env
SECRET_KEY=your-secret-key
DEBUG=True
DATABASE_URL=sqlite:///db.sqlite3
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
DEFAULT_FROM_EMAIL=noreply@ptdl.com
SITE_URL=http://localhost:8000
```

## 🔧 Configuration

### Notifications email
1. Configurer les paramètres SMTP dans `settings.py`
2. Activer les notifications par défaut
3. Configurer les templates d'email dans `templates/notifications/email/`

### Commandes de gestion
```bash
# Traiter les notifications en attente
python manage.py process_notifications

# Traiter les escalades
python manage.py process_escalations --dry-run

# Créer des utilisateurs de démonstration
python manage.py shell < scripts/create_demo_users.py
```

## 🧪 Tests

### Lancer les tests
```bash
# Tous les tests
python manage.py test

# Tests spécifiques
python manage.py test tests.test_permissions
python manage.py test tests.test_notifications
python manage.py test tests.test_tasks
python manage.py test tests.test_audit_log
python manage.py test tests.test_users

# Avec couverture
coverage run --source='.' manage.py test
coverage report
coverage html
```

### Structure des tests
- `test_permissions.py` : Tests du système de permissions
- `test_notifications.py` : Tests des notifications et escalades
- `test_tasks.py` : Tests de gestion des tâches
- `test_audit_log.py` : Tests du système d'audit
- `test_users.py` : Tests de gestion des utilisateurs

## 📚 Utilisation

### Rôles et permissions

#### ADMIN
- Accès complet à toutes les fonctionnalités
- Gestion des utilisateurs et équipes
- Consultation des logs d'audit
- Configuration système

#### LEAD (Chef d'équipe)
- Gestion des tâches de son équipe
- Évaluation des membres de l'équipe
- Création et assignation de tâches
- Consultation de l'audit de son équipe

#### MEMBER (Membre)
- Consultation de ses tâches
- Mise à jour du statut de ses tâches
- Évaluation des pairs (selon configuration)
- Gestion de son profil

### Workflow des tâches
1. **Création** : Par un LEAD ou ADMIN
2. **Assignation** : À un ou plusieurs membres
3. **Exécution** : Mise à jour du statut par l'assigné
4. **Évaluation** : Notation par le chef d'équipe
5. **Clôture** : Marquage comme terminé

### Système de notifications
1. **Événement déclencheur** : Assignation, échéance, etc.
2. **Vérification des préférences** : Email et/ou in-app
3. **Envoi initial** : Notification immédiate
4. **Escalade** : Si non lu après 48h
5. **Remontée hiérarchique** : Vers le manager

## 🔒 Sécurité

### Bonnes pratiques implémentées
- **Authentification** : Django Auth + permissions personnalisées
- **Autorisation** : Vérifications à chaque niveau
- **Audit** : Traçabilité complète des actions
- **Validation** : Formulaires Django sécurisés
- **CSRF Protection** : Tokens sur tous les formulaires

### Recommandations production
- Utiliser HTTPS uniquement
- Configurer des mots de passe forts
- Activer les logs de sécurité
- Mettre à jour régulièrement les dépendances
- Sauvegarder la base de données

## 🚀 Déploiement

### Préparation
```bash
# Collecter les fichiers statiques
python manage.py collectstatic

# Appliquer les migrations
python manage.py migrate

# Créer des données de démonstration (optionnel)
python manage.py loaddata docs/fixtures_demo.json
```

### Configuration production
1. Définir `DEBUG=False`
2. Configurer `ALLOWED_HOSTS`
3. Utiliser une base de données PostgreSQL
4. Configurer un serveur web (Nginx + Gunicorn)
5. Mettre en place des tâches cron pour les notifications

## 📈 Monitoring et maintenance

### Commandes utiles
```bash
# Vérifier l'état des notifications
python manage.py shell -c "from apps.notifications.models import Notification; print(Notification.objects.filter(status='FAILED').count())"

# Nettoyer les anciens logs d'audit (> 1 an)
python manage.py shell -c "from apps.audit_log.models import AuditEntry; from django.utils import timezone; from datetime import timedelta; AuditEntry.objects.filter(created_at__lt=timezone.now() - timedelta(days=365)).delete()"

# Statistiques des tâches
python manage.py shell -c "from apps.tasks.models import Task; print(f'Total: {Task.objects.count()}, En cours: {Task.objects.filter(status=\"IN_PROGRESS\").count()}')"
```

### Logs à surveiller
- Échecs d'envoi d'email
- Erreurs de permissions
- Tentatives d'accès non autorisées
- Performances des requêtes

## 🤝 Contribution

### Standards de code
- PEP 8 pour Python
- Docstrings pour toutes les fonctions
- Tests unitaires obligatoires
- Messages de commit explicites

### Processus de développement
1. Créer une branche feature
2. Implémenter les changements
3. Ajouter/mettre à jour les tests
4. Vérifier la couverture de tests
5. Créer une pull request

## 📞 Support

### Ressources
- **Documentation Django** : https://docs.djangoproject.com/
- **Bootstrap** : https://getbootstrap.com/docs/
- **Chart.js** : https://www.chartjs.org/docs/

### Dépannage courant
- **Erreur de migration** : Vérifier l'ordre des migrations
- **Email non envoyé** : Vérifier la configuration SMTP
- **Permissions refusées** : Contrôler les rôles utilisateur
- **Tests échoués** : Vérifier les fixtures et données de test

## 📄 Licence

Ce projet est sous licence MIT. Voir le fichier `LICENSE` pour plus de détails.

---

**Version** : 1.0.0  
**Dernière mise à jour** : Septembre 2025  
**Développé par** : Équipe PTDL
