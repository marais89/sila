# Sila · Préparation de l’implémentation

[Tableau local](http://127.0.0.1:8765/) · [Plan des 44 tickets](docs/tickets.md) · [Cahier de démarrage](docs/demarrage.md)

Dépôt Git documentaire local. Aucun service applicatif, migration ou composant de paiement actif. Le dossier parent contient les références v0.1 et le répertoire voisin AI-Factory héberge le pilotage. Dans le tableau rechercher SILA- ou une référence comme SILA-03.

Avec Python 3.11+, lancer python pilotage.py pour vérifier les dépendances et la couverture des 35 cas. python pilotage.py --verify contrôle les fiches et les rapports via le service local. Le mode --publish sert uniquement à l’initialisation ou à la reprise de l’import initial, sans écrasement des tickets existants. Le tableau est la référence opérationnelle après l’import.

docs/plan.txt contient une ligne par fiche avec code, rôle, titre, chemin, pages, prérequis, critères et éventuellement les cas de recette principaux. docs/revues.txt contient les neuf synthèses dans l’ordre SILA-00 à SILA-08. Les prérequis sont suivis par le Manager. Les priorités et les étapes du plan sont des propositions de travail.
