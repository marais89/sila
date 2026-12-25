# SILA-01 · Qui peut consulter et comparer les lots du pilote ?

Sprint 0 · Ticket #003 · Analyse métier · Référence v0.1, pages 3 à 5 et 7

Le pilote permet de rechercher un produit, de filtrer par qualité et unité, puis de consulter une fiche datée et son prix indicatif hors transport. Les deux familles et les prix sont fictifs. L’acheteur ne peut ni passer un ordre ni payer. La publication réelle reste désactivée, y compris pour un professionnel éligible.

## Profils et mandat

Le serveur contrôle l’identité active, l’entreprise représentée, le mandat pour l’action demandée et les pièces de la filière. Changer d’entreprise impose de réévaluer les droits. Les données du dossier de contrôle sont privées.

| Profil actif | Catalogue public | Droits métier visés après le pilote | Résultat du contrôle pilote |
|---|---|---|---|
| Visiteur | Lecture | Aucun engagement | Inviter à se connecter pour acheter. Aucune création de lot. |
| Particulier | Lecture | Achat pour soi | Refuser la publication côté serveur sans créer de lot ni modifier le stock. |
| Professionnel suspendu, sans mandat ou avec mandat expiré | Lecture publique seule | Aucun nouvel engagement au nom de l’entreprise | Refuser l’action. Un mandat d’achat seul ne permet pas de publier. |
| Professionnel mandaté pour vendre, filière non autorisée ou justificatif absent ou expiré | Lecture | Vente bloquée sur la filière concernée | Maintenir le dossier en contrôle, expliquer le motif au mandataire, ne rien diffuser. |
| Professionnel habilité, mandat et justificatifs valides pour la filière | Lecture | Achat et vente selon le mandat | Le témoin positif franchit le contrôle d’éligibilité. Le lot reste hors publication réelle. |

**ACC-01, ACC-02 et CAT-01.** Seuls les lots publics actifs sont consultables. Brouillons, lots suspendus ou rappelés, pièces privées et médias en quarantaine sont exclus. Ni l’API, ni le HTML, ni les erreurs ou le cache ne révèlent le plancher, l’adresse exacte, les soldes ou les ordres privés. Vérifier les refus par l’état avant et après la demande.

## Comparaison des familles

| Lot | Famille et unité de cotation | Critères de comparaison |
|---|---|---|
| A · Korba | Légumes, tomate ronde classe I, kg | 200 kg disponibles par caisses de 10 kg. |
| B · Mornag | Légumes, tomate ronde classe I, kg | 150 kg disponibles par caisses de 10 kg. Même calibre et conditionnement que A dans cet essai. Prix fixe de 2 400 millimes/kg. |
| H | Huiles, litre | Afficher catégorie, volume et conditionnement. Conserver séparément le poids mesuré pour le transport. Aucune conversion automatique entre litre et kg. |

Comparer à quantité identique, à produit, variété, classe, calibre lorsqu’il s’applique, conditionnement et unité compatibles. Afficher l’origine, la disponibilité, la date et la fraîcheur. Un filtre kg exclut H. À 150 kg, A et B sont comparables. À 160 kg, seul A couvre la demande. Ne pas additionner automatiquement les stocks.

## PRX-01 · Prix indicatif de A

Valider d’abord une quantité positive, multiple de 10 kg et disponible. Appliquer à toute la quantité un seul palier, le plus élevé atteint, sur la base de 2 500 millimes/kg. Arrondir le prix unitaire au millime avant d’appliquer le minimum privé de 2 350 millimes/kg. Multiplier ensuite par les kg. Les calculs internes de cette table servent à QA. Le catalogue ne révèle jamais le seuil privé.

| Quantité | Remise | Après remise en millimes/kg | Net en millimes/kg | Total hors port en TND |
|---:|---:|---:|---:|---:|
| 40 kg | 0 % | 2 500 | 2 500 | 100,000 |
| 50 kg | 4 % | 2 400 | 2 400 | 120,000 |
| 90 kg | 4 % | 2 400 | 2 400 | 216,000 |
| 100 kg | 8 % | 2 300 | 2 350 | 235,000 |
| 200 kg | 8 % | 2 300 | 2 350 | 470,000 |

Refuser 0 kg, 13 kg et 210 kg sans arrondir la quantité ni modifier le stock. À 50 kg le prix net unitaire de A égale celui de B. À 100 kg A coûte 5,000 TND de moins hors port. Aucun classement livré ne se déduit de cet écart.

## Passage à la spécification

Attendus rapprochés du [cahier de démarrage](../demarrage.md) et des cas ACC-01, ACC-02, CAT-01 et PRX-01 de la [recette v0.1](../../../05-recette/recette.csv). QA reprend ces bornes dans #005 et signale tout écart avant développement. La qualification des circuits réels et des mandats relève de #011. La validation métier de l’application attend la recette et les tests de non-régression sur la même révision.
