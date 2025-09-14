# Guide de Déploiement PTDL - Production

## Prérequis système

### Serveur de base
- **OS** : Ubuntu 20.04+ / CentOS 8+ / Windows Server 2019+
- **Python** : 3.9+
- **RAM** : 4GB minimum, 8GB recommandé
- **Stockage** : 50GB minimum
- **CPU** : 2 cores minimum, 4 cores recommandé

### Services externes
- **Base de données** : PostgreSQL 12+ (production) ou SQLite (développement)
- **Cache/Queue** : Redis 6.0+
- **Serveur web** : Nginx + Gunicorn (Linux) ou IIS (Windows)

## Installation des dépendances

### Ubuntu/Debian
```bash
# Mise à jour système
sudo apt update && sudo apt upgrade -y

# Python et outils
sudo apt install python3 python3-pip python3-venv git -y

# PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# Redis
sudo apt install redis-server -y

# Nginx
sudo apt install nginx -y
```

### Windows
```powershell
# Chocolatey (gestionnaire de paquets)
Set-ExecutionPolicy Bypass -Scope Process -Force
iex ((New-Object System.Net.WebClient).DownloadString('https://chocolatey.org/install.ps1'))

# Redis
choco install redis-64 -y

# PostgreSQL
choco install postgresql -y

# Python (si pas déjà installé)
choco install python -y
```

## Configuration de la base de données

### PostgreSQL
```sql
-- Connexion en tant que postgres
sudo -u postgres psql

-- Création de la base et utilisateur
CREATE DATABASE ptdl_prod;
CREATE USER ptdl_user WITH PASSWORD 'votre_mot_de_passe_securise';
GRANT ALL PRIVILEGES ON DATABASE ptdl_prod TO ptdl_user;
ALTER USER ptdl_user CREATEDB;
\q
```

### Variables d'environnement
Créer un fichier `.env` dans le répertoire racine :

```bash
# Base de données
DATABASE_URL=postgresql://ptdl_user:votre_mot_de_passe_securise@localhost:5432/ptdl_prod

# Django
SECRET_KEY=votre_cle_secrete_django_tres_longue_et_aleatoire
DEBUG=False
ALLOWED_HOSTS=votre-domaine.com,www.votre-domaine.com

# Redis/Celery
CELERY_BROKER_URL=redis://127.0.0.1:6379/0
CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0

# Email (optionnel)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=votre-email@gmail.com
EMAIL_HOST_PASSWORD=votre-mot-de-passe-app

# Sécurité
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

## Déploiement de l'application

### 1. Clonage et environnement virtuel
```bash
# Clonage du projet
git clone https://github.com/votre-repo/PTDL.git
cd PTDL

# Environnement virtuel
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate     # Windows

# Installation des dépendances
pip install -r requirements.txt
```

### 2. Configuration Django
```bash
# Variables d'environnement
cp .env.example .env
# Éditer .env avec vos valeurs

# Migrations
python manage.py collectstatic --noinput
python manage.py migrate

# Création du superutilisateur
python manage.py createsuperuser

# Test du serveur
python manage.py runserver 0.0.0.0:8000
```

### 3. Configuration des services

#### Gunicorn (Linux)
Créer `/etc/systemd/system/ptdl.service` :

```ini
[Unit]
Description=PTDL Django Application
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/PTDL
Environment="PATH=/path/to/PTDL/venv/bin"
EnvironmentFile=/path/to/PTDL/.env
ExecStart=/path/to/PTDL/venv/bin/gunicorn --workers 3 --bind unix:/path/to/PTDL/ptdl.sock PTDL.wsgi:application
Restart=always

[Install]
WantedBy=multi-user.target
```

#### Celery Worker
Créer `/etc/systemd/system/ptdl-celery.service` :

```ini
[Unit]
Description=PTDL Celery Worker
After=network.target redis.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/PTDL
Environment="PATH=/path/to/PTDL/venv/bin"
EnvironmentFile=/path/to/PTDL/.env
ExecStart=/path/to/PTDL/venv/bin/celery -A PTDL worker -l info
Restart=always

[Install]
WantedBy=multi-user.target
```

#### Celery Beat (Tâches périodiques)
Créer `/etc/systemd/system/ptdl-celerybeat.service` :

```ini
[Unit]
Description=PTDL Celery Beat
After=network.target redis.service

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/PTDL
Environment="PATH=/path/to/PTDL/venv/bin"
EnvironmentFile=/path/to/PTDL/.env
ExecStart=/path/to/PTDL/venv/bin/celery -A PTDL beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
Restart=always

[Install]
WantedBy=multi-user.target
```

### 4. Configuration Nginx
Créer `/etc/nginx/sites-available/ptdl` :

```nginx
server {
    listen 80;
    server_name votre-domaine.com www.votre-domaine.com;
    
    location = /favicon.ico { access_log off; log_not_found off; }
    
    location /static/ {
        root /path/to/PTDL;
    }
    
    location /media/ {
        root /path/to/PTDL;
    }
    
    location / {
        include proxy_params;
        proxy_pass http://unix:/path/to/PTDL/ptdl.sock;
    }
}
```

Activer le site :
```bash
sudo ln -s /etc/nginx/sites-available/ptdl /etc/nginx/sites-enabled
sudo nginx -t
sudo systemctl restart nginx
```

## Démarrage des services

### Linux (systemd)
```bash
# Démarrage et activation automatique
sudo systemctl start ptdl
sudo systemctl enable ptdl

sudo systemctl start ptdl-celery
sudo systemctl enable ptdl-celery

sudo systemctl start ptdl-celerybeat
sudo systemctl enable ptdl-celerybeat

# Vérification du statut
sudo systemctl status ptdl
sudo systemctl status ptdl-celery
sudo systemctl status ptdl-celerybeat
```

### Windows
```powershell
# Redis
redis-server

# Dans des terminaux séparés :
# Terminal 1 - Serveur Django
python manage.py runserver 0.0.0.0:8000

# Terminal 2 - Celery Worker
celery -A PTDL worker -l info

# Terminal 3 - Celery Beat
celery -A PTDL beat -l info
```

## Configuration du module IA/ML

### Initialisation des tâches périodiques
```bash
# Configuration automatique des tâches Celery
python manage.py setup_periodic_tasks

# Test du module IA/ML
python manage.py test_ai_module --full-test

# Entraînement initial des modèles
python manage.py train_delay_model
```

### Vérification des fonctionnalités
```bash
# Prédictions de retard
python manage.py predict_task_delays

# Analyse de sentiment
python manage.py analyze_sentiment --days 7

# Statut des services
python manage.py shell -c "
from apps.ai_engine.models import *
print(f'Modèles actifs: {PredictionModel.objects.filter(is_active=True).count()}')
print(f'Prédictions: {TaskDelayPrediction.objects.count()}')
print(f'Analyses sentiment: {SentimentAnalysis.objects.count()}')
"
```

## Sécurité et maintenance

### Sécurité
- **HTTPS** : Configurer SSL/TLS avec Let's Encrypt
- **Firewall** : Ouvrir uniquement les ports 80, 443, 22
- **Mises à jour** : Planifier les mises à jour de sécurité
- **Sauvegardes** : Automatiser les sauvegardes de la base de données

### Monitoring
```bash
# Logs Django
tail -f logs/django.log

# Logs Celery
journalctl -u ptdl-celery -f
journalctl -u ptdl-celerybeat -f

# Logs Nginx
tail -f /var/log/nginx/access.log
tail -f /var/log/nginx/error.log
```

### Commandes de maintenance
```bash
# Nettoyage des sessions expirées
python manage.py clearsessions

# Collecte des fichiers statiques
python manage.py collectstatic --noinput

# Sauvegarde de la base
pg_dump ptdl_prod > backup_$(date +%Y%m%d_%H%M%S).sql

# Redémarrage des services
sudo systemctl restart ptdl ptdl-celery ptdl-celerybeat nginx
```

## Dépannage courant

### Problèmes de connexion Redis
```bash
# Vérifier Redis
redis-cli ping
# Doit retourner PONG

# Redémarrer Redis
sudo systemctl restart redis
```

### Problèmes Celery
```bash
# Vérifier les workers
celery -A PTDL inspect active

# Purger la queue
celery -A PTDL purge

# Redémarrer les workers
sudo systemctl restart ptdl-celery ptdl-celerybeat
```

### Problèmes de permissions
```bash
# Permissions des fichiers
sudo chown -R www-data:www-data /path/to/PTDL
sudo chmod -R 755 /path/to/PTDL
```

## Performance et optimisation

### Base de données
- Index sur les champs fréquemment utilisés
- Nettoyage périodique des anciennes données
- Monitoring des requêtes lentes

### Cache
- Configuration du cache Redis pour Django
- Cache des templates et vues
- Cache des résultats d'API

### Monitoring
- Utilisation de outils comme Prometheus + Grafana
- Alertes sur les métriques critiques
- Logs centralisés avec ELK Stack

## Checklist de déploiement

### Avant le déploiement
- [ ] Tests unitaires passent
- [ ] Configuration de production testée
- [ ] Sauvegardes configurées
- [ ] SSL/HTTPS configuré
- [ ] Variables d'environnement sécurisées

### Après le déploiement
- [ ] Application accessible
- [ ] Dashboard IA/ML fonctionnel
- [ ] Tâches Celery actives
- [ ] Emails de notification fonctionnels
- [ ] Monitoring en place
- [ ] Documentation à jour

Ce guide couvre tous les aspects du déploiement de PTDL avec le module IA/ML en production.
