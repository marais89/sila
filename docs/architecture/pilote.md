# ADR 001 · Consultation publique du marché

**#004 · SILA-02 · 25 décembre 2026 · décision pour le pilote**
Base locale `sila-app`, branche `main`, révision `0377938`. Le dépôt contient des documents et des outils de pilotage. Aucun service Python applicatif à reprendre n’y a été identifié. La cible retenue est le dépôt local sila-app avec le socle technique infra/local de #008, sans import de code externe. Si ce socle est fourni, comparer son architecture, ses versions et ses migrations avant toute initialisation.

## Décision

Un monolithe Python modulaire sert deux vues du même modèle public. FastAPI et Pydantic définissent le contrat JSON. Jinja2 produit les pages HTML utilisables sans script et HTMX améliore les filtres. PostgreSQL conserve les lots, les habilitations et les prix en millimes. SQLAlchemy et psycopg isolent la persistance, Alembic versionne les migrations. #012 vérifiera les versions maintenues et figera un ensemble compatible avant le premier test.

Le calcul et le filtrage côté serveur évitent deux interprétations des prix ou des droits. Une application monopage ajouterait un client à synchroniser. Des microservices ajouteraient des échanges réseau pour lire un seul catalogue. Réexaminer ces choix si les mesures révèlent une saturation indépendante ou un besoin hors ligne. La cible de consultation proposée est un 95e centile serveur inférieur à 500 ms, à mesurer séparément du rendu mobile. Le traitement différé des indices, la diffusion SSE, les ordres et les paiements restent hors de ce premier lot.

```mermaid
flowchart LR
    U[Visiteur] --> H[Pages HTML et fragments]
    U --> A[API JSON v1]
    H --> S[Consultation publique]
    A --> S
    S --> E[Éligibilité et visibilité]
    E --> R[Lecture catalogue]
    R --> P[(PostgreSQL de test)]
    E --> C[Prix par quantité]
    C --> V[Projection publique autorisée]
    V --> H
    V --> A
```

Le service de consultation valide la requête, fixe l’instant UTC, filtre côté serveur et calcule les montants à partir d’une lecture cohérente. Il retourne un objet fermé dont le schéma interdit toute propriété supplémentaire. Ni la vue HTML ni l’API ne sérialisent d’entité SQL. Le contrôle distinct de publication #015 évalue les dossiers de test côté serveur. Un refus doit résulter du contrôle métier et ne créer aucun lot. Aucune publication effective.

## Contrat de lecture retenu pour #009 et #017

L’API utilise le préfixe `/v1` pour les deux ressources. Le chemin non versionné `/lots/{id}` est réservé à la page HTML. Préparer les deux opérations et leurs exemples dans OpenAPI avant #018. Les paramètres ci-dessous sont les conventions du pilote, sans modifier les règles du cadrage.

| Requête publique sans session | Entrées et réponse |
|---|---|
| `GET /v1/marche?q=tomate&family=vegetables&quality=I&unit=kg` | Filtres facultatifs combinés par ET. Recherche textuelle sur le nom localisé, sans distinction de casse. Codes de famille, qualité et unité exacts. Page `page` entière ≥ 1, `size` de 1 à 50, valeurs initiales 1 et 20. Tri par identifiant croissant. Réponse 200 avec `items` de fiches, `page`, `size`, `total` après filtrage. Aucun résultat donne une liste vide. Prix pour un pas par défaut. |
| `GET /v1/lots/101?quantity=100` | Identifiant entier positif. Quantité facultative, un pas par défaut, entière, positive, multiple du pas et disponible. Réponse 200 avec la fiche ci-dessous. Le prix indicatif n’engage ni ne réserve le stock. |

Répondre en JSON UTF-8. Sélectionner la langue selon `Accept-Language` (fr ou ar, défaut fr), renseigner `Content-Language`, `Vary: Accept-Language` et `Cache-Control: no-store`. Les unités sont stables quelle que soit la langue. Les instants sont au format RFC 3339 UTC. Exemple de fiche A à l’instant fictif des [données pilotes](../donnees/pilote.md).

```json
{
  "id": 101,
  "family": "vegetables",
  "name": "Tomate ronde",
  "quality": "I",
  "packaging": "Caisse de 10 kg",
  "origin": "Korba",
  "unit": "kg",
  "step": 10,
  "available": 200,
  "quantity": 100,
  "unit_price_millimes": 2350,
  "subtotal_millimes": 235000,
  "as_of": "2026-12-25T09:00:00Z",
  "market_index": null,
  "freshness": "insufficient_data"
}
```

La catégorie commerciale utilise le champ `quality`. Le conditionnement `packaging` est un libellé localisé. Pour H (103), le contrat expose `family=oils`, `quality=virgin` (vierge), `packaging=Bidon de 5 L` en français, `unit=L`, `step=5`, `available=40`. Le volume demandé par défaut est 5 L à 12 000 millimes/L, soit 60 000 millimes. Le poids logistique reste privé. Pour ACC-02, voir le [contrat des refus](../contrats/pilote.md).

Le sous-total exclut le port. Le prix net par unité applique une remise unique au plus haut seuil atteint, arrondit au millime puis respecte le plancher privé et le minimum d’un millime. Le calcul du prix est indépendant de l’indice affiché. Pour le pilote, des prix fixes et un indice absent donnent `market_index: null` et `freshness: "insufficient_data"`. Un indice de test renseigné contient `unit_price_millimes` et `calculated_at` avec fraîcheur `fresh` ou `stale` explicitement fournie. Aucune synthèse de ventes ni règle de délai inventée. #024 et #025 instruisent la méthode.

| Situation | Réponse et contrôle |
|---|---|
| Identifiant inexistant, brouillon, suspension, rappel, épuisement, expiration ou autorisation invalide | 404 identique `{"code":"lot_not_found"}`. Vérifier la visibilité avant de révéler le pas ou la disponibilité. |
| Paramètre invalide, quantité hors pas ou supérieure au disponible d’un lot visible | 422 `{"code":"invalid_parameter","field":"quantity"}` avec le nom du champ concerné. N’émettre ni valeur brute ni trace interne. |
| Lecture indisponible | 503 `{"code":"catalogue_unavailable"}`. Proposer une nouvelle tentative dans la page. |

Ne diffuser que des lots ouverts, éligibles, non expirés, avec offre active, stock suffisant et aucune mesure de rappel. Exclure les médias en quarantaine. Le modèle public ne contient ni adresse exacte, ni coordonnées, justificatif, identifiant de compte, plancher, solde ou ordre. Vérifier également l’absence de ces champs dans les fragments, les erreurs, les journaux et les caches. La page affiche une invitation à se connecter pour acheter.

## Passage à l’implémentation

#003 confirme la comparabilité, #006 les données sensibles, #007 le [plan de migration](../donnees/pilote.md) et #009 les assertions de contrat. #013 capture les premiers échecs ACC-01, ACC-02, CAT-01 et PRX-01 selon le [cahier](../demarrage.md). #014 et #016 précèdent la lecture avec #015. #017 expose la projection, #018 vérifie notamment le français et l’arabe RTL. #019 à #021 examinent sécurité, TNR et conformité métier sur la même révision. Cette ADR ne vaut ni visa ni preuve d’exécution.
