# Sprint 0 · Lancé le 25 décembre 2026

Objectif — préparer le premier développement testable du catalogue Sila, sans engagement financier. Base locale sila-app 0377938, AI-Factory 80553df. Les priorités et les dépendances sont dans [le plan Kanban](../tickets.md). Aucun changement du registre de validation du dossier initial.

| Tickets | Travail de démarrage | Condition de passage |
|---|---|---|
| #002–003 | Cadrage du sprint, rôles, jeux fictifs, droits | Relecture métier et QA |
| #004–007 | Architecture, cahier de tests, sécurité, données | Contrats cohérents avec les quatre scénarios et les contrôles d’accès |
| #008–010 | Cible Git, intégration, contrat backend, ergonomie | Relecture des interfaces et conditions de test |
| #011 | Faisabilité par circuit | Avis écrits avant ouverture réelle. Le pilote reste fictif |
| #012 | Environnement et contrôles reproductibles | Installation locale vérifiée. CI, migrations et essai sur copie propre à démontrer |

Le premier passage vise ACC-01, ACC-02, CAT-01 et PRX-01. Le ticket #013 reste en attente des prérequis #005, #006, #009 et #012. Après validation, conserver le premier échec métier puis sa correction et les résultats de non-régression. Ne pas traiter les tests du simulateur comme une recette applicative.

Point de reprise — relire les rapports du tableau et les chemins réservés. Comparer les documents de chaque rôle aux critères de son ticket. N’enregistrer un visa qu’après avis explicite et sur la révision concernée. Les éventuels défauts de conception reviennent à leur auteur avant le développement.
