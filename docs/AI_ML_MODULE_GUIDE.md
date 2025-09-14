# Guide du Module IA/ML - PTDL

## Vue d'ensemble

Le module IA/ML de PTDL fournit des fonctionnalités d'intelligence artificielle pour améliorer la gestion de projet :

- **Prédiction des retards** : Analyse prédictive des risques de retard des tâches
- **Analyse de sentiment** : Évaluation automatique du sentiment des commentaires
- **Automatisation** : Tâches périodiques pour maintenir les prédictions à jour

## Architecture

### Modèles de données

#### PredictionModel
Stocke les métadonnées des modèles ML entraînés :
- `name` : Nom unique du modèle
- `version` : Version du modèle
- `model_type` : Type (delay_prediction, sentiment_analysis)
- `file_path` : Chemin vers le fichier du modèle
- `accuracy_score` : Score de précision
- `is_active` : Statut actif/inactif

#### TaskDelayPrediction
Prédictions de retard pour les tâches :
- `task` : Référence vers la tâche
- `delay_probability` : Probabilité de retard (0-1)
- `risk_level` : Niveau de risque (LOW, MEDIUM, HIGH, CRITICAL)
- `confidence_score` : Score de confiance
- `predicted_completion_date` : Date de fin prédite

#### SentimentAnalysis
Analyses de sentiment des commentaires :
- `content_object` : Objet analysé (générique)
- `sentiment_score` : Score de sentiment (-1 à 1)
- `sentiment_label` : Label (NEGATIVE, NEUTRAL, POSITIVE)
- `confidence_score` : Confiance de l'analyse
- `keywords` : Mots-clés extraits

### Services

#### DelayPredictionService
- `extract_features_for_task()` : Extraction des caractéristiques d'une tâche
- `prepare_training_data()` : Préparation des données d'entraînement
- `train_delay_prediction_model()` : Entraînement du modèle
- `predict_task_delay()` : Prédiction pour une tâche

#### SentimentAnalysisService
- `analyze_comment_sentiment()` : Analyse de sentiment d'un commentaire
- `analyze_text_batch()` : Analyse en lot de textes

## Utilisation

### Commandes de management

#### Entraîner un modèle de prédiction
```bash
python manage.py train_delay_model
```

#### Générer des prédictions
```bash
# Pour toutes les tâches actives
python manage.py predict_task_delays

# Pour une tâche spécifique
python manage.py predict_task_delays --task-id 123
```

#### Analyser les sentiments
```bash
# Commentaires des 7 derniers jours
python manage.py analyze_sentiment

# Commentaires des 30 derniers jours
python manage.py analyze_sentiment --days 30

# Commentaire spécifique
python manage.py analyze_sentiment --comment-id 456
```

#### Configurer les tâches périodiques
```bash
python manage.py setup_periodic_tasks
```

#### Tester le module complet
```bash
python manage.py test_ai_module --full-test
```

### API REST

#### Prédiction pour une tâche
```
GET /ai/task/{task_id}/prediction/
```

Réponse :
```json
{
  "success": true,
  "prediction": {
    "risk_level": "MEDIUM",
    "delay_probability": 0.65,
    "confidence_score": 0.82,
    "predicted_completion_date": "2025-09-15",
    "created_at": "2025-09-04T10:00:00Z"
  }
}
```

#### Dashboard IA/ML (admin uniquement)
```
GET /ai/dashboard/
```

#### Déclencher un entraînement
```
POST /ai/trigger-training/
```

#### Statut d'un job d'entraînement
```
GET /ai/training-job/{job_id}/status/
```

### Tâches Celery

#### Tâches disponibles
- `train_delay_prediction_model_async` : Entraînement asynchrone
- `predict_all_active_tasks` : Prédictions pour toutes les tâches actives
- `analyze_recent_comments_sentiment` : Analyse de sentiment des nouveaux commentaires
- `periodic_model_retraining` : Ré-entraînement périodique

#### Démarrage des workers
```bash
# Worker Celery
celery -A PTDL worker -l info

# Scheduler Celery Beat
celery -A PTDL beat -l info
```

### Tâches périodiques configurées

1. **Prédictions quotidiennes** : Génère des prédictions pour toutes les tâches actives (quotidien)
2. **Analyse de sentiment** : Analyse les nouveaux commentaires (horaire)
3. **Ré-entraînement des modèles** : Met à jour les modèles avec de nouvelles données (hebdomadaire)

## Configuration

### Dépendances requises
```
scikit-learn==1.5.1
pandas==2.2.2
numpy==1.26.4
spacy==3.7.5
joblib==1.4.2
nltk==3.8.1
textblob==0.17.1
celery==5.4.0
redis==5.0.8
django-celery-beat==2.7.0
```

### Settings Django
```python
# Celery Configuration
CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# Apps
INSTALLED_APPS = [
    # ...
    'django_celery_beat',
    'apps.ai_engine',
    # ...
]
```

## Algorithmes utilisés

### Prédiction des retards
- **Algorithme** : Random Forest Classifier
- **Features** : 
  - Temporelles : jours jusqu'à échéance, statut de retard
  - Tâche : priorité, type, heures estimées, progression, blocage
  - Assigné : rôle, historique de performance
  - Projet : niveau de risque, completion
  - Dépendances : nombre de dépendances et tâches bloquantes
  - Activité : nombre de commentaires, changements de statut

### Analyse de sentiment
- **Méthode** : Analyse par règles métier avec dictionnaires de mots-clés
- **Features** :
  - Mots-clés positifs/négatifs avec scores pondérés
  - Gestion des négations et intensificateurs
  - Normalisation des scores entre -1 et 1

## Monitoring et maintenance

### Métriques importantes
- Précision des modèles de prédiction
- Distribution des niveaux de risque
- Répartition des sentiments analysés
- Performance des tâches Celery

### Dashboard IA/ML
Accessible via `/ai/dashboard/` (admin uniquement) :
- Statistiques des modèles actifs
- Répartition des prédictions par niveau de risque
- Analyses de sentiment récentes
- Jobs d'entraînement et leur statut
- Actions rapides (entraînement, prédictions)

### Logs et debugging
Les logs sont disponibles dans :
- Django logs : `logs/django.log`
- Celery logs : sortie console des workers

## Évolutions futures

### Améliorations prévues
1. **Modèles NLP avancés** : Intégration de spaCy pour l'analyse de sentiment
2. **Features enrichies** : Ajout de nouvelles caractéristiques pour les prédictions
3. **Modèles personnalisés** : Adaptation par équipe/projet
4. **Alertes intelligentes** : Notifications basées sur les prédictions
5. **Visualisations avancées** : Graphiques de tendances et corrélations

### Extensibilité
Le module est conçu pour être facilement extensible :
- Nouveaux types de modèles via `PredictionModel.model_type`
- Services modulaires et réutilisables
- API REST standardisée
- Tâches Celery découplées

## Support et dépannage

### Problèmes courants

#### Pas assez de données pour l'entraînement
- **Cause** : Moins de 10 tâches terminées avec dates
- **Solution** : Créer plus de données historiques ou utiliser `test_ai_module --create-test-data`

#### Erreurs de contrainte NOT NULL
- **Cause** : Modèle de sentiment manquant
- **Solution** : Le service crée automatiquement un modèle par défaut

#### Tâches Celery qui ne s'exécutent pas
- **Cause** : Redis non démarré ou workers Celery arrêtés
- **Solution** : Vérifier Redis et redémarrer les workers

### Commandes de diagnostic
```bash
# Tester le module complet
python manage.py test_ai_module --full-test

# Vérifier les tâches périodiques
python manage.py shell -c "from django_celery_beat.models import PeriodicTask; print(PeriodicTask.objects.all())"

# Statistiques des modèles
python manage.py shell -c "from apps.ai_engine.models import *; print(f'Modèles: {PredictionModel.objects.count()}, Prédictions: {TaskDelayPrediction.objects.count()}, Sentiments: {SentimentAnalysis.objects.count()}')"
```
