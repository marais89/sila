# Recette Sila · Ticket 43

## Résultats du 26 décembre 2026

La [matrice de résultats](results-57959c6.csv) correspond au code applicatif du pilote intégré sous `57959c6`. La sélection sprint a réussi 63 tests en 61,58 secondes et couvert les 35 références fonctionnelles. Les exécutions liées ne s’additionnent pas car une fonction peut servir plusieurs cas. Les 41 contrôles rapides ont pris 3,67 secondes lors d’un passage distinct. Ces mesures dépendent de la charge du poste.

Le navigateur refusait initialement la sélection de profil. Après passage à la politique de provenance de même origine, les contrôles d’interface et d’API ont réussi. La clôture avait subi une attente de verrou entre scénarios concurrents. Le rejeu en série avec réutilisation des connexions a validé le fichier de référence, l’interruption et le millime impair vendeur. La campagne exhaustive est réservée à la phase finale.

Depuis la racine de sila-app dans le dépôt parent, utiliser l’environnement du projet sous Windows. Conserver le CSV de référence du dossier voisin 05-recette pour FIN-01. Les trois modes sont indépendants. Les tests de données utilisent uniquement sila_test. Chaque scénario transactionnel réutilise ses propres connexions et détruit son schéma en sortie.

| Commande | Utilisation | Prérequis |
|---|---|---|
| `& $v -B tests/release/verify.py fast` | Contrôles rapides de calcul, plafonds, droits et vérification des rapports. Mode par défaut. | Python du projet |
| `& $v -B tests/release/verify.py sprint` | Sélection des scénarios de la [matrice](matrix.csv), sans rejouer les fonctions communes. Vérifie aussi les cinq profils par API. | PostgreSQL, Chrome, espaces sur 8789 |
| `& $v -B tests/release/verify.py full` | Campagne applicative complète locale. Le catalogue SQL et les contrôles historiques du navigateur sont isolés pour éviter les collisions d’import. | Prérequis précédents et catalogue sur 8787 |

## Préparation

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& infra/local/sila.cmd start
```

Si les serveurs ne sont pas actifs, lancer chacun dans un terminal séparé à la racine de sila-app. Ne pas multiplier les instances.

```powershell
& infra/local/.venv/Scripts/python.exe -B -m uvicorn web.accounts.app:app --host 127.0.0.1 --port 8789
& infra/local/.venv/Scripts/python.exe -B -m uvicorn src.catalogue:create_app --factory --host 127.0.0.1 --port 8787
```

Lancer les contrôles en série. Les tests de concurrence ouvrent eux-mêmes les transactions simultanées nécessaires. Plusieurs campagnes en parallèle peuvent se disputer le verrou des écritures et provoquer de fausses alertes.

## Lecture des preuves

Chaque lancement écrit le chemin de son dossier temporaire. Utiliser `--out` avec un dossier distinct pour conserver les rapports XML JUnit hors Git. Les cinq tests les plus longs sont indiqués. Le vérificateur contrôle le module et la fonction exacts, accepte leurs paramètres pytest et refuse les cas absents, ignorés ou en échec. La matrice inclut les scénarios combinés, par exemple RET-02 à RET-04 dans le même test. Le nombre de tests pytest diffère donc du nombre d’objectifs.

Le mode sprint vérifie les fonctionnalités du pilote. Les essais d’un établissement de paiement, le rappel sur le terrain, la restauration complète de production et l’accessibilité avec lecteur d’écran ne peuvent pas être certifiés par ces commandes. Consulter le [bilan de sécurité](../../audits/release/README.md) et la [décision par filière](../../validation/ouverture/decision.md).
