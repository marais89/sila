# Décision par filière · Sprint 4

**Ouverture réelle refusée.** Le périmètre demeure le simulateur local avec comptes fictifs, catalogue de démonstration et base de test. Aucune commande réelle, collecte de fonds ou mise en production n’est autorisée par la recette.

| Filière | Circuit | Décision | Éléments à fournir avant réexamen |
|---|---|---|---|
| Tomate | B2B | Bloqué | Avis sur opérateurs, mandat, prix et facturation. Preuves de transport et exercice de rappel. |
| Tomate | B2C | Bloqué | Avis sur vente au particulier, informations préalables, retours et recours. Preuves de conservation et de rappel. |
| Huile | B2B | Bloqué | Avis par conditionnement et circuit, justificatifs de lot et poids de transport mesuré. |
| Huile | B2C | Bloqué | Avis de vente au particulier, information sur quantité et conditionnement, traitement des retours et rappels. |

Les contrôles communs restent ceux du [registre des circuits](../../decisions/circuits/ouverture.md) et du [contrat de simulation](../../decisions/partenaire/simulation-v1.md). Le ticket 11 reste ouvert. Le ticket 32 valide seulement les hypothèses du simulateur. Les épreuves de versement réel, de remboursement, de confirmation tardive et de rapprochement avec un partenaire restent à fournir hors Git. Une démonstration locale ne vaut ni avis externe ni homologation.

## Conditions d’un nouvel examen

Le [bilan de recette ciblée](../../tests/release/README.md) et la [revue de sécurité](../../audits/release/README.md) valident le périmètre fictif seulement. Le porteur a tranché le partage d’un millime impair pour le simulateur. Le vendeur supporte le millime supplémentaire. Cette décision reste à confirmer dans les accords applicables avant exploitation.

1. La direction et ses conseils documentent pour chaque circuit le rôle, les mandats, les règles de prix, de facturation et de traitement des données. Consigner la portée et l’échéance des preuves.
2. Le partenaire habilité et la comptabilité vérifient les limites, la garantie vendeur, les délais de réserve et les compensations. Rapprocher les preuves externes avec les écritures, sans communiquer de données bancaires.
3. La logistique et le responsable sanitaire fournissent un compte rendu de terrain couvrant la chaîne du froid, l’absence, la reprise hors connexion et un rappel multiacheteur sans remise en circulation.
4. L’équipe technique traite les points bloquants de la [revue de sécurité](../../audits/release/README.md), vérifie l’identité effective de chaque acteur et rejoue la recette sur la révision retenue.

Le porteur statue séparément par produit et circuit à réception des preuves. Aucun déploiement automatique.
