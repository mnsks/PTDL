# Guide utilisateur PTDL

## 🎯 Introduction

Bienvenue dans PTDL (Plateforme de Gestion de Projets et de Tâches) ! Ce guide vous accompagnera dans l'utilisation de la plateforme selon votre rôle.

## 🔐 Connexion et profil

### Première connexion
1. Rendez-vous sur la page de connexion
   - *Exemple :* Julie ouvre http://127.0.0.1:8000/accounts/login/
2. Utilisez vos identifiants fournis par l'administrateur
   - *Exemple :* Elle saisit « julie.petit@exemple.com » et son mot de passe.
3. Complétez votre profil lors de la première visite
   - *Exemple :* Elle renseigne son téléphone, ajoute « Python » à ses compétences, et valide.

### Gestion du profil
- **Accès** : Menu utilisateur → "Profil"
- **Informations modifiables** :
  - Nom et prénom
  - Email
  - Téléphone
  - Biographie
  - Compétences

## 👥 Rôles et permissions

### 🔴 ADMIN (Administrateur)
**Responsabilités :**
- Gestion complète du système
- Configuration des équipes
- Supervision générale

**Accès :**
- ✅ Toutes les tâches
- ✅ Tous les utilisateurs
- ✅ Journal d'audit
- ✅ Configuration système

### 🟡 LEAD (Chef d'équipe)
**Responsabilités :**
- Management de l'équipe
- Assignation des tâches
- Évaluation des performances

**Accès :**
- ✅ Tâches de son équipe
- ✅ Création de tâches
- ✅ Évaluation des membres
- ✅ Audit de l'équipe

### 🟢 MEMBER (Membre)
**Responsabilités :**
- Exécution des tâches assignées
- Collaboration avec l'équipe
- Mise à jour des statuts

**Accès :**
- ✅ Ses propres tâches
- ✅ Tâches de l'équipe (lecture)
- ✅ Évaluation des pairs
- ❌ Création de tâches

## 📋 Gestion des tâches

### Statuts des tâches
```
📝 TODO → 🔄 IN_PROGRESS → ✅ DONE
```

### Créer une tâche (LEAD/ADMIN)
1. **Navigation** : Dashboard → "Nouvelle tâche"
2. **Informations requises** :
   - Titre (obligatoire)
   - Description
   - Assigné à
   - Priorité (Basse, Moyenne, Haute)
   - Date d'échéance
3. **Validation** : Cliquer "Créer la tâche"

### Modifier une tâche
1. **Accès** : Liste des tâches → Cliquer sur une tâche
2. **Modifications possibles** :
   - Statut (pour l'assigné)
   - Description
   - Priorité (pour le créateur)
   - Assignation (pour LEAD/ADMIN)

### Commenter une tâche
1. **Accès** : Page de détail de la tâche
2. **Zone commentaires** : En bas de page
3. **Ajout** : Saisir le texte et cliquer "Ajouter"

### Filtrer les tâches
**Filtres disponibles :**
- Par statut (TODO, IN_PROGRESS, DONE)
- Par priorité (Basse, Moyenne, Haute)
- Par assigné
- Par date d'échéance

## 📊 Évaluations

---

## 📑 Génération et gestion des rapports RH mensuels

### Présentation
Le module RH de PTDL permet de générer automatiquement des rapports mensuels d’évaluation des membres et des équipes, base pour le calcul des primes et le pilotage RH.

### Fonctionnalités principales
- Génération automatique du rapport chaque 1er du mois (ou à la demande)
- Calcul des scores pondérés et des primes estimées pour chaque membre
- Visualisation des tendances (graphiques dynamiques)
- Analyse par équipe/service
- Espace commentaires RH/managers
- Branding professionnel (logo, couleurs)
- Archivage automatique et accès à l’historique
- Notifications et envoi automatique du PDF par email

### Procédure détaillée (avec exemples)

#### Recherche, filtres avancés et export CSV dans les archives RH

Depuis le dashboard RH, il est désormais possible de :
- **Rechercher** un rapport par année, mois ou mot-clé (nom de fichier, équipe, etc.)
- **Filtrer** dynamiquement la liste des rapports archivés
- **Exporter** la liste filtrée des rapports au format CSV
- **Appliquer des filtres avancés** sur le rapport affiché (équipe, service, score minimum)

##### Exemple d’utilisation :
1. **Recherche d’un rapport**
   - Saisir l’année (ex: 2025), le mois (ex: 9) ou un mot-clé (ex: "équipe RH") dans la barre de recherche des archives
   - Cliquer sur "Rechercher" : seuls les rapports correspondants s’affichent
2. **Filtrage avancé sur le rapport**
   - En haut du rapport affiché, renseigner un nom d’équipe, un service, ou un score minimum
   - Cliquer sur "Filtrer" : seuls les membres/équipes correspondant aux critères restent visibles dans les tableaux
   - "Réinitialiser" pour afficher de nouveau tous les résultats
3. **Export CSV**
   - Après filtrage, cliquer sur "Exporter CSV" pour télécharger la liste des rapports affichés (période, fichier)

*Exemple visuel :*
![Exemple recherche et export CSV](static/images/example_rh_export_csv.png)

##### Bonnes pratiques
- Utiliser les filtres pour retrouver rapidement un rapport ou analyser une population cible
- Exporter régulièrement les listes filtrées pour reporting RH ou audit
- Les filtres avancés sur le rapport permettent une analyse fine sans régénérer le PDF

---

#### 1. Génération automatique (aucune action requise)
- Chaque 1er du mois, le rapport est généré automatiquement pour la période écoulée.
- Un email contenant le PDF est envoyé aux RH/Managers.
- Une notification interne s’affiche dans le dashboard RH.

#### 2. Génération manuelle (optionnelle)
- Commande à exécuter :
```bash
python manage.py generate_hr_report --mois 9 --annee 2025
```
- Le rapport sera disponible dans `media/hr_reports/rapport_rh_2025_09.pdf` et consultable dans le dashboard RH.

#### 3. Consultation du rapport
- Accès : Menu RH → “Rapport Mensuel RH”
- Le rapport du mois en cours s’affiche avec :
  - Synthèse générale (période, effectif, équipes)
  - Détail par équipe et par membre
  - Scores pondérés et primes estimées
  - Graphiques de performance et de risque burnout
  - Analyse par service
  - Commentaires RH/managers
  - Branding (logo PTDL, couleurs, pied de page)

*Exemple de dashboard :*
![Exemple dashboard RH](static/images/example_dashboard_rh.png)

#### 4. Accès aux archives
- En bas du dashboard RH, section “Archives des rapports RH”
- Table de tous les PDF générés (liens de téléchargement, période)
- Exemple :
| Période   | Fichier                       |
|-----------|------------------------------|
| 09/2025   | rapport_rh_2025_09.pdf       |
| 08/2025   | rapport_rh_2025_08.pdf       |

#### 5. Calcul des scores et des primes
- Formule par défaut :
```text
Score pondéré = (Performance × 50%) + (Feedback × 30%) + (Présence × 20%)
Prime estimée = Prime de base × (Score pondéré / 100)
```
- Personnalisation possible dans le code Python (voir `generate_hr_report.py`)

#### 6. Ajout de commentaires RH/managers
- Zone dédiée dans le rapport pour :
  - Commentaires individuels (par membre)
  - Commentaires globaux (RH/Managers)
- À remplir lors de la validation du rapport, ou en annotation PDF

#### 7. Branding et confidentialité
- Logo PTDL affiché en haut du rapport
- Couleurs harmonisées (bleu foncé, gris clair)
- Mention de confidentialité et date de génération en pied de page

#### 8. Notifications et envoi automatique
- Email automatique aux RH/Managers avec le PDF en pièce jointe
- Notification interne dans l’app à chaque nouvelle génération de rapport

#### 9. Exemples de cas d’usage
- Calcul automatique des primes mensuelles
- Suivi de la performance par équipe/service
- Audit RH et conformité
- Analyse des risques (burnout, sous-performance)

#### 10. Bonnes pratiques
- Vérifier régulièrement les archives pour s’assurer de la bonne génération
- Personnaliser la formule de prime selon la politique RH
- Utiliser les commentaires pour tracer les décisions managériales
- Sauvegarder les rapports en externe pour archivage légal

---

### Évaluer un membre (LEAD)
1. **Navigation** : Tâches → "Évaluations"
2. **Nouvelle évaluation** :
   - Sélectionner le membre
   - Noter de 1 à 10
   - Ajouter un commentaire
   - Associer à une tâche (optionnel)

### Évaluer une équipe (LEAD/ADMIN)
1. **Type** : Évaluation d'équipe
2. **Critères** :
   - Collaboration
   - Résultats collectifs
   - Communication

### Consulter les statistiques
**Graphiques disponibles :**
- Scores moyens par membre
- Évolution des performances
- Comparaison inter-équipes

## 🔔 Notifications

### Types de notifications
- **📧 Email** : Notifications importantes par email
- **🔔 In-app** : Notifications dans l'interface

### Événements notifiés
- Assignation de tâche
- Échéance approchante
- Nouvelle évaluation
- Escalade de tâche

### Gérer les préférences
1. **Accès** : Menu notifications → "Préférences"
2. **Configuration par événement** :
   - Activer/désactiver email
   - Activer/désactiver in-app
3. **Sauvegarde** : Cliquer "Enregistrer"

### Centre de notifications
- **Accès** : Icône cloche en haut à droite
- **Actions** :
  - Marquer comme lu
  - Marquer tout comme lu
  - Filtrer par non lues

## 📈 Dashboard

### Vue d'ensemble
Le dashboard affiche :
- **Mes tâches** : Résumé des tâches assignées
- **Tâches du jour** : Échéances aujourd'hui
- **Tâches en retard** : Dépassement d'échéance
- **Statistiques** : Graphiques de performance

### Raccourcis rapides
- 🆕 Nouvelle tâche
- 📋 Liste complète des tâches
- ⭐ Évaluations
- 🔔 Notifications

## 🔍 Recherche et filtres

### Recherche globale
- **Localisation** : Barre de recherche en haut
- **Portée** : Tâches, utilisateurs, commentaires
- **Syntaxe** : Mots-clés simples

### Filtres avancés
**Dans la liste des tâches :**
- Statut
- Priorité
- Assigné
- Créateur
- Période

**Dans les évaluations :**
- Membre évalué
- Équipe
- Période d'évaluation
- Score minimum

## 📱 Interface mobile

### Fonctionnalités optimisées
- Navigation tactile
- Menus adaptés
- Graphiques responsive
- Notifications push (si configuré)

### Limitations mobiles
- Création de tâches simplifiée
- Édition limitée
- Préférence pour consultation


## 🤖 Utilisation du module IA/ML

### Objectifs du module IA/ML
Le module IA/ML de PTDL permet d'améliorer la gestion de projet grâce à l'intelligence artificielle :
- Prédiction automatique des retards de tâches
- Analyse de sentiment des commentaires et feedbacks
- Suggestions d'assignation et d'équilibrage de charge
- Automatisation des analyses et alertes

### Cas d'usage principaux
- Affichage du risque de retard sur chaque tâche
- Détection automatique des signaux faibles dans les feedbacks
- Suggestions d'assignation lors de la création de tâche
- Tableaux de bord IA pour le suivi global, l'audit et l'amélioration continue

### Comment utiliser le module IA/ML

#### 1. Utilisation via l'interface PTDL
- Sur la fiche d'une tâche :
  - Le risque de retard, la probabilité et la date de fin prédite sont affichés automatiquement
  - Un bandeau d'alerte apparaît si le risque est élevé
- Dans les commentaires/feedbacks :
  - Un indicateur de sentiment (positif, neutre, négatif) s'affiche à côté de chaque message
  - Les chefs d'équipe reçoivent une alerte en cas de sentiment négatif répété
- Sur le dashboard IA (admin/lead) :
  - Statistiques sur les risques, la qualité des prédictions, l'évolution des sentiments
  - Accès aux actions rapides (lancer un entraînement, générer des prédictions)

#### 2. Utilisation via API (pour intégrateurs ou outils externes)
- Obtenir la prédiction pour une tâche :
  - `GET /ai/task/<task_id>/prediction/`
- Accéder au dashboard IA/ML :
  - `GET /ai/dashboard/`
- Déclencher un entraînement :
  - `POST /ai/trigger-training/`

#### 3. Utilisation via commandes (pour administrateurs)
- Entraîner le modèle de prédiction :
  - `python manage.py train_delay_model`
- Générer les prédictions sur toutes les tâches :
  - `python manage.py predict_task_delays`
- Analyser le sentiment des commentaires récents :
  - `python manage.py analyze_sentiment`
- Configurer les tâches périodiques (automatisation) :
  - `python manage.py setup_periodic_tasks`

#### 4. Exemples pratiques
- Lors de la création/modification d'une tâche, le risque de retard est affiché instantanément
- Lorsqu'un commentaire négatif est détecté, le chef d'équipe reçoit une notification
- Sur le dashboard IA, l'admin peut voir la répartition des risques et la précision du modèle

#### 5. Bonnes pratiques
- Veiller à la complétude des données (dates, assignés, statuts) pour des prédictions fiables
- Réentraîner régulièrement les modèles (après chaque sprint ou import massif de données)
- Surveiller le dashboard IA pour détecter une dérive ou un biais
- Utiliser les suggestions d'assignation pour équilibrer la charge

#### 6. Limites connues
- Les prédictions dépendent de la qualité et du volume des données historiques
- Les analyses sont des aides à la décision, pas des verdicts absolus
- Un historique incomplet peut biaiser les résultats

#### 7. Pour aller plus loin
- Voir la documentation technique : `docs/AI_ML_MODULE_GUIDE.md`
- Contacter l'équipe support en cas de questions avancées

## 🆘 Résolution de problèmes

### Problèmes courants

#### "Je ne vois pas mes tâches"
**Solutions :**
1. Vérifier les filtres actifs
2. Contrôler l'appartenance à l'équipe
3. Contacter l'administrateur

#### "Je ne reçois pas les notifications"
**Solutions :**
1. Vérifier les préférences de notification
2. Contrôler les spams email
3. Vérifier l'adresse email du profil

#### "Erreur de permission"
**Solutions :**
1. Vérifier votre rôle
2. Contacter votre chef d'équipe
3. Signaler à l'administrateur

#### "La page ne se charge pas"
**Solutions :**
1. Actualiser la page (F5)
2. Vider le cache du navigateur
3. Essayer un autre navigateur

### Contact support
- **Email** : support@ptdl.com
- **Téléphone** : +33 1 23 45 67 89
- **Heures** : Lundi-Vendredi 9h-18h

## 💡 Bonnes pratiques

### Gestion des tâches
- ✅ Mettre à jour le statut régulièrement
- ✅ Commenter les blocages
- ✅ Respecter les échéances
- ✅ Communiquer les difficultés

### Collaboration
- ✅ Utiliser les commentaires pour échanger
- ✅ Donner des feedbacks constructifs
- ✅ Partager les bonnes pratiques
- ✅ Aider les collègues

### Notifications
- ✅ Lire les notifications rapidement
- ✅ Configurer selon ses besoins
- ✅ Ne pas ignorer les escalades
- ✅ Répondre aux mentions

## 🔒 Sécurité et confidentialité

### Mot de passe
- Utiliser un mot de passe fort
- Ne pas le partager
- Le changer régulièrement
- Signaler tout problème

### Données personnelles
- Vos données sont protégées
- Accès limité selon les rôles
- Audit de toutes les actions
- Droit de rectification

### Bonnes pratiques
- Se déconnecter après usage
- Ne pas laisser sa session ouverte
- Signaler les comportements suspects
- Respecter la confidentialité

## 📚 Ressources supplémentaires

### Formations
- **Webinaires** : Tous les mardis 14h
- **Tutoriels vidéo** : Disponibles dans l'aide
- **Documentation** : Guide complet en ligne

### Communauté
- **Forum utilisateurs** : Échange d'expériences
- **Suggestions** : Proposer des améliorations
- **Beta testing** : Tester les nouvelles fonctionnalités


## 🛠️ Procédures administrateur : gestion des utilisateurs, équipes, tâches, notifications et évaluations

### 1. Ajouter un utilisateur et son UserProfile
- Menu « Utilisateurs » (auth.User) : Cliquer sur « Ajouter ».
- Remplir le formulaire (nom, email, mot de passe). Enregistrer.
- Menu « User Profiles » (UserProfile) : Cliquer sur « Ajouter ».
- Sélectionner l’utilisateur créé, choisir le rôle, compléter les champs, puis enregistrer.

### 2. Ajouter une équipe
- Menu « Teams » (Team) : Cliquer sur « Ajouter ».
- Saisir le nom et la description de l’équipe. Enregistrer.

### 3. Affecter un utilisateur à une équipe
- Menu « User Profiles » : Rechercher le profil de l’utilisateur.
- Modifier le champ « Team » (ou « Teams » si plusieurs) pour sélectionner l’équipe souhaitée. Enregistrer.

### 4. Assigner une tâche à un utilisateur
- Menu « Tasks » (Task) : Cliquer sur « Ajouter ».
- Remplir les champs (titre, description, etc.).
- Dans « Assigned to », choisir l’utilisateur (ou profil). Enregistrer.

### 5. Créer et envoyer une notification à un utilisateur
- Menu « Notifications » : Cliquer sur « Ajouter ».
- Sélectionner le destinataire, l’expéditeur, le message, le canal, la priorité. Enregistrer.
- La notification sera visible pour l’utilisateur à sa prochaine connexion.

### 6. Évaluer un utilisateur
- Menu « Task Feedback » ou « Feedback » : Cliquer sur « Ajouter ».
- Sélectionner l’utilisateur, la tâche, donner une note et un commentaire. Enregistrer.

---

**Version du guide** : 1.0  
**Dernière mise à jour** : Septembre 2025  
**Prochaine révision** : Décembre 2025
