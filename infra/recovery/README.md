# OPS-01 · Exercice isolé de reprise

Ce contrôle concerne un unique versement fictif sous PostgreSQL local. Il n’envoie rien au partenaire et n’utilise aucun compte réel. La base et le rôle doivent tous deux être `sila_test`. Les schémas temporaires du scénario se ferment après l’exercice.

## Exécuter depuis sila-app

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m pytest -q -p no:cacheprovider infra/recovery
& $v -B -c "from infra.recovery import exercise; print(exercise())"
```

## Enchaînement

1. Créer une commande de 100 kg de tomates dans le schéma source. Après réception et conformité, enregistrer la demande explicite de versement.
2. Capturer les 13 tables du scénario financier en mémoire, sous verrou. Le partenaire de démonstration confirme ensuite le versement dans la source. La sauvegarde reste donc antérieure à cette confirmation.
3. Recréer ces relations dans un second schéma. Recharger les lignes dans l’ordre des dépendances et réaligner les séquences. Le traitement ne dispose d’aucune autorisation pour émettre une instruction supplémentaire.
4. Mettre la demande dans `recovery_queue`. Une preuve absente puis une preuve de montant différent doivent produire les alertes `partner_unavailable` et `partner_mismatch` sans aucune mutation du stock ni des écritures. Chaque demande admet au plus trois tentatives avant arrêt pour examen manuel.
5. Présenter la confirmation initiale au service de rapprochement. Comparer les mouvements, les soldes, le stock et l’état avec la source. Rejouer une seconde fois pour vérifier l’absence de doublon. Le résultat attendu est une file vide, un versement correspondant à trois mouvements et un journal équilibré. Le vendeur dispose de 250 000 millimes, garantie initiale incluse. L’acheteur conserve 47 000 millimes et le transporteur reçoit 18 000.

## Mesures et limites

Le 26 décembre 2026, le premier essai PostgreSQL complet sur le poste local chargé a réussi en 333,58 secondes selon pytest. Cette durée inclut la création du jeu de données et le nettoyage des deux schémas. La demande en file a produit deux alertes puis a été soldée. Trois écritures de versement ont été retrouvées à l’identique dans la cible après rapprochement et rejeu. Ce temps global ne mesure pas à lui seul la restauration.

Les champs `snapshot_ms`, `restore_ms` et `recovery_ms` mesurent respectivement la capture, la création et le rechargement du schéma cible, puis l’ensemble de la reprise du début de la restauration à la vérification finale. Une divergence interrompt l’exercice. En exploitation, suspendre toute émission et faire contrôler les références et preuves par un opérateur habilité avant reprise. Ne pas répéter aveuglément une instruction de paiement.

Les alertes et la file sont locales au schéma d’essai. L’exercice ne restaure ni les clés privées, ni les documents, ni la totalité du système. Il ne valide ni une sauvegarde physique, ni un basculement de production, ni les objectifs de délai sur données réelles. Toute ouverture reste subordonnée aux preuves externes.
