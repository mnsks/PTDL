# Guide des Notifications Manuelles - PTDL

## Vue d'ensemble

Le module de notifications manuelles permet aux utilisateurs d'envoyer des messages personnalisés à d'autres utilisateurs du système PTDL. Cette fonctionnalité complète le système de notifications automatiques existant.

## Fonctionnalités

### Interface Utilisateur

- **Page de création** : `/notifications/create/`
- **Accès depuis** : Bouton "Nouvelle notification" dans la liste des notifications
- **Permissions** : Tous les utilisateurs authentifiés

### Options Disponibles

1. **Destinataire** : Sélection parmi tous les utilisateurs (sauf l'expéditeur)
2. **Message** : Texte libre jusqu'à 255 caractères
3. **Canal** :
   - `IN_APP` : Notification visible dans l'interface
   - `EMAIL` : Notification envoyée par email
4. **Priorité** :
   - `LOW` : Information secondaire
   - `NORMAL` : Information générale (par défaut)
   - `HIGH` : Urgent ou important

## Utilisation

### Créer une Notification

1. Accéder à `/notifications/` 
2. Cliquer sur "Nouvelle notification"
3. Remplir le formulaire :
   - Sélectionner le destinataire
   - Saisir le message
   - Choisir le canal et la priorité
4. Cliquer sur "Envoyer la notification"

### Visualisation

Les notifications manuelles apparaissent dans la liste avec :
- Le message de l'expéditeur
- L'indication "De: [Nom de l'expéditeur]"
- La date et l'heure d'envoi
- Le statut (lu/non lu)

## Architecture Technique

### Composants

- **Formulaire** : `apps/notifications/forms.py` - `NotificationForm`
- **Vue** : `apps/notifications/views.py` - `create_notification`
- **Template** : `templates/notifications/create.html`
- **URL** : `/notifications/create/`

### Modèle de Données

Les notifications manuelles utilisent le modèle `Notification` existant avec :
- `payload.manual_notification = True`
- `payload.sender_id` : ID de l'expéditeur
- `payload.sender_username` : Nom d'utilisateur de l'expéditeur
- `payload.sender_full_name` : Nom complet de l'expéditeur

### Intégration

- Compatible avec le système de notifications existant
- Utilise les mêmes canaux de livraison
- Respecte les préférences utilisateur
- S'intègre dans l'interface de gestion admin

## Tests et Développement

### Commande de Test

```bash
python manage.py test_manual_notifications --create-users --send-test
```

Cette commande :
- Crée des utilisateurs de test (alice, bob, charlie)
- Génère des notifications de test
- Affiche un résumé des notifications

### Utilisateurs de Test

- **alice** (Alice Martin) - alice@test.com
- **bob** (Bob Dupont) - bob@test.com  
- **charlie** (Charlie Bernard) - charlie@test.com
- Mot de passe : `testpass123`

## Bonnes Pratiques

### Messages Efficaces

- Utiliser des messages clairs et concis
- Éviter les informations sensibles
- Choisir la priorité appropriée

### Choix du Canal

- **IN_APP** : Pour la communication interne rapide
- **EMAIL** : Pour les messages importants nécessitant une trace

### Gestion des Priorités

- **HIGH** : Urgences, deadlines imminentes
- **NORMAL** : Communication standard
- **LOW** : Informations non critiques

## Sécurité

- Authentification requise pour créer des notifications
- Impossible d'envoyer à soi-même
- Validation des données côté serveur
- Intégration avec le système de permissions existant

## Maintenance

### Monitoring

- Suivi via l'interface admin Django
- Logs des notifications dans `DeliveryLog`
- Métriques disponibles via la commande de test

### Dépannage

1. **Notifications non reçues** : Vérifier les préférences utilisateur
2. **Erreurs d'envoi** : Consulter les logs Django
3. **Interface inaccessible** : Vérifier les permissions utilisateur

## Évolutions Futures

### Améliorations Possibles

- Notifications de groupe
- Templates de messages prédéfinis
- Planification de notifications
- Accusés de réception
- Notifications push mobiles

### Intégrations

- Webhooks pour systèmes externes
- API REST pour applications tierces
- Intégration avec systèmes de messagerie

---

*Guide créé le 05/09/2025 - Version 1.0*
