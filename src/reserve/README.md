# Réservations du pilote · PAY-01 et PAY-05

Exécuter depuis `sila-app` avec PostgreSQL local actif.

```powershell
& infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider src/reserve
```

Dans un contexte temporaire `db.transactions.sandbox()`, appeler `src.reserve.install(db)`. Charger le stock des lots A et B et les comptes de démonstration comme dans `test_reserve.py`. Le serveur fournit un registre d’habilitations, une session fictive, un plan immuable issu de `Book.approve`, une clé de rejeu et une date UTC. Ne jamais construire ce plan à partir de valeurs monétaires fournies par le navigateur.

`reserve(db, registry, token, key, plan, now)` renvoie une référence d’exécution. Le moteur vérifie l’acheteur, les liens de contrôle, le plafond et l’échéance. Les vendeurs fictifs A et B ont le même identifiant que leurs lots respectifs. Le contrôle des soldes, la consommation du stock et les écritures de chaque ligne partagent une transaction. Les mouvements monétaires du pilote sont sérialisés par le verrou transactionnel PostgreSQL 33001. Un échec sur B annule également les écritures de A. Les deux comptes de blocage par ligne sont accessibles via `accounts(execution_id, lot_id)`.

Pour 100 kg de A, l’acheteur doit disposer de 253 000 millimes et le vendeur de 15 000. Un millime manquant chez un seul des deux suffit au refus. Le vendeur garantit le millime supplémentaire si la somme des deux trajets est impaire. Avant réception, `cancel(db, registry, token, execution_id, lot_id, now)` restitue les deux soldes, rétablit le stock de cette ligne et incrémente sa version. Le rejeu d’une annulation déjà effectuée ne produit aucun mouvement.

## Incident simulé

Passer `timeout=True` pour enregistrer une tentative abandonnée dans `reserve_incident`. La réservation ne consomme aucun solde ni stock. Conserver la clé de demande et le devis, sans les réexécuter. Le simulateur interne appelle `reconcile(db, buyer, key, quote_id, now, confirmed=True)` pour matérialiser une compensation unique après confirmation tardive, ou `confirmed=False` pour une réponse négative. Une réponse contradictoire exige une revue. Une nouvelle tentative nécessite une nouvelle proposition et une nouvelle clé.

Les opérations et confirmations restent internes à la simulation. Aucune preuve bancaire ni disponibilité de fonds réels ne peut être déduite des résultats.
