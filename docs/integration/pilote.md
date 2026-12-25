# #008 · Cible et intégration du pilote

Le Sprint 0 utilise le dépôt Git local `sila-app` (base technique `0377938`). Avant chaque mission, vérifier la racine avec `git rev-parse --show-toplevel`, le marqueur `.factory-project` contenant `SILA`, la révision avec `git rev-parse HEAD` et les modifications locales avec `git status --short`. Vérifier que la copie de travail provient de ce dépôt et que les chemins modifiés sont réservés au ticket. Si le socle antérieur réapparaît, comparer ses migrations et son historique avant rapprochement.

## Environnements et accès

| Cible | Usage et contrôle |
|---|---|
| Développement local | PostgreSQL sur la boucle locale, base et rôle `sila_dev`. Préserver les données de travail. |
| Test local | Base et rôle `sila_test`. Réserver les opérations d’écriture de la CI aux objets jetables de cette base. Vérifier la base et l’identité effectives avant toute création. |
| Recette terrain, préproduction et production | Hors périmètre du Sprint 0. Aucun déploiement, paiement, ordre ou lot réel. |

Suivre [le guide Windows](../../infra/local/README.md) sous le compte propriétaire. Le port local de référence est 55432. Sérialiser les essais sur la même cible. Si un serveur est déjà actif, vérifier son identité avant de le réutiliser. En cas de doute, interrompre l’essai. Ne jamais arrêter une instance étrangère. Ne pas copier `.runtime`, les fichiers d’identifiants ou l’environnement virtuel dans une copie Git. Pour une copie propre, référencer l’environnement autorisé depuis le lanceur ou recréer un environnement isolé avec les versions verrouillées. Préciser dans le compte rendu si l’environnement est réutilisé.

## Contrôles locaux à chaque révision candidate

1. **DevOps** consigne révision, état Git, OS, versions de Python et PostgreSQL et empreinte de `infra/local/requirements.txt`. Vérifier les dépendances avec `pip check` et le code avec Ruff. Lancer `sila.cmd check` depuis `infra/local` pour contrôler les connexions, le refus des accès croisés et la sonde FastAPI.
2. **Sécurité** inspecte les fichiers suivis et les modifications du ticket pour écarter les secrets. Auditer les dépendances figées, consigner outil, date, sources, risques et remédiations. Si une source est indisponible, enregistrer le contrôle incomplet et prévoir sa reprise. Une fuite ou un droit indu bloque le passage.
3. **DevOps et données** exécutent la vérification de restauration ci-dessous. Dès #014, exécuter aussi la migration aller, le retour puis le nouvel aller sur une base de test vide et isolée. Vérifier contraintes, autorisations, jeux de test et conservation des données attendues. Un essai sur schéma témoin ne valide pas les migrations applicatives.
4. **QA** exécute la recette historique par `sila.cmd test` avec les références voisines du dépôt. Enregistrer séparément les résultats des futures routes du pilote. À partir de #013, conserver les échecs métier initiaux des [scénarios](../recette/pilote.feature), puis leurs corrections et les TNR. Une dépendance ou route manquante ne constitue pas un refus métier.
5. **Manager** rapproche sur la même révision les rapports de qualité, sécurité et tests. Pour chaque contrôle, conserver statut, durée, périmètre, révision, preuve expurgée et suite attendue. Archiver les résultats dans un emplacement privé hors Git et inscrire leur synthèse sur le ticket. Un contrôle absent ou en échec ne vaut jamais visa. Rejouer les contrôles affectés après correction.

## Sauvegarde et restauration isolée

Pour #012, créer dans `sila_test` un schéma témoin à nom unique par exécution avec uniquement des données fictives. Relever les identifiants, les valeurs et le nombre de lignes attendus. Sauvegarder exclusivement le témoin dans un emplacement privé hors Git, avec la révision, l’instant UTC et une empreinte de contrôle de la sauvegarde. Exclure les mots de passe et les configurations de connexion.

Restaurer sur une cible jetable vide dans `sila_test`, isolée des autres essais. Vérifier l’empreinte avant la reprise. Comparer le contenu restauré aux valeurs initiales et consigner le temps écoulé et tout écart. Nettoyer uniquement les objets créés par cette exécution, y compris en cas d’échec. Suspendre la suite en cas de divergence, de cible ambiguë ou de nettoyage incomplet. Conserver la preuve expurgée et limiter la durée de conservation des fichiers temporaires à la vérification ou à l’analyse de l’écart.

Pour les futures données persistantes, avant toute migration à risque, prévoir une sauvegarde logique complète hors du poste, chiffrée, accessible aux seuls responsables autorisés. Documenter séparément les rôles nécessaires et la procédure de récupération des clés. Tester la restauration dans un environnement distinct, vérifier les droits et rapprocher les mouvements avant reprise. La fréquence, la rétention et les objectifs de perte et de délai devront être validés avant exploitation. Le ticket #042 (OPS-01) porte cet exercice de continuité. Le témoin local du Sprint 0 ne fournit aucune garantie sur la reprise d’une base de production.
