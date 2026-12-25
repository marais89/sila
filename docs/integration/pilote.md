# #008 · Cible et intégration du pilote

La base documentaire et technique retenue pour le Sprint 0 est le dépôt local sila-app, révision initiale du sprint 0377938. Vérifier la présence de .factory-project contenant SILA et la cible du clone avant chaque mission. Ne jamais copier les identifiants ou le répertoire .runtime. Si le socle antérieur réapparaît, comparer ses migrations et son historique avant rapprochement.

## Contrôles locaux

1. Vérifier la révision et les modifications locales. Depuis infra/local, exécuter sila.cmd check puis sila.cmd test sous le compte propriétaire. Conserver les rapports avec la révision et la date. La recette historique requiert les dossiers de référence voisins.
2. Sur un environnement jetable distinct, installer requirements.txt, vérifier pip check et Ruff, contrôler les dépendances et secrets. Archiver les échecs même si une étape est indisponible.
3. À création des migrations, exécuter upgrade, downgrade et nouvel upgrade sur une base vide réservée au test. Comparer les contraintes et la reproductibilité des deux familles. Ne jamais réinitialiser sila_dev.
4. Exécuter les quatre contrats puis les parcours navigateur FR et AR. Publier localement les résultats par révision, exclure secrets et pièces privées. Laisser ordres et PSP inactifs.

La CI distante, les migrations et le démarrage depuis un clone vierge restent à prouver sur #012. La recette historique ne valide pas les futures routes.
