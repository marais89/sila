# Sprint 1 · #013 · État initial des contrats

Depuis la racine du dépôt, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -q -rs -p no:cacheprovider tests/pilot`. Utiliser le mode d’import pytest standard. Ne jamais comptabiliser un cas ignoré comme une réussite. Pour le passage en recette, exiger zéro cas ignoré et les preuves de chaque contrôle.

Le premier lancement donne un contrôle de cohérence des données réussi et 26 cas fonctionnels non exécutés. Le cahier Gherkin comprend aussi huit exemples UX-01 prévus pour la recette navigateur. Le code de sortie de pytest seul ne vaut donc pas validation. Les contrôles HTTP et domaine de cette première version ne remplacent pas les vérifications HTML, du cache et des effets différés du cahier.

## Raccordement

L’adaptateur local `sila_pilot_adapter.py` doit fournir le gestionnaire de contexte `open_pilot(now=...)` sur le vrai service et une base de test jetable. Utiliser les données de #007, le contrat #009 et les profils de #005. Ne jamais simuler les réponses ou donner au navigateur le pouvoir de fixer son rôle.

- `snapshot()` retourne une copie indépendante comparable des lots, offres, stocks, soldes et événements de publication. Les six états invisibles sont chargés avant cet instantané. `hidden_id(state)` et `unknown_id` désignent des identifiants distincts.
- `client(profile)` utilise l’application ASGI réelle et une identité de test côté serveur. `validate_lot` lève une erreur pour une charge invalide. `can_publish` vérifie le mandat dans le domaine. `eligibility` traduit les statuts et motifs métier en codes stables. Le calcul du prix du domaine utilise directement `src.pricing.quote`, sans adaptateur HTTP.
- L’horloge est fixe. Annuler les écritures et libérer les ressources à chaque sortie, y compris sur échec. Aucun accès à la production.

## Ordre de travail

Pour éviter une dépendance circulaire, distinguer la livraison des tests de leur premier échec fonctionnel. Revoir d’abord les contrats #013. Lors du raccordement des composants #014 à #017, enregistrer par référence le premier échec métier sur une interface appelable, avant la correction. Rejouer après correction puis après refactorisation. Une indisponibilité technique n’est jamais une preuve de défaut métier. QA a confirmé ce découpage. QA conserve la responsabilité du raccordement dans tests/pilot sous réservation exclusive. Les développeurs transmettent les interfaces au fil des tickets. Le jalon de #013 porte sur les contrats soumis à revue. Les preuves de première exécution sont requises sur #015, #016 et #017, puis reprises en #020.

Après revue, la suite initiale de 33 contrôles fonctionnels a été complétée par trois refus de quantité dans le domaine. Dix des 36 contrôles fonctionnels sont donc indépendants du transport HTTP. La fixture de liste contient quatre lots visibles (A, B, H et le témoin de classe II), avec six autres lots non visibles. Pour chaque lot masqué, répéter deux fois lecture de liste et détail afin de vérifier le décompte et la politique de cache.

## Journal QA · PRX-01 · #016

Sur la base `e78d734`, lancer depuis la racine de sila-app la commande suivante. Les empreintes SHA-256 abrégées ci-dessous identifient les versions locales de `src/pricing/__init__.py` avant commit.

```powershell
infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --tb=line tests/pilot -k PRX_01_domain
```

1. **Rouge** · `6e9f939a0996`. Sur dix cas sélectionnés, 40 kg passe et neuf cas échouent. Le moteur renvoie le prix brut de 2 500 millimes/kg pour 50, 60, 90, 100, 110 et 200 kg. À 100 kg, il donne 250 000 au lieu de 235 000 millimes. Il accepte aussi 0, 13 et 210 kg au lieu de lever `InvalidQuantity`. Les 27 autres contrôles sont hors sélection.
2. **Vert** · `e81e26d09a71`. Les sept seuils du calculateur réel et les trois quantités invalides passent. La jonction PostgreSQL vérifie aussi A, B et H avec les paliers lus dans le schéma jetable.
3. **Régression** · Le 26 décembre, exécution de `python -B -m pytest -q -p no:cacheprovider db/catalogue src/pricing tests/pilot` avec le Python du projet. 59 réussites, dont 5 contrôles PostgreSQL, 43 tests du moteur, 10 cas de prix du domaine et 1 vérification documentaire. Les 26 autres cas de tests/pilot attendent encore les interfaces #015 et #017. Aucun visa de recette HTTP.
