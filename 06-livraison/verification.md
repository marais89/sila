# Vérifications de la version 0.1

Essais locaux du 24 décembre 2026. Le dossier contient des exemples exécutables de règles. Une recette de l’application déployée sera nécessaire lorsque ses services auront été développés.

## Résultats

| Contrôle | Constat |
|---|---|
| Tests Python | 21 réussis sur le prix, les quantités, la limite, le plan à deux vendeurs, l’indice, les mouvements, les retours et la clôture. |
| Intégration PostgreSQL | 3 réussis. Création et annulation du schéma, stockage d’un exemple binaire de test, vérifications de contraintes et concurrence de deux sessions sur une table de stock réduite. |
| Fonctionnel Chromium | 8 réussis. Ordre et facture, fractionnement, annulation et solde, largeurs, retour, offre et tarifs, recharge et déclenchement de limite, suspension de retenue. |
| Total pytest | **32 réussis, aucun ignoré**. |
| Grille et clôture | 32 tarifs sur les deux origines et deux destinations de la démo, deux sens, deux tranches et deux services. Rapport sans écart pour l’exemple mixte. |
| Vérification des pages | Passage sur ordinateur à 1 270 px, mobile clair à 390 px et sombre à 360 px. Contrôles de largeur complémentaires à 320, 390, 768 et 1 280 px. |
| Accessibilité automatisée | axe-core 4.14.1 sur 13 états de page en clair et sombre, règles WCAG A et AA sélectionnées. Aucune violation signalée sur cet échantillon. L’instrumentation du navigateur désactive la CSP uniquement pour injecter l’outil d’analyse. |
| Qualité | Formatage Ruff et vérification des cinq fichiers Python. Bandit sur les deux modules de simulation. Inspection des fichiers par Gitleaks. |
| Dossier | 37 pages A4. Relecture de la pagination, du sommaire, des illustrations et des montants. Vérification des liens de fichiers relatifs et des vues SVG. |

## Séquence de travail

Les contrats ont d’abord signalé l’absence du module de règles, du schéma, des écrans et de leurs nouvelles actions. Les scénarios ont été complétés à mesure des décisions. La revue a conduit à afficher le solde disponible dans le carnet, séparer réception et validation, contrôler la retenue sur le retour et couvrir la concurrence de stock.

## Reproduire sur une machine de développement

Les essais ont utilisé Python 3.12.16, pytest 9.2.0, psycopg 3.3.11, Playwright 1.66.1, Chromium et PostgreSQL 16.2. Les commandes supposent un environnement virtuel de test actif, depuis la racine du dossier extrait.

```bash
python -m pip install "pytest==9.2.0" "psycopg[binary]==3.3.11" "playwright==1.66.1"
python -m playwright install chromium
python -m pytest -q 05-recette/test_regles.py
python -m pytest -q 05-recette/test_maquettes.py
python 05-recette/journee.py
```

Le dernier programme écrit deux fichiers dans un répertoire local `simulation`. La variable facultative `CHROMIUM_PATH` permet d’utiliser un Chromium déjà installé.

Pour les trois essais SQL, configurer `TEST_DATABASE_URL` depuis un gestionnaire de secrets vers **une base PostgreSQL vierge destinée aux tests**. Le compte doit pouvoir créer un schéma et une table. Les deux premiers essais utilisent une transaction annulée. Le test de concurrence crée une table à nom aléatoire, valide des écritures de simulation et supprime uniquement cette table dans un bloc de nettoyage.

```bash
python -m pytest -q -p no:cacheprovider 05-recette
```

## Limites de preuve

Les contrôles ne certifient ni la sécurité d’une application future, ni le chiffrement effectif, ni les conditions de vente. Aucun test de banque, de règlement réel, de charge, de sauvegarde distante ou de transport sur le terrain n’a été réalisé. L’accessibilité nécessite encore des essais manuels. Les cas qui restent à mener sont signalés dans [recette.csv](../05-recette/recette.csv).

