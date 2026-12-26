# Contrat transactionnel du simulateur · #027

La révision 001 est additive dans un schéma vide dédié par simulation. Elle ne modifie ni les données v0.1 ni le catalogue. Le compte et la base PostgreSQL doivent tous deux être `sila_test`. Les identifiants sont fictifs. Aucun appel de paiement ou de livraison.

## Modèle de données

| Relation | Identité et contrôle |
|---|---|
| stock | Un lot par identifiant, quantité entière dans l’unité du lot et version à incrémenter à chaque consommation. |
| quote | Proposition immuable par identifiant et version positive, acheteur, échéance UTC et une ou deux lignes JSON. Chaque ligne porte lot, qty et amount en millimes avec l’aller. |
| consent | Acceptation explicite distincte. L’acheteur, la version et les lignes doivent correspondre à la proposition. L’instant simulé fourni par le serveur précède strictement l’échéance. |
| execution | Identifiant stable, contenu canonique privé, clé de rejeu unique par acheteur. Référence obligatoire à l’accord. La même version de devis ne s’exécute qu’une fois. |
| reservation | Une seule ligne par exécution et lot. Quantité et montant strictement positifs. Pour une exécution liée à un devis, l’ensemble des lignes est contrôlé à la validation de la transaction. |
| outbox | Un événement interne par exécution. Le moteur le crée dans la même transaction que les réservations. |
| transfer et ledger | Référence unique, deux comptes distincts et montant entier positif. La vue expose deux écritures de signes opposés. Une recharge peut exister sans exécution. Un correctif exige un nouveau transfert compensatoire. |

Les index uniques couvrent les clés métier, le rejeu par acheteur et les recherches de réservations par exécution. Le contrat concerne des plans de petite taille, sans historique de prix ni média dans les clés. Les données de simulation restent internes.

## Exécution et vérification

Depuis `sila-app` avec le serveur local démarré, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -p no:cacheprovider -q db/transactions`. Le premier essai échouait à l’import de sandbox. La suite vérifie la montée, la descente puis la remontée, les références croisées, les lignes manquantes, l’équilibre et deux demandes concurrentes de la dernière unité.

Utiliser `with sandbox() as db` puis `with db.begin() as conn` pour chaque transaction. Le moteur local utilise READ COMMITTED. Pour plusieurs lots, prendre les verrous dans l’ordre des identifiants, relire quantité et version, abandonner toute l’opération en cas de conflit. Attente du verrou limitée à dix secondes. Après une réponse perdue, rejouer uniquement la même clé et le même contenu.

La descente `db.migrate("base")` retire les seules relations et fonctions de la révision 001. Elle détruit les données fictives de ce schéma. Repartir d’un schéma vide avec `db.migrate("001")`. Le contexte nettoie le schéma aléatoire après fermeture des connexions, y compris si une exception remonte. Aucune mesure de charge de production ni restauration de données réelles n’est couverte.
