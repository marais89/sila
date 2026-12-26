# Reprendre le développement de Sila

Version 0.1 du 24 décembre 2026. Le nom de travail reste à approuver. Le dossier est séparé du socle Python existant. Aucun changement de dépôt et aucune publication GitHub ne sont requis à ce stade.

## Référence fonctionnelle

Voir les [spécifications modifiables](../01-cadrage/specifications.md) et les [cas de recette](../05-recette/recette.csv). La première page du cadrage regroupe les réponses du porteur. Ne pas redemander les choix déjà fixés. Une hypothèse, un écran d’essai ou une donnée fictive ne vaut pas validation pour l’exploitation.

- La même entreprise peut acheter et vendre, sous réserve du mandat et de l’éligibilité de la filière. Les particuliers achètent. Un visiteur consulte.
- Le plafond est un prix net **par unité de produit**, frais de transport exclus. Le plan de répartition impose une confirmation spécifique. Aucune exécution sur une autre offre sans mandat.
- Le vendeur choisit fixe ou indexé avec plancher. La formule d’indice, son échantillon, les horaires et le plafond technique de deux vendeurs du simulateur sont provisoires.
- Les délégations, le poids facturable et le type de transport donnent deux prix orientés. L’estimation de retour est présentée avant toute réservation.
- Carte et virement alimentent le solde. Ne jamais produire de crédit local définitif avant confirmation du partenaire. La réception déclenche la remise de la copie de facture. L’accord de conformité déclenche le versement.
- En cas de non-validation, le livreur retourne le lot. La règle demandée répartit à 50/50 le total des deux trajets calculés séparément. Traiter les exceptions légales et les contestations avant de prélever. Le score vendeur baisse seulement si les preuves établissent sa responsabilité.

## Décisions d’architecture proposées

| Décision | Motivation et critère de réexamen |
|---|---|
| Monolithe modulaire et processus de tâches séparé | Le stock, les exécutions et la file d’événements partagent une transaction locale. Extraire un service seulement après mesure du besoin. |
| PostgreSQL et journal de mouvements | Conserver les contraintes et la piste d’audit. Les événements servent à rejouer les projections après incident. |
| HTML rendu côté serveur, HTMX et Alpine CSP | Navigation rapide et accessible. Réserver JavaScript aux interactions. La maquette autonome ne constitue pas un composant de production. |
| Flux SSE et commandes HTTP | Les prix et notifications vont du serveur au client. Réexaminer si une collaboration bidirectionnelle à haute fréquence apparaît. |
| Partenaire de paiement habilité | La plateforme suit les états et les références. Un prestataire doit confirmer la faisabilité des garanties et de la libération conditionnelle. |
| Fichiers privés dans PostgreSQL | Les binaires chiffrés et versionnés sont stockés en bytea. Définir les quotas, séparer les clés et vérifier les temps de restauration. Toute externalisation nécessitera une nouvelle décision. |

## Première itération suggérée après validation

1. Lire les consignes, le contexte et les décisions du socle Python. Vérifier le statut Git et préserver les modifications existantes. Reporter uniquement les décisions validées dans le contexte du projet.
2. Écrire d’abord les tests ACC-01, ACC-02, CAT-01 et PRX-01. Préparer une carte des rôles et deux familles de produits en environnement de test.
3. Développer une première tranche en lecture seule avec recherche et fiche détaillée, puis vérifier les interdictions de publication, les unités et les filtres par qualité. Intégrer le modèle par migrations Alembic réversibles et revues.
4. Mettre les ordres et le partenaire derrière des fonctions désactivées par défaut jusqu’aux validations de la page 26. Tester un aller et un retour réels en environnement de démonstration du partenaire.
5. Pour chaque évolution, conserver l’échec initial, la correction, le refactoring et les résultats des contrôles. Présenter les fichiers, leur contenu et leur statut à la validation du propriétaire. Ne pas pousser, fusionner ou déployer sans son accord.

## Frontières du modèle de données

Le SQL documente le noyau. Les permissions par acteur, les contraintes globales inter-tables, le contrôle des recouvrements tarifaires et le chiffrement effectif restent à implémenter. Ajouter les entités opérationnelles de tournée, les historiques de mandat, les traductions, les tentatives de contact, les recours, les seuils de garantie et le suivi des lots rappelés avant l’industrialisation. Les 37 tables ne sont pas un système complet de paiement ou de gestion d’identité.

