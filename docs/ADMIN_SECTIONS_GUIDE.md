# Documentation détaillée de l’interface d’administration Django (PTDL)

Ce document décrit chaque section et modèle affiché dans l’admin Django (`/admin/`) du projet PTDL. Pour chaque modèle, vous trouverez :
- Définition
- Utilité métier et technique
- Cas d’usage
- Relations avec d’autres modules

---

## 1. Ai_Engine (Module IA/ML)

### a. ML Training Jobs (`MLTrainingJob`)
**Définition :**
Représente les tâches d’entraînement des modèles de Machine Learning (ML) dans PTDL.

**Utilité :**
- Permet de suivre l’historique des entraînements (date, utilisateur, statut, résultats, logs).
- Centralise la gestion des jobs asynchrones (lancés via Celery).

**Cas d’usage :**
- Lancer un nouvel entraînement de modèle de prédiction ou de sentiment.
- Suivre la progression, les erreurs, la performance des modèles.

**Relations :**
- Lié aux modèles `PredictionModel` (modèle entraîné).
- Utilisé par les tâches Celery et le dashboard IA.

---

### b. Prediction Models (`PredictionModel`)
**Définition :**
Stocke les métadonnées et fichiers des modèles ML entraînés (fichiers .joblib, scores, features utilisées).

**Utilité :**
- Permet de versionner et d’activer/désactiver les modèles utilisés en production.
- Fournit les informations nécessaires à l’API de prédiction.

**Cas d’usage :**
- Sélection automatique du meilleur modèle pour la prédiction.
- Suivi de la performance des modèles dans le temps.

**Relations :**
- Utilisé par `TaskDelayPrediction` et `SentimentAnalysis`.
- Relié aux jobs d’entraînement (`MLTrainingJob`).

---

### c. Sentiment Analysis (`SentimentAnalysis`)
**Définition :**
Stocke les résultats d’analyse de sentiment sur des commentaires ou contenus textuels (score, label, confiance, mots-clés).

**Utilité :**
- Permet l’analyse automatique du ressenti dans les feedbacks, commentaires, etc.
- Utilisé pour le reporting RH, l’alerte sur les risques de climat social.

**Cas d’usage :**
- Générer des dashboards de satisfaction ou de risques.
- Alimenter les recommandations d’optimisation d’équipe.

**Relations :**
- Relié à un modèle `PredictionModel` (ML ou règles).
- Peut pointer vers n’importe quel objet (commentaire, tâche…) via GenericForeignKey.

---

### d. Task Delay Predictions (`TaskDelayPrediction`)
**Définition :**
Stocke les prédictions de risque de retard pour chaque tâche, issues du modèle ML.

**Utilité :**
- Permet d’anticiper les retards, d’alerter les managers, d’optimiser la gestion de projet.
- Donne des indicateurs de risque (faible, moyen, élevé, critique) pour chaque tâche.

**Cas d’usage :**
- Affichage dans le dashboard projet.
- Génération de rapports de performance.

**Relations :**
- Lié à une tâche (`Task`), à un modèle (`PredictionModel`).
- Utilisé dans les dashboards, notifications, et reporting.

---

## 2. Autres sections (à compléter selon les modules activés)

- **Analytics** : Analyses statistiques, métriques d’équipe, tendances.
- **Audit Log** : Historique complet des actions utilisateurs et système.
- **Collaboration** : Outils collaboratifs (chat, documents partagés…)
- **Notifications** : Gestion des messages envoyés, préférences, logs de livraison.
- **Workload** : Suivi de la charge de travail par utilisateur/tâche/date.
- **Utilisateurs & Équipes** : Gestion des profils, équipes, rôles, feedbacks.
- **ERP Integration** : Connexions ERP, synchronisation, logs, mappings.
- **RGPD** : Consentements, droits, logs de traitement, exports, anonymisation.
- **PWA & Mobile** : Paramètres et logs liés à la Progressive Web App.

---

> **Remarque :** Pour chaque section, adaptez la documentation selon les modèles effectivement présents dans votre admin Django. Cette structure peut être enrichie au fil des évolutions du projet.

---

**Dernière mise à jour :** 12/09/2025

