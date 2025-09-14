# Documentation détaillée du module AI/ML - PTDL

---

## 1. Objectifs fonctionnels
- **Automatiser la prédiction des retards de tâches** (dès la création ou modification)
- **Analyser le sentiment des feedbacks** pour détecter les risques humains
- **Recommander des actions** (assignation, rééquilibrage, alertes)
- **Optimiser la charge de travail**
- **Superviser la qualité des données** (alertes sur données manquantes ou incohérentes)

---

## 2. Cas d’usage concrets
- **Prédiction de retard**
  - Page : `/tasks/<id>/` (détail tâche)
  - À chaque modification, le module affiche le risque de retard, la probabilité et la date de fin prédite
- **Analyse de sentiment**
  - Page : `/feedback/360/`, `/tasks/<id>/comments/`
  - Les feedbacks/commentaires sont analysés automatiquement, avec affichage d’un indicateur de sentiment
- **Recommandations**
  - Page : `/dashboard/`, `/tasks/create/`
  - Suggestions d’assignation ou d’action en cas de surcharge ou de risque détecté
- **Optimisation**
  - Page : `/workload/`, `/dashboard/`
  - Propositions de rééquilibrage, alertes sur les goulets d’étranglement

---

## 3. Données utilisées
- **Typologie** :
  - Structurées : tâches, utilisateurs, historiques, délais, compétences, logs
  - Non structurées : commentaires, feedbacks
- **Sources** :
  - Base de données PTDL (modèles Django)
  - Fichiers d’exports ERP
- **Volume** :
  - Quelques milliers de tâches et feedbacks (scalable)
- **Qualité attendue** :
  - Données complètes, champs obligatoires, peu de valeurs manquantes

---

## 4. Algorithmes et approches ML
- **Classification supervisée** : Random Forest (prédiction de retard)
- **Régression logistique** : estimation de probabilité
- **NLP** : TF-IDF, spaCy, TextBlob pour l’analyse de sentiment
- **Clustering** : KMeans (segmentation de profils/tâches)
- **Optimisation** : heuristiques pour la répartition de charge

---

## 5. Schéma d’architecture d’intégration

```mermaid
graph TD;
  A[Base de données PTDL] -->|Données structurées| B[Module AI/ML]
  C[Feedbacks/Commentaires] -->|Données non structurées| B
  B --> D[Dashboards et vues Django]
  B --> E[Notifications]
  B --> F[Exports/Logs]
  G[ERP] -->|Données synchronisées| B
```

- **Entrées** : Données des modèles Django (tâches, users, feedbacks), ERP
- **Traitements** : Extraction features, prédictions, analyses, recommandations
- **Sorties** : Dashboards, notifications, exports, logs

---

## 6. Exemples de fonctionnement

### Prédiction de retard
- **Input** : Création/modification d’une tâche (`/tasks/create/`, `/tasks/<id>/edit/`)
  - *Exemple :* Sophie crée la tâche « Développer API » pour Paul, échéance le 15/09/2025. Le module ML prédit un risque élevé de retard (probabilité 0.82, date prédite 20/09/2025). Un bandeau rouge s’affiche sur la fiche tâche.
- **Traitement** : Extraction des features, passage au modèle ML, calcul de la probabilité de retard
- **Output** : Affichage du risque sur la fiche tâche, notification si risque élevé

### Analyse de sentiment
- **Input** : Ajout d’un commentaire ou feedback (`/feedback/360/`, `/tasks/<id>/comments/`)
  - *Exemple :* Paul commente « Blocage sur l’authentification ERP, besoin d’aide ». Le module analyse le texte, détecte un sentiment négatif (score -0.7), et affiche une alerte au chef d’équipe.
- **Traitement** : NLP, scoring, extraction de mots-clés
- **Output** : Affichage du score/label, alerte si sentiment négatif

### Recommandation d’assignation
- **Input** : Création tâche (`/tasks/create/`)
  - *Exemple :* Sophie crée une tâche « Tests automatisés ». Le module suggère d’assigner la tâche à « Julie Petit » (compétence Python, faible charge actuelle). Suggestion affichée dans le formulaire.
- **Traitement** : Analyse compétences/disponibilités, suggestion d’assigné optimal
- **Output** : Suggestion affichée dans le formulaire

---

## 7. Bonnes pratiques et limites
- **Bonnes pratiques** :
  - Vérifier la complétude des données avant chaque prédiction
    - *Exemple :* Avant de lancer une prédiction, Sophie vérifie que toutes les tâches ont une date d’échéance et un assigné.
  - Réentraîner les modèles régulièrement (tâche Celery/commande management)
    - *Exemple :* L’admin lance la commande `python manage.py train_delay_model` chaque mois après un sprint.
  - Surveiller les logs et la qualité des prédictions
    - *Exemple :* Paul consulte `/ai/dashboard/` pour voir la précision du modèle et détecter une dérive.
  - Documenter les versions de modèles utilisées
    - *Exemple :* Après chaque réentraînement, la version du modèle est notée dans le changelog technique.
- **Limites connues** :
  - Performance dépendante de la qualité/volume des données
  - Risque de biais si historique incomplet
  - Les prédictions sont des aides à la décision, non des vérités absolues

---

## 8. Commandes et API principales

- **Management commands** :
  - `python manage.py train_delay_model`
    - *Exemple :* L’admin lance cette commande pour réentraîner le modèle après avoir importé 100 nouvelles tâches terminées.
  - `python manage.py predict_task_delays`
    - *Exemple :* Sophie lance cette commande pour générer les prédictions de retard sur toutes les tâches actives avant la réunion hebdo.
  - `python manage.py analyze_sentiment`
    - *Exemple :* Paul lance cette commande pour analyser les feedbacks reçus la veille et détecter d’éventuels signaux faibles.
- **API REST** :
  - `GET /ai/task/<task_id>/prediction/`
    - *Exemple :* Un dashboard externe interroge cette API pour afficher le risque de retard sur une tâche spécifique.
  - `GET /ai/dashboard/`
    - *Exemple :* L’admin consulte cette API pour récupérer les statistiques globales IA/ML et les intégrer à un reporting mensuel.

---

Pour plus de détails, voir aussi le fichier `AI_ML_MODULE_GUIDE.md`.
