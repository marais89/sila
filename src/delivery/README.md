# Sprint 4 · Livraison et retour ordinaire · Ticket 36

Le calcul pur `ordinary_return` utilise les tarifs des deux trajets de la ligne acceptée. Le service `Delivery` conserve les preuves du livreur et déplace les soldes fictifs dans le schéma isolé de `sila_test`. Aucun paiement réel.

## Recette RET-01

Pour 100 kg de tomates du vendeur A, la réserve acheteur inclut 235 000 millimes de produit et 18 000 d’aller. La grille v3 donne 12 000 pour le trajet inverse. Chaque partie supporte 15 000. La restitution acheteur est de 238 000, portant son disponible de 47 000 à 285 000. La garantie du vendeur couvre sa part. Aucun prix de marchandise n’est versé. Pour 30 001 millimes, la part acheteur est de 15 000 et la part vendeur de 15 001.

## Rejeu et contrôle

Depuis la racine applicative, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider src/delivery`. Le jeu d’essai crée les tables avec `src.delivery.install(db)`. L’affectation est réservée au service interne de simulation. Une affectation associe un compte de livreur distinct du vendeur et de l’acheteur, une ligne et des bornes de température en degrés Celsius entiers. Le registre contrôle le mandat à chaque dépôt. Les valeurs 2 et 8 sont des données de test.

1. Après réservation, appeler `Delivery(db, registry).assign(eid, lot, courier, 2, 8)`. Transmettre chaque événement à `record(token, eid, lot, event)`. Un `Event` porte identifiant, nature, instant avec fuseau, référence fictive de preuve, poids entier en kg et température entière. Le poids attendu correspond à la quantité de tomates.
2. Consigner le départ `dispatch`, puis l’arrivée `arrival`. Le livreur ne peut pas émettre la réception ni la conformité à la place du client. Un refus `refusal` ou deux tentatives `absence` à des instants distincts avec preuves différentes permettent de consigner le retour `return`.
3. Après une coupure, envoyer les événements en ordre avec `sync(token, eid, lot, events)`. Chaque événement validé est durable dans le schéma temporaire. Un rejeu identique est sans effet. Un identifiant contradictoire arrête la reprise pour examen. Le terminal simulé fournit la liste à rejouer. Il n’y a pas de stockage matériel hors ligne.
4. Les écarts de poids ou de température gèlent la ligne pour revue. Un litige, un rappel ou un versement engagé interdisent le retour ordinaire. Une fois la preuve de retour acceptée, la transaction contrôle les comptes bloqués, restitue la part acheteur et paie les deux parts au transporteur. Le lot reste isolé, sans nouvelle disponibilité ni modification automatique du score.
