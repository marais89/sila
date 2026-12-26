# Sila · Devis et ordres du sprint 2

Ce simulateur local utilise un acheteur fictif et un ordre courant commun aux onglets. Il s’exécute séparément du catalogue en lecture seule. La session, les propositions non confirmées et le flux de prix sont temporaires. La confirmation enregistre le devis, l’accord, les réservations et un événement dans un schéma de test PostgreSQL. Aucun paiement, mandat réel ou message externe.

## Démarrer depuis sila-app

Avec PostgreSQL local actif, exécuter dans PowerShell

```powershell
& infra/local/.venv/Scripts/python.exe -B -m uvicorn web.orders.app:app --host 127.0.0.1 --port 8788
```

Ouvrir [la simulation en français](http://127.0.0.1:8788/) ou [en arabe](http://127.0.0.1:8788/?lang=ar). Utiliser un seul processus. L’arrêt normal avec Ctrl+C libère le schéma temporaire. Un arrêt brutal peut laisser un schéma de test. Réinitialiser entre deux essais, en particulier après exécution.

## Recette

| Action | Résultat attendu |
|---|---|
| A, 100 kg, plafond 2,350 TND/kg | 235,000 TND de marchandise et 18,000 TND de transport aller. Le retour est indiqué séparément. |
| A, 100 kg, plafond 2,349 | 252,900 TND en attente. Annuler restitue ce montant. |
| B, 100 kg, plafond 2,375 | Après la baisse à 2,360, 1,500 TND est libéré et le nouveau devis nécessite confirmation. |
| Automatique, 250 kg, sans plafond | A 200 kg et B 50 kg. Coût livré 621,500 TND. L’accord explicite est requis. |
| Automatique, 250 kg, plafond 2,399 avant variation | Refus du plan à cause du prix unitaire de B. |

Le bouton de variation simule une correction de l’indice. Le flux SSE reprend après le dernier identifiant reçu pendant la vie du serveur. Aucun accord n’est réutilisé après modification. Les échéances sont contrôlées côté serveur lors des requêtes. Les prix et calculs utilisent des millimes entiers.

## Contrôles

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m pytest -q -p no:cacheprovider src db/transactions db/transport web/orders/test_api.py tests/pilot audits/pilote web/catalogue/test_views.py
& $v -B -m pytest -q -p no:cacheprovider web/orders/test_browser.py
```

Les règles versionnées se trouvent dans [simulation-v1.md](../../decisions/marche/simulation-v1.md). La validation porte sur le pilote fictif. Le registre [des circuits](../../decisions/circuits/ouverture.md) reste ouvert et conditionne le ticket 32 du sprint suivant.
