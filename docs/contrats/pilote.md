# #009 · Tests de contrat à écrire avant les routes

Proposition pour #013. Utiliser une horloge fixe et une base réinitialisée entre les cas. La projection publique suit #004. Tester d’abord le domaine puis le transport HTTP et le rendu. Le contrôle d’éligibilité n’autorise pas la diffusion réelle.

| Référence | Requête ou action | Assertion |
|---|---|---|
| ACC-01 | GET /v1/marche?q=tomate&family=vegetables&quality=I&unit=kg | 200 sans session, A et B, huile exclue. Vérifier les champs autorisés, pas seulement les valeurs |
| ACC-01 | GET /v1/lots/101?quantity=100 | 200, unité kg, prix net 2 350 millimes, total 235 000 hors transport, fraîcheur et aucune information privée |
| ACC-01 | GET /v1/lots/103 | Huile en litres. Pas de conversion implicite du volume en poids |
| ACC-01 | Lot privé, retiré puis identifiant inconnu | 404 avec même structure publique et aucune donnée privée |
| ACC-02 | POST /v1/lots avec un particulier authentifié et des données valides | 403 proposé, aucun lot ni événement de publication créé. Un 404 ou 405 ne prouve pas le contrôle |
| CAT-01 | Évaluer un professionnel avec justificatif absent, expiré puis valide | Motif et maintien en contrôle dans les deux premiers cas. Témoin admis au contrôle métier, diffusion toujours désactivée |
| PRX-01 | Quantités 40, 50, 90 et 100 sur 101 | 2 500, 2 400, 2 400 et 2 350 millimes/kg. Un seul palier puis respect du plancher privé |
| PRX-01 | Quantités 13 et 0 sur 101 | 422 et aucune mutation. Le pas est défini par produit |

Pour chaque KO, enregistrer le nom du test, le diff attendu/observé, la révision et les effets persistés. Écarter les erreurs de configuration avant de qualifier un échec métier. Les quatre cas restent à exécuter sur le futur service.
