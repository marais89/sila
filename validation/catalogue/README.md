# Validation métier du catalogue · #021

Le 26 décembre 2026, avis favorable pour la consultation du pilote fictif. La vente, les ordres et les paiements restent désactivés. Le registre des autorisations par filière #011 reste ouvert.

## Périmètre et preuves

Branche `main`, base `15f9d54` avec modifications locales. Après la recette #020, comparaison SHA-256 des fichiers recensés dans `tests/acceptance/.artifacts/20261226T011130Z/sources.json` avec la copie de travail. Les 23 empreintes concordent. Le dossier contient 46 captures. Ce manifeste couvre les fichiers recensés de src, web/catalogue, db/catalogue et tests/acceptance. Il ne couvre ni les tests du pilote ni l’audit.

QA a signalé 121 réussites pour tests, src, web et audits/pilote et 5 pour db/catalogue. Rejeu métier indépendant depuis la racine de sila-app après QA, avec la base locale de test et les profils simulés.

    & infra/local/.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider tests/pilot

Résultat du rejeu métier — 40 réussites en 12,94 s. Ces tests sont inclus dans le périmètre de la campagne QA. Les résultats d’ergonomie et d’audit ci-dessous reposent sur cette campagne.

## Décisions

| Ticket | Attendu selon le cadrage et la recette v0.1 | Observé | Avis métier |
|---|---|---|---|
| #013 | Couvrir ACC-01, ACC-02, CAT-01 et PRX-01 avec des profils distincts | Les quatre familles de tests passent, dont les refus métier explicites | Favorable |
| #015 | Refuser la publication sans habilitation et maintenir le pilote fermé | Réponse 403 pour les profils interdits. Pièce expirée dès l’échéance, mandat révoqué détecté. Même le profil éligible reçoit publication_disabled | Favorable |
| #017 | Permettre la comparaison de produits compatibles et masquer les lots privés | La recherche de tomates classe I en kg ramène 101 et 102. Huile 103 en bidon de 5 L. Lots privés exclus. À 100 kg, offre A à 2,350 TND/kg pour 235,000 TND hors port | Favorable |
| #018 | Rendre la fiche accessible en français et arabe avec invitation à se connecter | Libellé arabe et pagination confirmés par API. QA a validé UX-01 au clavier, la reprise et la navigation sans script | Favorable |
| #019 | Limiter les données visibles aux champs publics | Projection conforme aux clés du contrat dans le rejeu. Contrôles d’audit de la campagne QA réussis | Favorable pour le pilote |
| #020 | Vérifier ensemble les cas du catalogue et les parcours navigateur | Campagne QA favorable et manifeste concordant sur les fichiers recensés | Favorable |
| #021 | Confronter les résultats aux profils et aux prix de référence | Aucun écart métier bloquant sur les scénarios rejoués | Favorable |

## Limites et améliorations

Les profils sont simulés. Aucune séance avec des acheteurs ou vendeurs réels n’a été menée. La validation ne couvre ni l’identité en exploitation ni la diffusion de nouveaux lots. Les habilitations persistantes et la quarantaine des médias relèvent des tickets #022 et #023.

Pour la prochaine recette, étendre le manifeste à tests/pilot et audits/pilote et conserver la révision Git intégrée avec la preuve de campagne.
