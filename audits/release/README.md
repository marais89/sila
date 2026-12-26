# Revue de sécurité du sprint 4 · Ticket 44

**Avis favorable au simulateur Windows sur un poste de confiance. Ouverture réelle bloquée.** Cette revue du 26 décembre 2026 porte sur les sources locales du sprint 4, à partir de la révision applicative `93b2bdd` et des travaux en cours sur les espaces privés, la clôture et la reprise. La [décision par filière](../../validation/ouverture/decision.md) reste distincte de la réussite des tests.

## Contrôles examinés

| Frontière | Contrôle observé dans le code | Preuve à rejouer |
|---|---|---|
| Navigateur vers [espaces privés](../../web/accounts/app.py) | Hôtes locaux, session en mémoire, cookie HttpOnly et SameSite strict, contrôle d’origine si fournie, jeton de formulaire renouvelé après succès. Rendu Jinja avec échappement, CSP, réponses sans stockage en cache. | [Parcours ASGI](../../web/accounts/test_accounts.py) et [parcours navigateur](../../web/accounts/test_browser.py). Vérifier que le second test a été exécuté avec le serveur local et la variable SILA_ACCOUNTS_UI. |
| Profil vers [action métier](../../web/accounts/service.py) | Vérification du mandat et des permissions côté serveur. Les vendeurs sont limités à leur lot. Le prix utilisé pour le versement provient de la ligne du devis. La facture est servie à l’acheteur après contrôle du document et de la ligne. | Tester une action interdite, un lot tiers et la révocation. Pour SEC-01, le registre d’identité simule la vérification des preuves. |
| Ligne vers [coffre documentaire](../../src/documents/README.md) | DPAPI Windows et secret aléatoire du processus lié aux métadonnées. Contrôle du destinataire et du mandat à la lecture. Déduplication de la réception et versions des messages. | [DOC-01](../../src/documents/test_documents.py). Les deux tests communiqués ont réussi sous le profil Windows local. Inclure les refus de lecture croisée et de déchiffrement avec une autre clé. |
| Tournée, retour, litige et rappel | Affectation du livreur, chronologie, preuve de retour et débit unique. L’écart de température appelle une revue. Historique des décisions conservé et blocage du stock rappelé. Les notifications de rappel restent internes. | [Tournées](../../src/delivery/test_route.py), [recours](../../src/disputes/test_cases.py) et [rappels](../../src/recall/test_recall.py). Ces scénarios utilisent des preuves synthétiques. |
| Écritures vers clôture | La [clôture](../../src/closing/__init__.py) rapproche les mouvements par ligne, refuse une commande en suspens et vérifie le contenu avant de réutiliser un fichier. | [FIN-01 et FIN-02](../../src/closing/test_day.py). Conserver le répertoire d’export sous contrôle du service. |
| Sauvegarde vers reprise | L’[exercice OPS-01](../../infra/recovery/README.md) restaure 13 tables dans un schéma distinct, rapproche une instruction existante et met en attente une réponse absente ou incohérente. | Le premier exercice communiqué a duré 333,58 s, nettoyage inclus. Deux alertes et trois mouvements ont été observés. Ce chiffre ne fixe aucun délai de reprise contractuel. |

Les éléments ci-dessus distinguent la lecture du code et les résultats déjà communiqués. Le bilan de recette doit identifier la révision testée, les échecs et les essais non exécutés. Une vérification ciblée ne clôt pas la campagne complète.

## Inventaire et dépendances

Sur la version candidate du sprint, les deux contrôles d’inventaire et `pip check` ont réussi. La [recette ciblée](../../tests/release/results-57959c6.csv) couvre les 35 identifiants en simulation. Ces résultats ne constituent pas une nouvelle analyse des vulnérabilités publiées.

Le fichier [requirements.txt](../../infra/local/requirements.txt) contient 60 versions épinglées. Son empreinte SHA-256 recalculée pendant cette revue correspond à celle du [rapport du pilote](../pilote/README.md), `3ecf28a33879168fdc0a27b27b1fe3e2ad3a0ed5e363a0ea53e77f69f5027b8e`. Il inclut FastAPI 0.168.5, Starlette 1.11.2, Jinja2 3.1.6, SQLAlchemy 2.1.10, psycopg 3.3.11 et Uvicorn 0.58.0.

Le rapport du pilote consigne une analyse pip-audit 2.10.1 du 26 décembre à 01 h 42, heure de Berlin. Le ticket 44 n’a pas réinterrogé les services externes d’avis. Une empreinte identique atteste uniquement l’identité du fichier. Aucun constat actuel sur les CVE, les binaires Windows, PostgreSQL, Chrome ou la chaîne de distribution ne peut en être déduit. Le contrôle par motifs de secrets n’examine pas tous les formats ni l’intégralité de l’historique.

Contrôle local ciblé depuis `sila-app`, sans serveur HTTP ni appel au partenaire

```powershell
$v = 'infra/local/.venv/Scripts/python.exe'
& $v -B -m pip check
& $v -B -m pytest -q -p no:cacheprovider audits/pilote/test_inventory.py
```

## Risques à traiter avant ouverture

| Priorité et responsable | Risque | Critère de levée |
|---|---|---|
| Bloquant · Identité et exploitation | Tout utilisateur du poste peut sélectionner un profil fictif, administration comprise. Le scénario est partagé et les sessions sont locales. | Remplacer le sélecteur par une identité authentifiée et des mandats nominatifs révocables. Tester la séparation des comptes sur transport chiffré et l’expiration côté serveur. |
| Bloquant · Données et exploitation | Le secret de déchiffrement disparaît avec le processus. La restauration financière ne récupère ni les documents ni leurs clés. | Définir conservation et purge, séparer les clés des données et démontrer rotation, restauration et lecture autorisée après redémarrage. |
| Bloquant · Partenaire et comptabilité | Le partenaire fictif ne prouve ni la provenance d’une confirmation réelle ni les garanties contractuelles. | Produire les preuves demandées par le [contrat du pilote](../../decisions/partenaire/simulation-v1.md) et rejouer le rapprochement avec le partenaire habilité. |
| Bloquant · Métier et logistique | Les références de preuve, la température et les notifications du pilote sont simulées. | Verser au registre les avis B2B/B2C du ticket 11, l’exercice de rappel multiacheteur et les preuves de tournée sur terminal hors connexion. |
| Élevée · Sécurité et livraison | Les contrôles locaux couvrent une partie des dépendances et des traces. Les preuves textuelles et les exports ne bénéficient pas tous du coffre documentaire. | Actualiser l’inventaire et les avis avant chaque diffusion, documenter les exceptions, filtrer les traces et limiter les exports. Vérifier la mise à jour des références de lots rappelés dans toutes les projections. |
| Élevée · Exploitation et QA | La file d’alertes est temporaire et le verrou commun peut ralentir deux exercices simultanés. | Rejouer la campagne PostgreSQL en série, préserver les tests de concurrence internes, puis éprouver la restauration complète avec collecte durable des alertes et objectifs de reprise mesurés. |
