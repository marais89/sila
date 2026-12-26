# Documents privés du simulateur · DOC-01

Le serveur appelle `install(db)` dans le schéma jetable de `db.transactions.sandbox()`. Une instance de `Vault(db, registry, Vault.new_key())` conserve en mémoire son entropie secrète pour la durée de la simulation. Les tests utilisent Windows avec un profil utilisateur chargé et PostgreSQL local `sila_test`. Le bac système restreint peut refuser l’accès à DPAPI.

## Parcours

1. Après `Settlement.receive(token, eid, lot)`, appeler `vault.deliver(token, eid, lot)`. La base fournit l’événement de réception et les montants. La facture de simulation JSON est réservée à l’acheteur. Si la distribution a été interrompue, répéter cet appel pour le même lot. La référence d’événement et la contrainte SQL d’unicité évitent une seconde copie.
2. Appeler `vault.send(token, eid, lot, request_id, kind, content)` pour un message UTF-8 ou une preuve fictive opaque. Les types admis sont `message` et `proof`. L’expéditeur et le destinataire sont déduits du mandat et de la ligne. Le rejeu d’une référence avec des données différentes échoue. Une nouvelle référence crée une version supplémentaire sans supprimer les précédentes.
3. `vault.thread(token, eid, lot)` expose les métadonnées autorisées. `vault.read(token, document_id)` vérifie de nouveau le mandat et renvoie des octets. Ne pas interpréter une pièce opaque comme du HTML. Une tentative de lecture hors du fil autorisé lève `PermissionError`.

## Confidentialité et limites

Le chiffrement repose sur Windows DPAPI avec portée utilisateur. L’entropie supplémentaire lie chaque contenu à la clé du serveur et à ses identifiants. Seuls les contenus sont chiffrés. Le routage, la référence opaque du rejeu, la version et l’horodatage restent en clair. N’y placer aucune donnée personnelle. L’arrêt du processus perd l’entropie, ce qui convient uniquement au schéma éphémère. Aucun mode dégradé en clair. Une ouverture nécessiterait au préalable un service de gestion et de restauration des clés, une politique d’archivage, le contrôle des pièces réelles et la validation du circuit de facturation.

## Contrôle local

Depuis la racine de sila-app, avec le profil Windows du simulateur et PostgreSQL actif, exécuter `infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider src/documents`. Le test de réception simultanée utilise deux connexions et vérifie aussi la séparation des comptes, la révocation et les versions.
