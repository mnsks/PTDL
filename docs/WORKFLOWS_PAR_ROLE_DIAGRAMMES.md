# Diagrammes de Workflows PTDL (UML/BPMN)

Ce document fournit des diagrammes exhaustifs pour chaque rôle du système PTDL, accompagnés de descriptions détaillées des étapes, actions, conditions et interactions.

---

## Administrateur système

### Diagramme BPMN (texte PlantUML)
```plantuml
start
:Connexion à l'interface admin;
:Accès gestion utilisateurs;
if (Créer/modifier/supprimer utilisateur ?) then (oui)
  :Formulaire utilisateur;
  :Validation;
endif
:Accès gestion rôles/permissions;
if (Modifier droits ?) then (oui)
  :Sélection rôle;
  :Attribution droits;
endif
:Accès configuration modules (Notifications, RGPD, ERP, AI/ML);
repeat
  :Modifier paramètres;
  :Sauvegarder;
repeat while (Modules à configurer ?)
:Audit/logs;
:Export rapports;
stop
```

#### Exemple concret
- L’admin se connecte, va sur « Utilisateurs », ajoute Sophie Durand (Lead, équipe Développement), puis modifie le rôle de Marie Martin en Admin. Il configure une connexion ERP Odoo, change la politique RGPD, et exporte les logs d’audit.

### Description détaillée
- **Actions possibles** : gestion utilisateurs, gestion rôles, configuration modules, audit, export.
- **Conditions/prérequis** : accès admin, authentification forte.
- **Résultats attendus** : système configuré, droits à jour, conformité assurée.
- **Interactions** : impact sur tous les autres rôles (droits, notifications, accès modules).

---

## Chef d’équipe

### Diagramme BPMN (texte PlantUML)
```plantuml
start
:Connexion dashboard ou /tasks/;
:Créer tâche;
:Remplir formulaire;
:Valider création;
repeat
  :Assigner tâche à membre;
repeat while (Tâches à assigner ?)
:Suivi avancement (dashboard, statuts);
if (Tâche à modifier/supprimer ?) then (oui)
  :Modifier/Supprimer tâche;
endif
:Évaluation/feedback (équipe ou membre);
stop
```

#### Exemple concret
- Le chef d’équipe se connecte, crée la tâche « Développer API » pour Sophie, l’assigne à Paul. Il suit l’avancement sur le dashboard, réassigne une tâche en retard à Julie, puis lance une évaluation 360° en fin de sprint.

### Description détaillée
- **Actions** : création, assignation, modification, suivi, évaluation.
- **Conditions** : rôle chef, équipe existante.
- **Résultats** : tâches créées et suivies, membres évalués.
- **Interactions** : assignation aux membres, validation par admin possible.

---

## Membre d’équipe

### Diagramme BPMN (texte PlantUML)
```plantuml
start
:Connexion espace personnel;
:Consulter tâches assignées;
repeat
  :Marquer tâche en cours ou terminée;
  if (Blocage/retard ?) then (oui)
    :Justifier retard/blocage (commentaire);
  endif
repeat while (Tâches restantes)
:Soumettre livrables;
:Demander feedback;
:Mettre à jour profil;
stop
```

#### Exemple concret
- Paul se connecte, voit « Développer API » assignée, la passe en « En cours », puis « Terminée ». Il justifie un retard sur une autre tâche (« Attente accès ERP »), joint le livrable, demande un feedback à Sophie et met à jour ses compétences.

### Description détaillée
- **Actions** : consultation, réalisation, justification, reporting, MAJ profil.
- **Conditions** : membre d’équipe, tâches assignées.
- **Résultats** : progression suivie, blocages signalés.
- **Interactions** : feedback chef, notifications admin.

---

## Utilisateur final / Client

### Diagramme BPMN (texte PlantUML)
```plantuml
start
:Connexion espace utilisateur;
:Consulter notifications/profil;
if (Demande RGPD ?) then (oui)
  :Accéder page RGPD;
  :Demander export/suppression/modification;
endif
if (Validation requise ?) then (oui)
  :Valider action (ex : livrable, feedback);
endif
stop
```

#### Exemple concret
- Julie se connecte, consulte ses notifications (« Tâche validée », « Export RGPD prêt »), va sur la page RGPD, demande la suppression de ses données, puis valide un feedback reçu sur un livrable.

### Description détaillée
- **Actions** : consultation, validation, gestion RGPD.
- **Conditions** : accès utilisateur, notifications reçues.
- **Résultats** : autonomie utilisateur, conformité RGPD.
- **Interactions** : notifications admin/chef, validation de livrables.

---

## Légende et usage
- Les diagrammes sont fournis en syntaxe PlantUML (convertible en images UML/BPMN).
- Chaque étape correspond à une page ou action réelle de la plateforme (voir WORKFLOWS_PAR_ROLE_GUIDE.md).
- Pour générer les diagrammes visuels, utilisez https://plantuml.com/fr/server ou tout outil compatible BPMN/UML.
