# Catalogue pilote · #014

Depuis la racine de sila-app, avec le serveur local démarré par infra/local/sila.cmd start, lancer sous le compte propriétaire du poste :

    infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider db/catalogue

Le lanceur Python utilise Alembic sur la connexion déjà ouverte par `pilot.isolated`. La base et le rôle doivent tous les deux être `sila_test`. Le schéma temporaire est unique et la transaction est annulée même en cas d’erreur. Ne pas exécuter de commit dans ce contexte. Les migrations ne s’appliquent pas à une base persistante.

Les révisions 001 à 004 installent les identités, les produits, les lots et les offres. L’essai part d’un schéma vide, monte les quatre révisions, vérifie les 13 tables, descend par étapes puis recharge les témoins après une seconde montée. L’échec initial relevait zéro table au lieu de treize. Un test complémentaire a révélé un plancher fictif de B à zéro, corrigé à 2 250 millimes.

À l’instant fixe du pilote, quatre lots sont visibles et six sont exclus. Les champs privés contiennent des octets fictifs. L’outil renvoie seulement des identifiants de test. Avant #017, démontrer avec un rôle applicatif distinct l’impossibilité de lire les preuves et les adresses privées. Les migrations du pilote ne valident pas ce cloisonnement applicatif.
