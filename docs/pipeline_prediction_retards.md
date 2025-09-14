# Pipeline de Prédiction des Retards (Tâches & Projets)

## 1. Collecte & Préparation des données
- **Sources** : Modèles `Task`, `Project`, historiques (`AuditEntry`), feedbacks, dépendances, utilisateurs.
- **Variables candidates** :
  - Dates (création, échéance, clôture, validation…)
  - Statut, priorité, type de tâche/projet
  - Nombre de dépendances, nombre d’assignés
  - Historique des changements de statut
  - Feedbacks (notes, commentaires)
  - Justifications de retard (texte)
  - Ancienneté de l’assignee, charge de travail
- **Extraction** :
  - Script/commande Django pour exporter les données tabulaires (pandas DataFrame)
  - Nettoyage : gestion des valeurs manquantes, formatage des dates, encodage des catégories

## 2. Feature Engineering
- **Création de nouvelles variables** :
  - Délai estimé vs réel
  - Nombre de changements de statut
  - Ratio tâches en retard par assignee
  - Embedding des justifications (NLP, optionnel)
- **Encodage** :
  - Variables catégorielles → one-hot ou label encoding
  - Dates → durée (jours jusqu’à échéance, etc.)

## 3. Modélisation
- **Choix du modèle** :
  - Baseline : régression logistique ou arbre de décision (scikit-learn)
  - Pour aller plus loin : RandomForest, XGBoost, LightGBM
- **Pipeline ML** :
  - Séparation train/test (stratifiée si déséquilibre)
  - Cross-validation
  - GridSearch pour hyperparamètres
- **Métriques** :
  - Précision, rappel, F1, AUC
  - Analyse des faux positifs/négatifs

## 4. Déploiement & Intégration
- **Export du modèle** :
  - Pickle ou joblib pour le modèle entraîné
- **API interne Django** :
  - Endpoint ou service qui prend une tâche/projet en entrée et retourne le score de risque de retard
  - Intégration dans la vue détail tâche/projet (affichage du risque)
- **Batch prédictif** :
  - Script périodique pour scorer toutes les tâches/projets ouverts
  - Stockage du score dans un champ dédié ou une table annexe

## 5. Monitoring & Amélioration
- **Journalisation des prédictions** pour analyse ultérieure
- **Feedback utilisateur** : possibilité de corriger/valider la prédiction
- **Retrain régulier** du modèle avec de nouvelles données

---

## Schéma visuel simplifié

```
[Django ORM] 
    ↓
[Extraction pandas] 
    ↓
[Feature Engineering] 
    ↓
[Modèle ML scikit-learn]
    ↓
[Export modèle]
    ↓
[API Django prédiction]
    ↓
[Affichage risque sur UI]
    ↓
[Journalisation & feedback]
```
