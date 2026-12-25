# Sprint 1 · #013 · État initial des contrats

Depuis la racine du dépôt, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -q -rs -p no:cacheprovider tests/pilot`. Utiliser le mode d’import pytest standard. Ne jamais comptabiliser un cas ignoré comme une réussite. Pour le passage en recette, exiger zéro cas ignoré et les preuves de chaque contrôle.

Le premier lancement donne un contrôle de cohérence des données réussi et 26 cas fonctionnels non exécutés. Le cahier Gherkin comprend aussi huit exemples UX-01 prévus pour la recette navigateur. Le code de sortie de pytest seul ne vaut donc pas validation. Les contrôles HTTP et domaine de cette première version ne remplacent pas les vérifications HTML, du cache et des effets différés du cahier.

## Raccordement

L’adaptateur local `sila_pilot_adapter.py` doit fournir le gestionnaire de contexte `open_pilot(now=...)` sur le vrai service et une base de test jetable. Utiliser les données de #007, le contrat #009 et les profils de #005. Ne jamais simuler les réponses ou donner au navigateur le pouvoir de fixer son rôle.

- `snapshot()` retourne une copie indépendante comparable des lots, offres, stocks, soldes et événements de publication. Les six états invisibles sont chargés avant cet instantané. `hidden_id(state)` et `unknown_id` désignent des identifiants distincts.
- `client(profile)` utilise l’application ASGI réelle et une identité de test côté serveur. `validate_lot` lève une erreur pour une charge invalide. `can_publish` vérifie le mandat dans le domaine. `eligibility` traduit les statuts et motifs métier en codes stables. `quote` appelle le calculateur de prix réel.
- L’horloge est fixe. Annuler les écritures et libérer les ressources à chaque sortie, y compris sur échec. Aucun accès à la production.

## Ordre de travail

Pour éviter une dépendance circulaire, distinguer la livraison des tests de leur premier échec fonctionnel. Revoir d’abord les contrats #013. Lors du raccordement des composants #014 à #017, enregistrer par référence le premier échec métier sur une interface appelable, avant la correction. Rejouer après correction puis après refactorisation. Une indisponibilité technique n’est jamais une preuve de défaut métier. Conserver #013 ouvert jusqu’à la décision de revue de ce découpage.
