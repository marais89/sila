# Grilles de transport · #026

L’aller et le retour sont deux tarifs indépendants. La clé de recherche comprend la version applicable à la date du devis, les délégations ordonnées, le service et le poids facturable mesuré. Les tranches sont ouvertes à gauche et fermées à droite. Les montants sont en millimes. Un volume en litres exige un poids distinct.

## Recette sur la grille fictive v3

| Trajet standard | 100 kg | 101 kg | 200 kg |
|---|---:|---:|---:|
| Korba vers La Marsa | 18 000 | 24 000 | 24 000 |
| La Marsa vers Korba | 12 000 | 18 000 | 18 000 |

TRP-01 exige une seule tranche par trajet et par service. Rejeter les poids nuls, négatifs ou hors couverture, les doublons, trous et chevauchements. Contrôler chaque sens avant de proposer la vente. Une grille Froid ne remplace jamais une grille Standard. La source des exemples est `../../../05-recette/grille-v3.csv`.

TRP-02 propose 19 000 millimes pour le premier tarif aller Standard en v4. Un second agent distinct valide une date future. Tester le refus de l’auto-approbation et de la rétroactivité. Basculer atomiquement à la date d’effet UTC. À cet instant, un nouveau devis à 100 kg vaut 19 000. Une transaction v3 conserve 18 000. Un devis recalculé doit être reconfirmé. Conserver les versions approuvées immuables et la trace des deux décisions.

## Utilisation dans le pilote

Depuis la racine de sila-app, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider db/transport` avec PostgreSQL de test démarré.

```python
from db.transport import demo_grid

grid = demo_grid()
fare = grid.quote("Korba", "La Marsa", "Standard", 100, now)
assert (fare.version, fare.outbound, fare.inbound) == (3, 18000, 12000)
```

Le service serveur fournit l’instant avec fuseau, le poids facturable en kg entier ou Decimal et les identifiants internes des agents. La grille de démonstration est une copie de la v3. Les 32 tranches couvrent chacune des 16 combinaisons orientées et services de 0 kg exclu à 200 kg inclus. Les identifiants et dates d’approbation de cette version initiale sont fictifs.

Une proposition `grid.propose(rows, effective, author, now)` renvoie un identifiant à usage unique. L’appel `grid.approve(key, approver, now)` retourne une édition immuable et invalide les propositions concurrentes fondées sur la même version. Les propositions restent en mémoire. Les lectures utilisent un instantané unique pour les deux sens. Le devis conserve les deux prix et la version. Le service des ordres doit demander un nouvel accord si la version ou le montant change.

## Stockage PostgreSQL de test

Le module `storage` travaille sur une transaction isolée de `sila_test`. Installer la table par `install(conn)`, enregistrer chaque édition approuvée par `append(conn, edition)`, puis recharger par `load(conn)`. Les colonnes de la table `transport_grid` sont la version entière unique, la date d’effet, les deux identifiants fictifs distincts et leurs horodatages, et le document JSONB des tranches. Chaque tranche porte origine, destination, service, bornes en kg et prix en millimes. L’intégralité des éditions est conservée pendant la vie du schéma de test.

La clé primaire ordonne la relecture et interdit deux versions identiques. La date d’effet est unique. Une édition s’insère en une seule écriture sous READ COMMITTED. Un conflit d’unicité impose d’annuler la transaction, de recharger la grille et de soumettre une nouvelle proposition. Ne jamais publier en mémoire partagée une édition avant la réussite de la transaction. L’application valide la couverture à l’écriture et à la relecture. Le pilote ne fournit aucun accès SQL aux clients. Le retour arrière `uninstall(conn)` est réservé au schéma jetable et supprime tout son historique tarifaire.
