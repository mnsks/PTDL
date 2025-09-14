# Documentation Permissions & Rôles – PTDL

## Audit Permissions – Vues principales

### Équipes (apps/users/views.py)
- **team_list** : Accès authentifié
- **team_detail, team_create, team_delete, team_members_edit** : Admin, Manager, Chef de projet
- **Modification membres** : Admin, Manager, Chef de projet
- **Compétences utilisateurs** : Authentifié
- **Création de feedback** : Admin, Manager, Chef de projet, Responsable RH, Membre

### Tâches (apps/tasks/views.py)
- **Création/édition, upload/suppression fichier** : Admin, Manager, Chef de projet, Membre
- **Vue détail, historique, dépendances** : Membre+
- **Dashboards** : Authentifié

### Feedback
- **Création** : Admin, Manager, Chef de projet, Responsable RH, Membre
- **Consultation** : Authentifié

### Notifications (apps/notifications/views.py)
- **Liste, marquer comme lu** : Authentifié (notifications personnelles)

### Escalade notifications critiques
- Automatique : email si non lu sous 24h

---

## Rôles principaux (Groupes Django)
- **Admin** : Accès total
- **Manager** : Gestion équipes, tâches, feedbacks, notifications
- **Chef de projet** : Idem Manager
- **Responsable RH** : Feedback, accès RH
- **Membre** : Gestion tâches, feedbacks, notifications
- **Invité** : Consultation

## Principes
- Contrôles par groupes Django (`user.groups`)
- Décorateurs `@user_passes_test` ou `@login_required`
- Actions sensibles restreintes selon matrice validée
- Escalade critique automatisée

---

*Document généré automatiquement – à compléter selon les besoins de l’équipe.*
