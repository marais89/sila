# Sila · Cahier de démarrage du pilote

Révision documentaire v0.1 du 24 décembre 2026. Revue du 25 décembre. Voir [les tickets](tickets.md), [les neuf comptes rendus](revues.txt) et les documents originaux conservés dans le dossier parent. Les 36 empreintes correspondent au registre. Le registre n’a pas été modifié. Les règles retenues dans le cadrage restent distinctes des hypothèses et des autorisations d’exploitation.

## Premier résultat attendu

Un visiteur recherche la tomate ronde, classe I, en kg, ouvre une fiche puis consulte une huile en litres. Les filtres évitent de comparer des produits incompatibles. Le visiteur identifie la fraîcheur, le prix net indicatif et le geste nécessaire pour acheter. Aucun achat, paiement ni publication réelle. Deux familles fictives suffisent pour ce test. Elles ne limitent pas les futures filières.

## Séquence proposée

1. #002 à #010 relire les conclusions par rôle. Les neuf synthèses sont préparatoires. Le pilote reste en Analyse sans visa automatique. #011 instruit en parallèle les autorisations nécessaires à la vente.
2. #004 et #008 confirmer le dépôt et l’architecture. Le socle Python évoqué par le cadrage est absent du dossier. Ce dépôt n’est qu’une base documentaire. Si un autre socle est fourni, comparer les historiques et adapter ces tickets avant de créer du code.
3. #012 préparer environnement et base isolée. #013 enregistrer le premier échec pour chaque critère. Un simple problème de dépendance ne prouve pas l’échec métier.
4. #014 migrations et #016 paliers en parallèle sur chemins distincts. #015 contrôle d’accès après migration. #017 projection publique après les trois. #018 interface, #019 sécurité, #020 QA et #021 validation métier sur le même commit.
5. Conserver les preuves d’échec, de correction et de refactorisation. Un KO renvoie au responsable puis à QA. Consigner les besoins nouveaux séparément. N’activer ni ordres ni argent réel sur preuve de maquette.

## Données synthétiques proposées

| Objet | Fixture | Attendu |
|---|---|---|
| A | Korba, tomate ronde I, 200 kg, caisse de 10 kg | Brut 2 500 millimes/kg, remise 4 % dès 50, 8 % dès 100, plancher privé 2 350 |
| B | Mornag, même qualité, 150 kg, même pas | 2 400 millimes/kg. Comparaison à quantité identique |
| H | Huile en litres, volume connu et poids transport distinct | Aucun passage automatique L vers kg |
| Privé | Brouillon, lot suspendu, lot rappelé, justificatif expiré, média en quarantaine | Introuvables sur le marché public |
| Profils | Visiteur, particulier, pro mandaté, pro suspendu, pro avec justificatif absent ou expiré | Permissions contrôlées côté serveur |

Les cas sont isolés et réinitialisés avant chaque essai. Utiliser une horloge contrôlée et ne jamais envoyer une pièce d’identité ou un paiement réel.

## Cahier QA avant code

| ID | Action | Preuve à conserver |
|---|---|---|
| ACC-01 | Sans session, rechercher tomate I/kg puis huile/L, ouvrir les deux fiches, demander un lot privé | API et HTML publics sans plancher, adresse exacte, solde ni ordres privés. Unités distinctes. Invitation à se connecter. Même absence de fuite dans erreurs et cache |
| ACC-02 | Particulier authentifié, envoyer une demande valide à POST /v1/lots | Refus serveur motivé, compteur de lots inchangé. Une route absente ne suffit pas. Tester aussi le service de domaine |
| CAT-01 | Professionnel, tester justificatif absent puis expiré, puis contrôle positif avec dossier éligible | Dossier non conforme en contrôle, motif explicite, aucune diffusion. Le témoin passe le contrôle métier, publication réelle toujours coupée |
| PRX-01 | Demander 40, 50, 90 et 100 kg de A, puis 13 kg | Respectivement 2 500, 2 400, 2 400, 2 350 millimes/kg. Total 235 000 hors port à 100 kg. Refus du pas invalide |
| UX-01 | Parcours FR et AR RTL aux largeurs 320, 390, 768 et 1 280 px | Pas de débordement horizontal du document. Focus visible, navigation clavier, vide, chargement, erreur, reprise et indication de fraîcheur |

Les 21 tests de calcul du dossier ont été rejoués par QA. Les 8 tests navigateur et les 3 PostgreSQL mentionnés dans le rapport du 24 décembre restent à rejouer. Aucun test de l’application future n’est déclaré réussi.

## Contrat technique à confirmer en #004

Monolithe modulaire proposé avec FastAPI, Jinja2, HTMX, PostgreSQL, SQLAlchemy, psycopg et Alembic. Worker séparé pour les traitements différés. Ne choisir les versions qu’après examen du socle. Les six schémas sont sous 02-architecture. Le SQL de revue ne doit pas être exécuté tel quel comme migration initiale.

- GET /v1/marche accepte recherche, famille, qualité et unité. Proposition de fiche API GET /v1/lots/{id} à distinguer du chemin /lots/{id} du cadrage. Figer les routes dans OpenAPI avant le premier client.
- Exposer uniquement les champs publics nécessaires, le prix en millimes par unité, le pas, la qualité, la disponibilité, la date et la fraîcheur. Calcul côté serveur. Les attributs spécifiques à une famille et traductions sont à vérifier en migration.
- Avant les ordres, séparer plan proposé et accord versionné. Ajouter contrôles intertables et grilles non chevauchantes. Tester deux sessions concurrentes, annulation atomique et rejeu idempotent.
- Les avis sur circuits, rôle contractuel, facturation, garanties, traitement des données, froid et retours restent ouverts. Vérifier également l’indice, l’échéance des limites, les revenus, le contrôle à réception et les recours. Les hypothèses du simulateur ne valent pas validation.

