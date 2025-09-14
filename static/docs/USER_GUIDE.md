# Guide utilisateur PTDL

## 🎯 Introduction

Bienvenue dans PTDL (Plateforme de Gestion de Projets et de Tâches) ! Ce guide vous accompagnera dans l'utilisation de la plateforme selon votre rôle.

## 🔐 Connexion et profil

### Première connexion
1. Rendez-vous sur la page de connexion
2. Utilisez vos identifiants fournis par l'administrateur
3. Complétez votre profil lors de la première visite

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

---

**Version du guide** : 1.0  
**Dernière mise à jour** : Septembre 2025  
**Prochaine révision** : Décembre 2025
