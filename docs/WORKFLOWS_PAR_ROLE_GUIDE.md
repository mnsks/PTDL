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
- **Étapes & Exemples :**
  1. Aller dans le menu « Utilisateurs »
     - *Exemple :* L’administrateur clique sur « Utilisateurs » dans la barre latérale d’admin. Il voit la liste des utilisateurs existants (ex : Jean Dupont, Marie Martin).
  2. Cliquer sur « Ajouter un utilisateur »
     - *Exemple :* Il clique sur « Ajouter un utilisateur ». Un formulaire s’affiche.
  3. Remplir le formulaire (nom, email, rôle, équipe, etc.)
     - *Exemple :* Il renseigne :
       - Nom : « Durand »
       - Prénom : « Sophie »
       - Email : « sophie.durand@exemple.com »
       - Rôle : « LEAD »
       - Équipe : « Développement »
  4. Valider
     - *Exemple :* Il clique sur « Enregistrer ». Un message de succès s’affiche : « L’utilisateur Sophie Durand a été ajouté avec succès ».
  5. Pour modifier/supprimer : cliquer sur un utilisateur, puis « Modifier » ou « Supprimer »
     - *Exemple :* Il sélectionne Marie Martin, clique sur « Modifier », change le rôle en « ADMIN », puis valide. Il supprime un ancien compte inactif.
- **Résultat attendu :** Nouvel utilisateur créé, modifié ou supprimé. Attribution de rôles effective.

### 2. Gestion des rôles et permissions
- **Page :** `/admin/users/roles/` ou section « Rôles »
- **Étapes & Exemples :**
  1. Sélectionner un utilisateur
     - *Exemple :* L’admin clique sur la ligne « Sophie Durand ».
  2. Choisir le rôle (Admin, Lead, Membre)
     - *Exemple :* Il sélectionne « LEAD » dans la liste déroulante des rôles.
  3. Valider
     - *Exemple :* Il clique sur « Enregistrer ». Un message confirme : « Le rôle de Sophie Durand a été mis à jour ».
- **Résultat :** Permissions mises à jour instantanément

### 3. Paramétrage des modules
- **Pages :**
  - Notifications : `/notifications/preferences/` (ou menu admin)
  - RGPD : `/gdpr/`, `/gdpr/consent/`, `/gdpr/requests/`
  - ERP : `/erp/`, `/erp/connections/`, `/erp/logs/`
  - AI/ML : `/ai/dashboard/`
- **Étapes & Exemples :**
  1. Accéder à la page du module
     - *Exemple :* L’admin va sur « RGPD » via le menu. Il arrive sur `/gdpr/`.
  2. Modifier les paramètres (ex : canaux de notification, politiques RGPD, connexions ERP, modèles ML)
     - *Exemple :* Il change la durée de conservation des logs de 2 à 5 ans, ou ajoute une connexion ERP « Odoo » avec URL et clé API.
  3. Sauvegarder
     - *Exemple :* Il clique sur « Sauvegarder ». Un message de confirmation s’affiche.

### 4. Supervision et audit
- **Pages :** `/audit/`, `/notifications/`, `/erp/logs/`, `/gdpr/`
- **Étapes & Exemples :**
  1. Accéder à la page d’audit ou de logs
     - *Exemple :* L’admin clique sur « Audit » dans le menu. Il arrive sur `/audit/`.
  2. Consulter les historiques (actions, synchronisations, exports)
     - *Exemple :* Il voit la liste des actions : « Suppression tâche #42 par Marie Martin », « Connexion ERP réussie », etc.
  3. Télécharger ou exporter les rapports si besoin
     - *Exemple :* Il clique sur « Exporter CSV » pour sauvegarder l’historique des synchronisations ERP.

---

## Chef d’équipe

### 1. Création et gestion des tâches
- **Pages :** `/tasks/`, `/tasks/create/`, `/tasks/<id>/`
- **Étapes & Exemples :**
  1. Aller sur « Dashboard » ou « Tâches »
     - *Exemple :* Le chef d’équipe clique sur « Tâches » dans la barre de navigation. Il voit la liste des tâches de son équipe.
  2. Cliquer « Nouvelle tâche »
     - *Exemple :* Il clique sur le bouton « Nouvelle tâche » en haut à droite. Un formulaire apparaît.
  3. Remplir le formulaire (titre, description, assigné, priorité, échéance)
     - *Exemple :* Il saisit :
       - Titre : « Développer module API »
       - Description : « Créer l’API REST pour la synchronisation ERP »
       - Assigné à : « Sophie Durand »
       - Priorité : « Haute »
       - Échéance : « 15/09/2025 »
  4. Valider
     - *Exemple :* Il clique sur « Créer la tâche ». Un message s’affiche : « La tâche a été créée et assignée à Sophie Durand ».
  5. Pour modifier : cliquer sur une tâche puis « Modifier »
     - *Exemple :* Il clique sur la tâche « Développer module API », puis sur « Modifier ». Il change la date d’échéance au 20/09/2025 et valide.
  6. Pour supprimer : cliquer sur « Supprimer »
     - *Exemple :* Il supprime une ancienne tâche terminée ou non pertinente. Un message de confirmation s’affiche.

### 2. Assignation et suivi
- **Pages :** `/tasks/`, `/dashboard/`
- **Étapes & Exemples :**
  1. Filtrer les tâches par équipe ou membre
     - *Exemple :* Le chef sélectionne « Équipe Développement » dans le filtre. Il voit toutes les tâches assignées à cette équipe.
  2. Réassigner si besoin (bouton « Réassigner » sur la fiche tâche)
     - *Exemple :* Il ouvre la tâche « Développer module API », clique sur « Réassigner », choisit « Paul Morel » à la place de « Sophie Durand », puis valide. Un message confirme la réassignation.
  3. Suivre l’avancement via le dashboard (statuts, échéances)
     - *Exemple :* Sur le dashboard, il voit que 2 tâches sont « En retard », 5 « En cours », 3 « Terminées ». Il clique sur une tâche en retard pour consulter les détails et contacte le membre concerné.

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
- **Étapes & Exemples :**
  1. Accéder à la liste de ses tâches
     - *Exemple :* Paul Morel se connecte, clique sur « Tâches ». Il voit « Développer module API » et « Rédiger documentation ».
  2. Cliquer sur une tâche pour voir les détails
     - *Exemple :* Il clique sur « Développer module API » et accède à la fiche détaillée (description, échéance, statut).
  3. Marquer comme « En cours » ou « Terminé »
     - *Exemple :* Il commence le travail, passe la tâche en « En cours ». Plus tard, il la termine et clique « Terminer ».
  4. Ajouter un commentaire ou livrable si besoin
     - *Exemple :* Il ajoute un commentaire : « API livrée, tests OK » et joint un fichier zip.

### 2. Mise à jour du profil
- **Pages :** `/users/profile/`, `/users/profile/edit/`
- **Étapes & Exemples :**
  1. Accéder à son profil
     - *Exemple :* Paul clique sur son nom en haut à droite, puis sur « Mon Profil ».
  2. Cliquer « Modifier le profil »
     - *Exemple :* Il clique sur « Modifier le profil ».
  3. Mettre à jour les infos (bio, compétences…)
     - *Exemple :* Il ajoute « Python » et « API REST » à ses compétences, met à jour sa bio.
  4. Valider
     - *Exemple :* Il clique « Enregistrer ». Un message confirme la mise à jour.

### 3. Feedback et évaluations
- **Pages :** `/feedback/360/`, `/tasks/evaluations/`
- **Étapes & Exemples :**
  1. Accéder à la page d’évaluation ou feedback
     - *Exemple :* Paul va sur « Feedback 360° » dans le menu Social.
  2. Compléter les champs et soumettre
     - *Exemple :* Il évalue Sophie Durand (note 9/10, commentaire « Très bonne collaboration ») et valide. Il reçoit aussi un feedback sur son travail.

---

## Utilisateur final

### 1. Consultation du profil et notifications
- **Pages :** `/users/profile/`, `/notifications/`
- **Étapes & Exemples :**
  1. Accéder à son profil
     - *Exemple :* Le client « Julie Petit » se connecte, clique sur « Mon Profil ». Elle vérifie ses informations personnelles et ses compétences.
  2. Consulter les notifications reçues
     - *Exemple :* Elle clique sur l’icône cloche. Elle voit une notification « Votre tâche ‘Valider devis’ a été assignée » et une autre « Export RGPD prêt à télécharger ».

### 2. Gestion RGPD
- **Pages :** `/gdpr/`, `/gdpr/consent/`, `/gdpr/requests/`
- **Étapes & Exemples :**
  1. Accéder à la page RGPD
     - *Exemple :* Julie clique sur « RGPD » dans le menu ou le dashboard. Elle accède à la page de gestion des données personnelles.
  2. Demander un export, une suppression ou gérer ses consentements
     - *Exemple :* Elle clique sur « Demander un export », confirme la demande, puis reçoit un email avec un lien de téléchargement. Elle peut aussi retirer son consentement à la prospection commerciale.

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

