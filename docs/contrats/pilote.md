# #009 · Tests de contrat à écrire avant les routes

Contrat du pilote pour #013. Importer les [données fictives #007](../donnees/pilote.md) et figer l’horloge au 25 décembre 2026 à 09 h UTC. Réinitialiser la base de test entre les cas. Appliquer le [schéma public fermé #004](../architecture/pilote.md) et rejouer le [cahier QA #005](../recette/pilote.feature). Tester d’abord le domaine, puis le transport HTTP et le rendu. Le contrôle d’éligibilité n’autorise pas la diffusion réelle.

| Référence | Requête ou action | Assertion |
|---|---|---|
| ACC-01 | GET /v1/marche?q=tomate&family=vegetables&quality=I&unit=kg | 200 sans session, A puis B, quantité 10 par défaut, total 2. Huile et tomate II exclues. Vérifier la liste exacte des champs publics |
| ACC-01 | GET /v1/lots/101?quantity=100 | 200, unité kg, prix net 2 350 millimes, total 235 000 hors transport, fraîcheur et aucune information privée |
| ACC-01 | GET /v1/lots/103 | 200, huile vierge en bidon de 5 L. Quantité par défaut 5 L à 12 000 millimes/L, soit 60 000 millimes. Aucune conversion en poids |
| ACC-01 | GET /v1/lots/{id}?quantity=13 sur un lot privé, retiré puis un identifiant inconnu | 404 identique `{"code":"lot_not_found"}` avant tout contrôle de pas. Lot absent de la liste et du total |
| ACC-02 | POST /v1/lots avec un particulier authentifié et une fiche de lot valide | HTTP 403 et corps exact `{"code":"publication_forbidden"}`. Vérifier le refus d’habilitation au niveau du service puis de la route. Un 404, 405 ou 422 ne valide pas ce cas |
| CAT-01 | Évaluer le dossier d’un professionnel mandaté, justificatif absent puis expiré à l’instant du contrôle | Résultat métier « en contrôle », motif privé « justificatif manquant » ou « justificatif expiré » selon le cas |
| CAT-01 | Même professionnel avec justificatif valable jusqu’au lendemain, puis mandat révoqué à justificatif constant | Résultat « éligible » pour le témoin. En cas de révocation, bloquer avec motif privé. Dans les deux cas, aucune publication |
| PRX-01 | GET /v1/lots/101?quantity={kg} puis calcul direct du domaine | Sur les quantités valides, réponse 200 et mêmes montants entiers que dans la table ci-dessous |
| PRX-01 | Quantités 0, 13 et 210 sur 101 | 422 et corps exact `{"code":"invalid_parameter","field":"quantity"}`. Respectivement quantité nulle, pas invalide et stock dépassé. Aucun arrondi de la quantité |

### ACC-02 · Demande valide de contrôle des droits

Créer dans la fixture le produit fictif `501` correspondant à la tomate ronde des lots A et B, unité kg, caisse de 10 kg. Le code de lot ci-dessous est libre au début de chaque essai. À l’instant fixé, envoyer `POST /v1/lots` avec `Content-Type: application/json` et le corps suivant.

```json
{
  "product_id": 501,
  "lot_code": "TEST-ACC-02",
  "origin": "Korba",
  "quality": "I",
  "quantity": 100,
  "expires_at": "2026-12-27T09:00:00Z"
}
```

Le produit de test porte l’unité et le conditionnement. Le serveur déduit l’acteur, son profil et ses droits du contexte authentifié. Aucun de ces éléments ne provient du corps de la requête. Tester d’abord que le validateur de la fiche accepte cet exemple. Ensuite, rejouer la même demande pour chacun des quatre profils authentifiés ci-dessous, avec les autres conditions satisfaites.

| Profil simulé | Cause interne du refus |
|---|---|
| Particulier | Vente non autorisée pour ce profil |
| Professionnel suspendu | Suspension en vigueur à l’instant du contrôle |
| Professionnel au mandat échu | Fin du mandat atteinte à l’instant du contrôle |
| Professionnel avec mandat achat seul | Pouvoir de vente absent |

Pour tous, vérifier le même 403 et le même corps public indiqués dans la table ACC-02. Le motif détaillé reste interne. Vérifier séparément le témoin CAT-01 éligible au niveau du service de domaine pour exclure une interdiction uniforme sans contrôle des droits. Le pilote ne publie aucun lot.

### Valeurs de référence pour A

Appliquer le plus haut palier atteint à toute la quantité. Arrondir au millime, puis respecter le plancher privé avant multiplication. Tous les sous-totaux excluent le transport.

| kg | unit_price_millimes | subtotal_millimes |
|---:|---:|---:|
| 40 | 2500 | 100000 |
| 50 | 2400 | 120000 |
| 60 | 2400 | 144000 |
| 90 | 2400 | 216000 |
| 100 | 2350 | 235000 |
| 110 | 2350 | 258500 |
| 200 | 2350 | 470000 |

### Preuves de non-mutation

Comparer avant et après les identifiants de lots et d’offres, leurs stocks et les événements de publication. Les lectures, refus et contrôles d’éligibilité laissent ces données inchangées. Un journal de refus expurgé est distinct d’un événement de publication. Aucun champ privé, motif de contrôle ou lien vers un média en quarantaine dans les réponses publiques, caches ou erreurs.

Pour chaque KO, enregistrer le nom du test, le diff attendu/observé, la révision et les effets persistés. Écarter les erreurs de configuration avant de qualifier un échec métier. Les quatre cas restent à exécuter sur le futur service.
