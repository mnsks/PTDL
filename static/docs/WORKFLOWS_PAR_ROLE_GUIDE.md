# Guide détaillé des Workflows PTDL par rôle

Ce guide exhaustif décrit, étape par étape et page par page, tous les workflows possibles dans la plateforme PTDL selon chaque profil utilisateur. Il s’appuie sur l’architecture réelle des écrans et des modules du projet.

---

## Table des matières
- [Administrateur](#administrateur)
- [Chef d'équipe](#chef-dequipe)
- [Membre d'équipe](#membre-dequipe)
- [Utilisateur final](#utilisateur-final)
- [Annexes : Navigation et pages-clés](#annexes-navigation-et-pages-cles)

---

## Administrateur

### 1. Gestion des utilisateurs
- **Page :** `/admin/users/` ou menu « Utilisateurs »
- **Étapes :**
  1. Aller dans le menu « Utilisateurs »
  2. Cliquer sur « Ajouter un utilisateur »
  3. Remplir le formulaire (nom, email, rôle, équipe, etc.)
  4. Valider
  5. Pour modifier/supprimer : cliquer sur un utilisateur, puis « Modifier » ou « Supprimer »
- **Résultat attendu :** Nouvel utilisateur créé, modifié ou supprimé. Attribution de rôles effective.

### 2. Gestion des rôles et permissions
- **Page :** `/admin/users/roles/` ou section « Rôles »
- **Étapes :**
  1. Sélectionner un utilisateur
  2. Choisir le rôle (Admin, Lead, Membre)
  3. Valider
- **Résultat :** Permissions mises à jour instantanément

### 3. Paramétrage des modules
- **Pages :**
  - Notifications : `/notifications/preferences/` (ou menu admin)
  - RGPD : `/gdpr/`, `/gdpr/consent/`, `/gdpr/requests/`
  - ERP : `/erp/`, `/erp/connections/`, `/erp/logs/`
  - AI/ML : `/ai/dashboard/`
- **Étapes :**
  1. Accéder à la page du module
  2. Modifier les paramètres (ex : canaux de notification, politiques RGPD, connexions ERP, modèles ML)
  3. Sauvegarder

### 4. Supervision et audit
- **Pages :** `/audit/`, `/notifications/`, `/erp/logs/`, `/gdpr/`
- **Étapes :**
  1. Accéder à la page d’audit ou de logs
  2. Consulter les historiques (actions, synchronisations, exports)
  3. Télécharger ou exporter les rapports si besoin

---

## Chef d’équipe

### 1. Création et gestion des tâches
- **Pages :** `/tasks/`, `/tasks/create/`, `/tasks/<id>/`
- **Étapes :**
  1. Aller sur « Dashboard » ou « Tâches »
  2. Cliquer « Nouvelle tâche »
  3. Remplir le formulaire (titre, description, assigné, priorité, échéance)
  4. Valider
  5. Pour modifier : cliquer sur une tâche puis « Modifier »
  6. Pour supprimer : cliquer sur « Supprimer »

### 2. Assignation et suivi
- **Pages :** `/tasks/`, `/dashboard/`
- **Étapes :**
  1. Filtrer les tâches par équipe ou membre
  2. Réassigner si besoin (bouton « Réassigner » sur la fiche tâche)
  3. Suivre l’avancement via le dashboard (statuts, échéances)

### 3. Évaluations et feedbacks
- **Pages :** `/tasks/evaluations/`, `/feedback/360/`
- **Étapes :**
  1. Accéder au menu « Évaluations »
  2. Lancer une nouvelle évaluation (sélectionner membre, noter, commenter)
  3. Consulter les résultats sur le dashboard ou la fiche membre

### 4. Collaboration
- **Pages :** `/collaboration/`, `/tasks/<id>/comments/`
- **Étapes :**
  1. Accéder au module collaboration
  2. Utiliser les commentaires de tâche pour échanger

---

## Membre d’équipe

### 1. Suivi et réalisation des tâches
- **Pages :** `/tasks/`, `/tasks/<id>/`
- **Étapes :**
  1. Accéder à la liste de ses tâches
  2. Cliquer sur une tâche pour voir les détails
  3. Marquer comme « En cours » ou « Terminé »
  4. Ajouter un commentaire ou livrable si besoin

### 2. Mise à jour du profil
- **Pages :** `/users/profile/`, `/users/profile/edit/`
- **Étapes :**
  1. Accéder à son profil
  2. Cliquer « Modifier le profil »
  3. Mettre à jour les infos (bio, compétences…)
  4. Valider

### 3. Feedback et évaluations
- **Pages :** `/feedback/360/`, `/tasks/evaluations/`
- **Étapes :**
  1. Accéder à la page d’évaluation ou feedback
  2. Compléter les champs et soumettre

---

## Utilisateur final

### 1. Consultation du profil et notifications
- **Pages :** `/users/profile/`, `/notifications/`
- **Étapes :**
  1. Accéder à son profil
  2. Consulter les notifications reçues

### 2. Gestion RGPD
- **Pages :** `/gdpr/`, `/gdpr/consent/`, `/gdpr/requests/`
- **Étapes :**
  1. Accéder à la page RGPD
  2. Demander un export, une suppression ou gérer ses consentements

---

## Annexes : Navigation et pages-clés

- **Dashboard général** : `/dashboard/` — Vue synthétique de toutes les activités
- **Liste des tâches** : `/tasks/` — Toutes les tâches accessibles selon le rôle
- **Détail tâche** : `/tasks/<id>/` — Fiche tâche complète
- **Création tâche** : `/tasks/create/` — Formulaire dense et optimisé
- **Notifications** : `/notifications/` — Liste, préférences, création manuelle
- **Évaluations** : `/tasks/evaluations/` — Suivi et création d’évaluations
- **Feedback 360°** : `/feedback/360/` — Feedbacks anonymes et croisés
- **Collaboration** : `/collaboration/` — Espace d’échange d’équipe
- **RGPD** : `/gdpr/` — Conformité, consentements, exports
- **ERP** : `/erp/` — Connexions, synchronisations, logs
- **AI/ML** : `/ai/dashboard/` — Prédictions, analyses, supervision ML

---

**Ce guide est à compléter avec les guides spécifiques modules (AI/ML, notifications, RGPD) et les annexes techniques.**

