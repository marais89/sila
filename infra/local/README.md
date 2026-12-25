# Environnement local Sila · Windows x64

Depuis la racine de sila-app, utiliser PowerShell.

    cd infra/local
    .\sila.cmd start
    .\sila.cmd check
    .\sila.cmd test
    .\sila.cmd stop

Le processus PostgreSQL reste actif après le test. Après un redémarrage Windows, relancer start. Aucun service Windows ni conteneur requis. Ne pas arrêter le serveur pendant les travaux d’un autre agent.

- Interpréteur IntelliJ à sélectionner dans le projet Sila — infra/local/.venv/Scripts/python.exe.
- PostgreSQL 18.7 sur 127.0.0.1, port 55432. Bases et rôles sila_dev et sila_test. Chaque rôle est propriétaire de sa propre base. Les contrôles vérifient le refus des connexions croisées.
- check vérifie les deux connexions SQLAlchemy/psycopg et une requête FastAPI en mémoire. Aucun serveur applicatif persistant.
- test lance la recette historique dans 05-recette situé à côté de sila-app. Les scénarios navigateur emploient Chrome installé sur le poste. Pour un autre exécutable Chromium définir CHROMIUM_PATH.
- Bibliothèques figées dans requirements.txt. Pour reproduire cette installation locale sur une machine de confiance, lancer .\installer.ps1 -Python "chemin vers python.exe" avec Python 3.12. Le script télécharge les binaires EDB Windows si nécessaire et contrôle leur empreinte. Prévoir un port libre et un dossier privé accessible au compte Windows courant.

## Utilisation par les développeurs

Depuis infra/local, définir ces variables dans la session de travail avant les outils de migration ou les tests. La commande test les définit déjà pour ses processus.

    $env:PGPASSFILE = (Resolve-Path .runtime/private/pgpass.conf).Path
    $env:DATABASE_URL = "postgresql+psycopg://sila_dev@127.0.0.1:55432/sila_dev"
    $env:TEST_DATABASE_URL = "postgresql+psycopg://sila_test@127.0.0.1:55432/sila_test"
    .\.venv\Scripts\python.exe -m pip check
    .\.venv\Scripts\ruff.exe check local.py

Les secrets aléatoires et les données restent sous .runtime/private, accessible au propriétaire et à SYSTEM. Ne jamais publier .runtime ni les journaux. Ne pas utiliser sila_admin pour l’application. Les copies de travail Git ne contiennent ni le venv ni les bases. Pour la recette, employer le lanceur du dépôt local sous le compte propriétaire. Ne pas réinitialiser une base existante. Les migrations du futur service et la CI restent à construire séparément.
