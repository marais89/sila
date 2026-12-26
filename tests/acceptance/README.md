# Recette navigateur du pilote · #020

Préparer la base isolée et le service local de démonstration sur `http://127.0.0.1:8787/`. Utiliser les seules données synthétiques de #014. Les tests ne créent pas de base et ne démarrent pas le serveur. Chrome doit être installé. La variable `CHROMIUM_PATH` permet de désigner son exécutable.

Depuis la racine du dépôt applicatif, avec le même service et la même révision que les tests métier :

```powershell
infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --tb=short tests/acceptance
```

Les huit parcours UX-01 combinent le français et l’arabe en RTL avec des écrans de 320, 390, 768 et 1 280 pixels de large. Ils utilisent le clavier, puis le tactile pour rechercher l’huile. Le mode sombre est demandé à 320 et 768 pixels. La première demande de tomates est interrompue dans le navigateur, et sa relance est retardée de 300 ms. Toutes les réponses reçues proviennent du serveur local. Les contrôles portent sur le focus, les états réseau, le nombre de relances, les filtres restaurés, la fraîcheur du devis indicatif après modification et la largeur du document.

Quatre parcours supplémentaires rejouent les fiches ACC-01 / PRX-01 en deux langues, l’erreur de quantité, l’absence de distinction entre fiche masquée et inconnue, et le parcours tactile sans JavaScript. Les tests métier, les refus d’accès, les états du stockage et le rendu d’un indice ancien sont contrôlés séparément. Ne pas déduire d’une exécution navigateur que ces contrôles sont eux aussi réussis.

Chaque exécution conserve les captures et mesures locales dans `.artifacts/<horodatage UTC>/`, hors Git. Le manifeste SHA-256 `sources.json` permet de comparer les fichiers de travail lors de la recette et de la livraison. Associer à la synthèse la révision Git, le nombre de cas, les erreurs, les contrôles non exécutés et les limites. En cas d’écart, conserver le premier résultat et rejouer après correction. Les contrôles automatiques ne remplacent ni la relecture linguistique ni une revue manuelle de l’accessibilité.
