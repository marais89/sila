# Espaces privés fictifs · Ticket 40

Depuis la racine de sila-app, démarrer PostgreSQL local puis ouvrir une seule instance du serveur sur la boucle locale.

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m uvicorn web.accounts.app:app --host 127.0.0.1 --port 8789
```

[Français](http://127.0.0.1:8789/) · [العربية](http://127.0.0.1:8789/?lang=ar)

Les cinq profils de test partagent le même scénario temporaire de 250 kg. Le sélecteur tient lieu de connexion fictive. Aucune identité réelle, aucune notification externe et aucun argent réel. Utiliser uniquement des textes de test. L’arrêt normal nettoie le schéma isolé sila_test. Pour recommencer, arrêter normalement avec Ctrl+C puis relancer le serveur.

## Recette guidée

1. Vérifier chez l’acheteur les lots A de 200 kg et B de 50 kg ainsi que le disponible de 378,500 TND. Les tarifs aller et retour sont distincts.
2. Choisir le livreur et déclarer successivement le départ et l’arrivée de A. Les poids prévus et les températures de la démonstration sont fictifs.
3. Revenir à l’acheteur. Confirmer la réception, télécharger la facture fictive et écrire un message à A. Passer chez le vendeur A pour lire le message et enregistrer le prix d’une prochaine offre en brouillon. Ce brouillon reste local et ne modifie aucun devis.
4. Choisir un parcours chez l’acheteur. Soit valider la conformité puis autoriser la simulation du versement, soit signaler un écart. Dans ce dernier cas, l’administration consigne sa décision de test, une partie peut faire appel et la décision suivante reste visible.
5. Pour B, choisir un retour ordinaire après le départ, l’arrivée et le refus. Pour le scénario alternatif de rappel, choisir l’administration et confirmer l’isolement avant le retour physique. Le rappel ne constitue pas un exercice sanitaire de terrain.

Le rendu HTML côté serveur, les formulaires natifs et les styles clair et sombre fonctionnent sans JavaScript. Le sens de lecture et les libellés s’adaptent à la langue, les montants conservent leurs trois décimales. Le serveur vérifie la session, le profil, le lot et le jeton de formulaire. Après une erreur, actualiser la vue avant un nouvel essai. Les autres onglets ne sont pas actualisés automatiquement.

## Contrôles

La recette API ouvre et détruit son propre schéma PostgreSQL. Le scénario navigateur suppose que le serveur 8789 est lancé et que Chrome est installé.

```powershell
$env:SILA_ACCOUNTS_UI='1'
& $v -B -m pytest -q -p no:cacheprovider web/accounts
```

Il reste à examiner l’utilisation avec lecteur d’écran, la traduction en situation et les performances sur un réseau distant avant toute ouverture.
