# Cadrage — Un marché de lots physiques

Sur Sila, un acheteur compare des offres de qualité équivalente, engage son solde et contrôle les produits à la livraison. Le vendeur connaît son prix minimal et sa part de risque avant de publier.

## Décisions du porteur du projet

| Sujet | Règle retenue |
|---|---|
| Accès | Les visiteurs consultent. Les professionnels vendent et achètent. Les particuliers achètent. |
| Catalogue | Toutes les catégories agricoles et alimentaires autorisées en Tunisie sont dans le périmètre du pilote. |
| Vente | Chaque vendeur choisit un prix fixe ou indexé avec plancher. Il peut définir des remises par quantité. |
| Achat | Un ordre au marché vise une exécution immédiate. Une limite porte sur le prix unitaire de la marchandise seule. |
| Répartition | Un seul vendeur par défaut. Plusieurs vendeurs exigent l’accord de l’acheteur. |
| Livraison | Les délégations, le poids et le type de transport déterminent le tarif. L’administration maintient la matrice. |
| Fonds | L’acheteur recharge son solde par carte ou virement. Le vendeur reçoit les fonds après validation de l’acheteur. |
| Retour | Le livreur reprend la marchandise non validée. Les deux trajets se calculent séparément. Chaque partie paie la moitié du total. |
| Réputation | Le score vendeur baisse uniquement si l’examen des preuves établit sa responsabilité. |

> **Périmètre du dossier**  
> Sila est un nom de travail. Les montants, opérateurs, horaires, produits et volumes de simulation sont fictifs. Toute modalité chiffrée hors décisions ci-dessus est une proposition à valider.

## Résultat attendu

À tout instant, chaque acteur doit pouvoir expliquer le montant réservé, l’état de la livraison, le prix appliqué et le prochain geste requis. Toute variation de stock ou de solde doit se rattacher à une preuve.

# Cadrage — Comptes, rôles et contrôles

Une personne se connecte avec son compte. Elle agit en son nom ou au nom d’une entreprise qui lui a donné un mandat. L’écran affiche en permanence l’identité active.

| Rôle | Actions permises | Protection particulière |
|---|---|---|
| Visiteur | Parcourir, filtrer, consulter prix, qualité, origine et historique agrégé. | Ni adresse précise, ni solde, ni ordre individuel. |
| Particulier | Gérer ses adresses, alimenter son solde, acheter, valider, contester, consulter ses pièces. | Aucune publication de lots. |
| Entreprise | Acheter pour son compte et vendre les produits autorisés. | Mandat en cours, justificatifs et filières vérifiés. |
| Livreur mandaté | Lire sa tournée, consigner prise en charge, arrivée, refus et retour. | Accès temporaire aux seules données utiles. Aucune validation au nom de l’acheteur. |
| Contrôleur | Vérifier les pièces, suspendre une offre, instruire un retour, proposer une correction de score. | Motif et preuves obligatoires. Déport si conflit d’intérêts. |
| Gestionnaire tarifaire | Préparer et simuler une grille. | Un second compte habilité approuve la publication. |
| Finance et audit | Rapprocher les mouvements, contrôler les écarts et exporter le rapport. | Lecture limitée. Les corrections suivent une procédure à deux personnes. |

## Ouverture du compte

1. Vérifier les coordonnées et le moyen de connexion. Enregistrer la version des conditions acceptées et les préférences de langue.
2. Pour une entreprise, vérifier l’existence, les mandataires et les pièces de la filière. Afficher les étapes manquantes et l’échéance des documents.
3. Avant tout mouvement de fonds, attendre les contrôles d’identité du partenaire. Une habilitation expirée bloque les nouveaux engagements et préserve le traitement des opérations en cours.

> **Achat croisé**  
> Refuser l’achat de son propre lot. Vérifier aussi les entités sous contrôle commun et soumettre les situations ambiguës au contrôle humain.

# Catalogue — Ce qui rend deux lots comparables

La comparaison porte sur un produit, une unité et une qualité explicites. Une moyenne entre des catégories ou des conditionnements incompatibles induirait l’acheteur en erreur.

## Fiche de lot

| Bloc | Données et contrôles à la publication |
|---|---|
| Identification | Famille, produit, variété, classe, calibre, code de lot traçable, producteur, origine et site de départ distincts. |
| Description | Détails, conditionnement, photos datées, légendes, certifications justifiées. Déclarations visibles séparément des pièces vérifiées. |
| Quantité | Unité de cotation, pas minimal, quantité initiale, stock disponible, poids brut du colis pour le transport. |
| Qualité | Récolte ou fabrication, conservation, date limite applicable, délai de préparation et dernière heure d’expédition. |
| Offre | Prix initial, mode, plancher privé, remises, durée, sites desservis, régime de prix et conditions de vente. |
| Publication | Contrôle d’éligibilité, médias validés, documents en cours, transport compatible et capacité de garantie du vendeur. |

## Attributs propres à chaque famille

- **Fruits et légumes** — variété, calibre en mm, classe, date de récolte, type et poids des caisses.
- **Dattes et produits secs** — variété, présentation, qualité, poids net et emballage.
- **Huiles** — catégorie, volume, lot de conditionnement et poids de transport mesuré. Aucune conversion automatique de litres en kg.
- **Frais, transformés et autres filières** — gabarits spécifiques, allergènes si pertinents, contraintes sanitaires, durée de vie et température requise.

## États et alertes

Un brouillon passe en contrôle puis en vente. Il peut être suspendu, épuisé, expiré ou rappelé. Une modification de prix crée une nouvelle version. Une alerte prévient le vendeur avant péremption. Le stock retourné reste en quarantaine jusqu’à décision qualité.

> **Extension à toutes les catégories**  
> Une fiche d’autorisation par produit, profil, circuit et service de transport pilote l’activation. Les fiches incomplètes peuvent être étudiées en simulation.

# Prix — Trois valeurs à distinguer

Le meilleur prix disponible répond à une demande précise. Le dernier échange décrit le passé. L’indice donne un repère de marché horodaté et alimente les offres indexées.

| Sur la fiche tomate | Exemple | Utilisation |
|---|---|---|
| Offre ferme pour 100 kg | 2,350 TND/kg | Prix net proposé pour la quantité disponible, selon le lot et le palier. |
| Dernière exécution | 2,390 TND/kg | Dernier accord du segment, affiché avec volume et heure. |
| Indice calculé | 2,400 TND/kg | Repère issu de ventes admissibles, avec mention de fraîcheur. |

## Règles proposées pour l’indice

1. Segmenter par produit, variété, classe, calibre, unité et bassin comparable. Préciser le conditionnement, la fenêtre et la zone dans l’interface.
2. Toutes les cinq minutes, reprendre les ventes finalisées des 24 dernières heures. Écarter les annulations, retours, opérations liées, litiges et anomalies en examen. Réviser l’historique en conservant la version initiale.
3. Diviser la somme des prix nets multipliés par les quantités par la quantité totale. Exclure le transport. Arrondir au millime le plus proche, demi-millime vers le haut.
4. Pour la tomate, exiger au moins trois ventes, trois vendeurs indépendants et 100 kg. Configurer les seuils par famille. Marquer « données insuffisantes » si une condition échoue.

> **Exemple reproductible**  
> 100 kg à 2,300 + 200 kg à 2,400 + 100 kg à 2,500 donnent 960,000 TND pour 400 kg. L’indice obtenu vaut 2,400 TND/kg. Cette série pédagogique est indépendante de la journée de clôture.

## Comment refléter l’offre et la demande

Diffuser à chaque événement la meilleure offre par quantité, les demandes agrégées, le dernier échange et la profondeur par tranche de prix. Afficher la rareté et le déséquilibre séparément. Éviter qu’un ordre posé puis retiré modifie directement le prix indexé. Détecter la concentration par acteur et suspendre l’indexation en cas de doute.

# Prix — Du prix vendeur au prix exécuté

Le plancher protège le vendeur après remise. Le devis indique le prix réellement applicable et l’économie exacte avant l’engagement de l’acheteur.

## Politique de calcul proposée

**Prix fixe.** La base est le prix initial de la version active. **Prix indexé.** Après la première référence valide, la base suit l’indice du segment, avec maintien du plancher. Le prix initial sert de repère de départ et de témoin d’écart. Aucune reprise silencieuse en mode fixe.

**Garde-fous.** Référence absente, vieille de plus de 15 minutes ou écart supérieur à 10 % par rapport à la dernière base acceptée entraînent une pause. Une revue est requise pour un écart excessif. Un changement de base versionne l’offre et préserve les exécutions antérieures.

**Remise.** Retenir le palier le plus élevé atteint sur la quantité réellement attribuée au lot. Appliquer un seul pourcentage à cette quantité. Arrondir le prix unitaire puis prendre le maximum entre celui-ci, le plancher et un millime. Multiplier ensuite par les unités. Refuser les intervalles incohérents et les prix hors régime autorisé.

| Lot A, base de 2,500 | Calcul par kg | Facturé par kg | Marchandise |
|---|---|---|---|
| 40 kg, sans remise | 2,500 | 2,500 | 100,000 TND |
| 50 kg, remise de 4 % | 2,400 | 2,400 | 120,000 TND |
| 100 kg, palier de 8 % | 2,300 | 2,350 | 235,000 TND |

> **La remise réellement accordée est de 6 % à 100 kg.**  
> Le plancher de 2,350 réduit l’avantage théorique de 8 %. L’écran acheteur annonce le prix net. L’espace vendeur explique la différence avant publication.

## Précision et seuils

Conserver les montants en millimes entiers et les remises en points de base, avec 100 points pour 1 %. Pour les unités fractionnables, définir la plus petite unité et les règles de conversion par produit. Tester chaque borne, notamment quand ajouter une caisse diminue le total. Signaler cette économie au client.

# Exécution — Quel ordre peut être servi ?

Le marché traite des lots physiques. L’acheteur peut viser une offre précise ou autoriser une recherche sur des lots équivalents. Le périmètre accepté limite le choix du moteur.

![Décision du moteur](../02-architecture/03-ordre.svg)

## Deux types d’ordres

**Au marché.** Montrer un devis ferme de courte durée, par exemple 30 secondes. Après accord, exécuter au prix vendeur admissible. Si la quantité, les frais ou le prix changent, redemander l’accord. En l’absence d’offre, clôturer sans achat. Ne laisser aucun reliquat automatique.

**À cours limité.** Exécuter dès que chaque prix net est inférieur ou égal au plafond. L’acheteur paie le prix vendeur applicable. À défaut, maintenir l’ordre jusqu’à son échéance ou son annulation. Réexaminer à chaque nouvelle offre, variation, expiration ou retour de capacité.

> **Le transport reste hors limite.**  
> Le trajet et son montant maximal accepté ont leur propre autorisation. Toute hausse non autorisée impose une nouvelle confirmation, sans modifier la limite du produit.

# Exécution — Priorité et fractionnement

L’objectif proposé est de servir toute la quantité acceptable avec un vendeur unique. Une commande à plusieurs vendeurs présente un nouveau devis et une décision explicite.

## Algorithme à valider

1. Écarter les offres incompatibles avec la qualité, la livraison, le circuit, l’identité de l’acheteur, les dates et le stock. Recalculer le prix après remise et vérifier la limite sur chaque ligne.
2. Si un vendeur peut tout livrer dans le périmètre autorisé, classer par prix net puis ancienneté serveur et identifiant stable. Le client peut choisir explicitement une offre plus intéressante transport compris.
3. Sinon, proposer une recherche multi-vendeur. Énumérer des quantités respectant le pas, recalculer la remise de chaque lot, vérifier chaque tarif aller et inverse. Minimiser le coût de la marchandise puis départager par ancienneté, à conditions acceptées égales.
4. Présenter chaque vendeur, quantité, prix, transport, date, réserve et risque de retour. Exiger une case décochée par défaut. L’accord porte sur ce plan précis et expire avec le devis.
5. Réserver toutes les lignes ou aucune. Après exécution, suivre séparément livraison, facture, validation, retour et paiement. Une défaillance sur une ligne ne bloque pas une autre ligne déjà validée.

## File des acheteurs

Proposition de priorité à la meilleure limite compatible, puis au plus ancien ordre reçu et enfin à son identifiant. Une modification du prix ou de la quantité perd le rang. Appliquer la même règle de séquencement au passage des ordres au marché et aux limites déjà exécutables. Publier cette politique et expliquer les refus.

> **Remises et recherche**  
> Choisir successivement la première offre la moins chère peut détruire une remise de volume. Le simulateur compare les répartitions complètes jusqu’à deux vendeurs pour une offre par vendeur. Au-delà, tester un algorithme par programmation dynamique avec un budget de calcul et une réponse explicite en cas de dépassement.

# Logistique — Deux trajets, deux tarifs

L’adresse exacte sert à préparer la livraison. Seuls les identifiants des délégations, le service et le poids nécessaire à la tarification entrent dans la recherche de grille proposée.

## Exemple de grille v3 en TND

| Départ | Arrivée | 1 à 100 kg | 101 à 200 kg |
|---|---|---|---|
| Korba | La Marsa | 18,000 | 24,000 |
| La Marsa | Korba | 12,000 | 18,000 |
| Mornag | La Marsa | 7,500 | 13,500 |
| La Marsa | Mornag | 8,500 | 14,500 |

La maquette simule un supplément de 3,000 TND pour Carthage sur chaque trajet et de 5,000 TND par trajet pour le froid. Dans la grille déployée, chaque combinaison possède sa propre ligne explicite. Les exemples assimilent poids facturable et poids net des tomates pour simplifier.

## Publication contrôlée

- Importer un brouillon avec identifiants géographiques stables, service, intervalle de poids, coût et date de prise d’effet. Les intervalles techniques sont ouverts à gauche et fermés à droite.
- Signaler doublons, trous, chevauchements, prix aberrants et itinéraires inverses manquants. Empêcher deux versions actives simultanées pour un même trajet et service.
- Comparer l’effet sur les devis ouverts, demander une seconde approbation et publier de façon atomique. Corriger par nouvelle version.
- Geler les deux montants à l’exécution. Si le départ, l’adresse, la tranche, le froid ou le tarif change avant l’exécution, recalculer le devis. Faire accepter toute hausse ou variation matérielle.

> **Trajet manquant**  
> Afficher « Livraison à confirmer » et bloquer la réservation tant qu’une ligne requise manque. Un tarif explicitement nul reste possible. L’absence de ligne ne donne jamais droit à un trajet gratuit.

# Paiement — Réserver le solde de l’acheteur

L’interface affiche séparément le disponible, les réserves, les montants contestés et les versements confirmés. Un partenaire habilité doit pouvoir garantir tout le cycle de paiement envisagé.

## Approvisionnement par carte ou virement

- **Carte** — ouvrir le parcours hébergé par le partenaire. Conserver une référence opaque. Un retour navigateur seul ne crédite aucun solde.
- **Virement** — fournir une référence de rapprochement, afficher « crédit en attente » et attendre la confirmation. Placer les virements non identifiés en revue.
- **Chaque confirmation** — contrôler l’origine, la signature, la fraîcheur, l’identité, la devise et le montant. Dédupliquer l’événement. Rapprocher les soldes et traiter les contestations de carte avec le partenaire.

## Montants à réserver

| Moment | Règle proposée |
|---|---|
| Ordre au marché | Réserver la marchandise et l’aller acceptés. Couvrir aussi la part de retour si elle dépasse ce total, avec consentement. |
| Limite en attente | Immobiliser plafond × quantité + enveloppe d’aller autorisée, avec une date d’expiration compatible avec celle du partenaire. |
| Meilleur prix obtenu | Ramener la réserve au montant nécessaire. Restituer la différence dès confirmation. |
| Avant exécution | Contrôler la garantie de chaque vendeur pour sa part du retour. Si elle manque, suspendre la vente ou proposer une autre offre. |
| Livraison conforme | Attendre la validation explicite de la ligne. Demander le versement et attendre la confirmation avant d’afficher « versé ». |

> **Condition de mise en service**  
> Obtenir un accord écrit couvrant la réservation, sa durée, le déblocage conditionnel, le partage vendeur et transporteur, la garantie vendeur, les retours, les plafonds et le rapprochement. L’article 21 de la loi 2016-48 encadre les comptes des établissements de paiement. La faisabilité de ce montage reste à établir avec le partenaire et un conseil tunisien [R6].

# Livraison — Réception, validation et retour

L’arrivée du livreur, la réception du colis et l’accord de paiement sont trois événements différents. Seul l’acheteur habilité valide la livraison et autorise le versement au vendeur.

![États de livraison et des fonds](../02-architecture/04-livraison.svg)

## Déroulement du contrôle

Le livreur identifie l’expédition et consigne l’heure, le poids, l’état du colis et les réserves. L’acheteur peut signaler sa réception, ouvrir le fil privé et contrôler la facture. Il confirme ensuite le lot et la somme par une action distincte liée à cette expédition.

**Refus ou absence.** Après les tentatives de contact prévues au contrat, le livreur documente le motif et retourne la marchandise. Le silence ne vaut jamais validation. Définir un délai compatible avec la conservation et la tournée. Une panne de réseau déclenche une procédure de secours.

**Contestation.** Geler la somme de la ligne concernée. Conserver les preuves du retour, contrôler les températures et isoler le lot retourné. Faire examiner les responsabilités. Prévoir un recours et tracer toute rectification.

# Retour — Qui supporte les frais ?

Les coûts réels de l’aller et du trajet inverse proviennent des deux lignes tarifaires acceptées. Après preuve du retour, la règle métier demandée en répartit la somme à parts égales.

## Exemple de 100 kg de tomates

| Écriture | Montant | Effet sur les fonds |
|---|---|---|
| Réserve acheteur | 253,000 TND | 235,000 de marchandise + 18,000 d’aller. |
| Trajet inverse | 12,000 TND | Tarif La Marsa vers Korba, figé au départ. |
| Coût des deux trajets | 30,000 TND | Le transporteur reçoit le coût dû selon le contrat. |
| Part acheteur | 15,000 TND | Déduite de sa réserve. |
| Part vendeur | 15,000 TND | Prélevée sur la garantie vendeur proposée. |
| Restitution acheteur | 238,000 TND | 253,000 moins 15,000. Pour un solde initial de 300,000, le disponible revient à 285,000. |
| Paiement du produit | 0,000 TND | Aucun versement de marchandise au vendeur. |

## Décider du score séparément

| Constat après examen | Décision proposée |
|---|---|
| Produit hors calibre, preuve imputable au vendeur | Appliquer une baisse motivée selon une grille publiée. Notifier, ouvrir un recours et interdire une double pénalité. |
| Absence, refus injustifié, faute du transporteur ou preuve insuffisante | Aucune baisse automatique. Traiter les abus répétés dans un dossier distinct. |

**Arrondi proposé.** Si le coût est impair en millimes, affecter le millime indivisible au vendeur. Ne jamais comptabiliser le transport aller une seconde fois.

> **Point à faire valider avant tout prélèvement**  
> Vérifier la répartition 50/50 au regard du profil B2B ou B2C, du motif, de la non-conformité et des droits impératifs du client. Une exception applicable doit neutraliser la retenue contestée et déclencher une revue [R3].

# Simulations — Un seul acheteur, deux offres

Une entreprise à La Marsa demande 100 kg de tomates rondes de classe I. Les offres sont comparables. L’unité de vente est une caisse de 10 kg et le prix est affiché au kg.

| Critère | A · Korba | B · Mornag |
|---|---|---|
| Stock disponible | 200 kg | 150 kg |
| Prix net après remise | 2,350 TND/kg | 2,400 TND/kg |
| Marchandise | 235,000 TND | 240,000 TND |
| Transport aller | 18,000 TND | 7,500 TND |
| Total à la livraison | **253,000 TND** | **247,500 TND** |
| Coût livré par kg | 2,530 TND/kg | 2,475 TND/kg |
| Frais de retour à charge de chacun | 15,000 TND | 8,000 TND |

> **Décision utile à l’acheteur**  
> B revient à 5,500 TND de moins une fois livré. Avec une limite marchandise de 2,350 TND/kg, seule l’offre A est admissible. Les frais ne peuvent ni invalider A ni rendre B éligible à cette limite.

## Cas 1 · Achat immédiat chez A

Sur 300,000 TND disponibles, 253,000 sont réservés et 47,000 restent libres. Après réception, le fil privé présente la facture. Après validation, le partenaire confirme 235,000 au vendeur et 18,000 au transporteur. La garantie vendeur est libérée.

## Cas 2 · Limite en attente chez B

Une limite à 2,375 bloque 237,500 de marchandise et 7,500 de transport. B publie ensuite un prix de 2,360. Avec un mandat valide, les 100 kg sont exécutés pour 243,500 transport compris, soit 1,500 libéré. À défaut de mandat conforme, solliciter une confirmation. Si la limite expire avant toute exécution, restituer les 245,000.

# Simulations — Deux livraisons indépendantes

Pour 250 kg, A dispose de 200 kg et B de 150 kg. Aucun ne peut servir la totalité. Le système présente une répartition que l’acheteur est libre de refuser.

| Allocation proposée | A · 200 kg | B · 50 kg | Ensemble |
|---|---|---|---|
| Marchandise | 470,000 | 120,000 | 590,000 |
| Aller | 24,000 | 7,500 | 31,500 |
| Total réservé en TND | 494,000 | 127,500 | **621,500** |
| Trajet inverse éventuel | 18,000 | 8,500 | 26,500 |
| Part par partie si retour | 21,000 | 8,000 | 29,000 |

**Refus du plan.** Aucune exécution, aucun débit. Si l’ordre limité initial est maintenu, préciser la durée et les fonds qui restent immobilisés. Un plan modifié doit être accepté de nouveau.

**Acceptation.** Le compte de démonstration de 1 000,000 TND garde 378,500 disponibles. Deux lignes d’exécution, deux réserves ventilées, deux parcours de livraison et deux fils privés sont créés.

**A est validée, B est retournée.** Le premier vendeur reçoit 470,000. Le transport de A coûte 24,000. La restitution de B vaut 127,500 moins 8,000, soit 119,500. Le disponible final est de **498,000 TND**. B ne reçoit aucun paiement de marchandise. Sa propre part de transport est de 8,000.

## Trois cas limites à tester

- À 2,399 TND/kg, B dépasse le plafond. Une moyenne sur les deux lots ne peut pas rendre le plan admissible.
- Si le stock de B disparaît pendant la confirmation, annuler la tentative complète et proposer un nouveau plan. Préserver les achats déjà exécutés avant cet ordre.
- Si un accusé de paiement est perdu, vérifier l’opération par sa référence avant toute relance. Afficher « en vérification » et interdire une seconde dépense.


# Exploitation — Administration et clôture

Le tableau de bord administratif distingue les opérations à traiter immédiatement des indicateurs de fin de journée. Un clic sur un écart ouvre ses lignes justificatives selon les droits de l’agent.

| Espace | Fonctions prioritaires |
|---|---|
| Comptes et filières | Examiner les pièces, gérer expirations, mandats et suspensions, décider de l’activation d’une catégorie. |
| Catalogue et qualité | Valider médias, attributs et unités, contrôler les lots, mettre en quarantaine, lancer un rappel. |
| Marché | Voir stocks, ordres bloqués, état de l’indice, alertes de manipulation. Suspendre un segment avec motif et double contrôle de reprise. |
| Transport | Saisir et importer la matrice, simuler ses effets, gérer les tournées et les retours prouvés. |
| Litiges et réputation | Dossier contradictoire, délais, preuves, responsabilité, décision motivée et recours. |
| Finance | Suivre réserves vieillissantes, garanties, remboursements et écarts avec le partenaire. Export limité et tracé. |

## Rapport quotidien proposé

À 00 h 15 en heure de Tunis, clôturer le jour précédent sur l’intervalle de minuit inclus au minuit suivant exclu. Stocker les instants en UTC. Fixer la borne de lecture, la version du calcul et la liste des opérations retenues. Générer même les jours sans vente.

**Exemple en TND.** En simulant les deux livraisons sur la même journée, 590,000 de marchandise brute moins 120,000 retournés donnent 470,000 versés aux vendeurs. Les transports dus atteignent 40,000, soit 24,000 + 7,500 + 8,500. La dépense acheteur de 502,000 et la participation vendeur de 8,000 couvrent 510,000 au total.

**Reprise.** Une seule production par date et révision. Fichiers CSV et PDF dans l’espace protégé de l’administrateur. Une donnée tardive provoque une révision liée à l’original. Si le rapprochement échoue, produire un rapport provisoire et alerter finance.

# Exploitation — Factures, messagerie et rappels

La livraison crée un fil privé par exécution. Les preuves et les montants sont isolés par vendeur, y compris au sein d’une commande fractionnée.

## Documents du parcours

| Moment | Pièce et destinataire |
|---|---|
| Avant confirmation | Récapitulatif corrigeable avec identité du vendeur, détail de la marchandise, fiscalité, frais, délai, éventuel retour et conditions applicables. |
| À l’exécution | Confirmation horodatée à l’acheteur et au vendeur. Conserver la version du prix, de la grille, des conditions et de l’accord. |
| Avant départ | Préparer les pièces fiscales et de transport au moment exigé pour la filière. Bloquer l’expédition en cas de pièce manquante. |
| À la réception | Déposer une copie de la facture applicable dans le fil de discussion de l’acheteur. Dédupliquer les événements de réception. |
| Après retour | Relier avoir ou correction à l’original lorsque nécessaire. Ne jamais écraser une pièce émise. |

Le vendeur, la plateforme et le transporteur peuvent émettre des documents distincts selon les contrats. Valider qui facture quoi, le traitement de la TVA, les mentions, la numérotation et le canal fiscal requis. La remise d’une copie dans le fil ne détermine pas la date légale d’émission [R4].

## Traçabilité sanitaire

1. Un responsable signale un code de lot et un motif. Suspendre immédiatement la publication, l’exécution et les départs concernés. Identifier les autres offres du même lot.
2. Relier le lot à chaque expédition, acheteur et destinataire. Prévenir les personnes et autorités concernées selon le protocole validé, sans révéler d’autres clients.
3. Enregistrer accusés, enlèvements, décision sanitaire et clôture. Interdire la remise en stock automatique. Tester périodiquement un rappel sur une vente fractionnée [R5].

> **Vie privée**  
> La notification externe indique qu’un document est disponible. L’accès exige une session autorisée. Le fil n’est jamais accessible par sa seule référence.

# Architecture — Vue globale

Le socle Python existant convient à une première version modulaire. Un processus sert le Web et un autre exécute les traitements asynchrones. Ils utilisent le même code métier et la même base transactionnelle.

![Architecture globale](../02-architecture/01-vue-globale.svg)

## Frontières de confiance

- **Internet** — la passerelle limite les requêtes. Le serveur vérifie les permissions même si l’interface masque une action. Les flux privés exigent une session et une autorisation à chaque reconnexion.
- **Réseau applicatif** — FastAPI, rendu Jinja2, HTMX et interactions Alpine compatibles avec la politique de sécurité du contenu. Aucun secret de paiement dans le navigateur.
- **Zone de données** — PostgreSQL conserve les états, les références et le contenu chiffré des images et documents dans une table dédiée. Les clés restent dans un coffre séparé. Limiter les tailles et tester le coût des restaurations.
- **Services externes** — le partenaire confirme les opérations. Les notifications ne transportent aucune donnée financière sensible.

# Architecture — Modules et dépendances

Le contrôleur traduit les requêtes en commandes métier. Le moteur détermine un résultat reproductible à partir d’entrées versionnées. Seul le service transactionnel peut engager le stock.

![Modules métier](../02-architecture/02-modules.svg)

## Organisation proposée dans le socle

**Interface.** Routes FastAPI, formulaires HTML, modèles Jinja2 et composants CSS partagés. Validation Pydantic à l’entrée. Les montants calculés côté navigateur sont purement indicatifs.

**Domaine.** Regrouper les règles dans des modules Python dédiés aux comptes, au catalogue, aux ordres, à la livraison, au règlement, aux preuves et au reporting. Tester le prix, les états et les priorités avec une horloge contrôlée.

**Persistance.** Utiliser SQLAlchemy, psycopg et Alembic. Regrouper chaque changement métier et son événement dans une transaction. Les appels au partenaire suivent un engagement local durable, hors verrou de base.

# Architecture — Éviter la double vente

Deux acheteurs peuvent confirmer le dernier lot au même instant. Une seule transaction doit consommer les unités restantes, même en cas de réponse tardive du prestataire de paiement.

| Étape | Action et protection |
|---|---|
| 1 · Devis | Enregistrer identifiant d’ordre, acteur, contenu canonique, versions, prix, lignes de transport, échéance et portée de l’accord. |
| 2 · Déduplication | Une clé par acteur et commande. Même clé et même contenu renvoient le résultat initial. Même clé et contenu différent donnent un conflit. |
| 3 · Fonds | Écrire l’intention durable, solliciter la réserve acheteur et les garanties vendeurs hors transaction longue. À réponse incertaine, interroger le partenaire avant toute nouvelle instruction. |
| 4 · Verrouillage | Ouvrir une transaction courte. Verrouiller ordre et lots dans un ordre stable, relire les autorisations, les réserves, la version des offres, les dates et le stock [T5]. |
| 5 · Engagement | Décrémenter sous condition de stock suffisant, vérifier le nombre de lignes, créer exécutions, mouvements, répartitions, audit et événements ensemble. Valider une seule fois. |
| 6 · Conflit | Annuler toutes les écritures de cette tentative. Libérer les garanties et réserves devenues inutiles auprès du partenaire. Suivre la confirmation de cette compensation. |
| 7 · Diffusion | Un travailleur publie les événements persistés. Chaque consommateur déduplique l’identifiant et ignore les versions obsolètes. |

## Concurrence et ordre des opérations

Séquencer les commandes d’un même segment par numéro serveur. Utiliser une file partitionnée par segment et des verrous de ligne en dernier recours. Traiter annulation, expiration et exécution sous le même verrou d’ordre. Après exécution, seul le circuit de retour peut inverser les effets métier.

> **Test déterminant avant pilote**  
> Lancer deux confirmations de 150 kg sur 200 kg disponibles avec deux connexions indépendantes. Exiger une vente, 50 kg restants, une réserve restituée et aucune facture injustifiée. Le test fourni vérifie déjà la concurrence sur le stock avec deux connexions réelles. La compensation bancaire et la facture restent à tester de bout en bout.

# Architecture — API, diffusion et traitements

Des routes de commande courtes reçoivent des identifiants opaques et des quantités. L’application résout l’acteur depuis la session et recalcule les conditions sur le serveur.

| Contrat indicatif | Résultat et refus attendus |
|---|---|
| GET /v1/marche et /lots/{id} | Données publiques filtrées, date, indice et état de fraîcheur. Aucun plancher ni adresse exacte. |
| POST /v1/lots et /lots/{id}/offres | Contrôle du vendeur et de la filière. Version concurrente rejetée. |
| POST /v1/devis | Produit, critères, unité, quantité, type, limite, adresse et service. Réponse détaillée, expiration et références. |
| POST /v1/ordres | Soumettre le devis et les consentements avec Idempotency-Key. Retourner état, réserve, lignes ou cause lisible. |
| POST /v1/ordres/{id}/annulation | Uniquement si l’état l’autorise. Renvoyer le statut de restitution. |
| POST /v1/livraisons/{id}/actions | Arrivée, réception, validation, contestation ou retour. Droits, preuve et transitions propres à l’action. |
| POST /v1/psp/evenements | Vérification du partenaire et traitement idempotent. Aucun crédit sur une simple redirection. |
| GET /v1/flux et /v1/me/flux | Événements SSE séparés. Reprise par curseur et nouvel instantané si le curseur est trop ancien. |

## Temps réel et abonnements

**Événements.** Chaque enveloppe contient un identifiant unique, une version, un horodatage UTC, le segment et un contenu minimal. Les flux privés annoncent les changements de solde, d’exécution et de document. Déconnecter les sessions révoquées. Signaler une donnée figée après interruption.

**Traitements.** Émettre les variations après validation SQL, recalculer l’indice toutes les cinq minutes, surveiller expirations et réserves, rapprocher quotidiennement les comptes du partenaire. Reprises bornées et file des erreurs à examiner. Aucune répétition aveugle d’un paiement.

# Données — Comptes, produits et exécutions

Le modèle de revue comporte 37 tables PostgreSQL et 268 colonnes. Ces vues montrent les principales relations. Les clés étrangères et contraintes détaillées figurent dans le fichier SQL de l’archive.

![Relations du marché](../02-architecture/05-donnees-marche.svg)

## Règles de lecture

**1 → N** désigne une relation d’un parent vers zéro à plusieurs enfants. Chaque offre est une version d’un lot. Une offre peut produire plusieurs exécutions. Une ligne d’exécution référence l’ordre et la version du devis accepté.

**Liens complémentaires.** L’acteur acheteur est relié à l’ordre. Le vendeur détient le lot. La grille possède les lignes tarifaires et le trajet inverse est conservé dans les conditions de retour. La table des mouvements explique chaque changement de stock.

**Protection.** Conserver les données de livraison sous forme chiffrée et figer la version utile à l’exécution. Une correction de l’adresse du profil ne modifie pas les anciennes expéditions.

# Données — Paiements et preuves

Une commande peut avoir plusieurs exécutions. L’unité de rapprochement est la ligne d’exécution. Elle relie le vendeur, la livraison et la décision de règlement.

![Relations des fonds et des preuves](../02-architecture/06-donnees-fonds.svg)

## Invariants à imposer

- Une répartition en cours de versement renvoie à la validation de la même ligne. Le service vérifie que l’auteur était mandaté par l’acheteur et que la réception a été enregistrée.
- Un transfert miroir porte un montant positif avec une origine et une destination distinctes. Les corrections compensent les écritures existantes. Les confirmations externes sont dédupliquées.
- Un retour documenté relie l’expédition, les coûts des deux sens et l’examen de responsabilité. Une seule pénalité initiale est possible par expédition.
- Les liens 1 → 1 représentent la cible métier à l’étape concernée. Pendant la préparation, certaines lignes n’existent pas encore. Le service contrôle leur présence avant transition.

# Sécurité — Contrôler chaque action sensible

Le plan de vérification s’appuie sur OWASP ASVS, avec un objectif de niveau 2 et des contrôles renforcés sur les fonds et l’administration [T1 à T4]. Une revue indépendante précède l’ouverture aux paiements réels.

| Risque | Mesures à réaliser | Preuve recherchée |
|---|---|---|
| Compte compromis | Clés d’accès ou second facteur, limitation progressive, alertes, récupération vérifiée et révocation des sessions. | Un code de secours ne sert qu’une fois. L’ancien facteur est révoqué. |
| Accès au dossier d’autrui | Contrôler rôle, entreprise, propriétaire, état et relation à l’objet sur chaque route et flux. | Un vendeur ne lit ni la facture ni l’adresse d’une autre ligne. |
| Manipulation du devis | Lier l’accord à la quantité, l’identité, la destination, la version, les frais et la durée. Recalcul serveur. | Une modification après accord impose un nouveau devis. |
| Validation frauduleuse | Confirmation distincte et renforcée affichant bénéficiaire, expédition et montant. Preuve à usage unique. | Un livreur ou un agent ne peut autoriser le paiement. |
| Double débit | Clés de commande, journal durable, vérification des retours du partenaire, rapprochement et compensation. | Deux notifications identiques produisent un seul mouvement. |
| Administrateur abusif | Privilège minimal, authentification renforcée, séparation auteur et approbateur, audit inviolable hors application. | L’auteur d’une grille ne peut pas la publier seul. |

## Connexion et récupération

Préférer un fournisseur d’identité éprouvé. Pour un mot de passe local, utiliser un hachage adaptatif tel qu’Argon2id. Proposer un second facteur de secours et des codes de récupération stockés sous forme hachée. Après perte de tous les facteurs, vérifier l’identité hors du canal compromis et geler les actions risquées pendant la procédure.

**Session.** Cookies Secure, HttpOnly et SameSite adaptés au parcours du partenaire, rotation après connexion ou élévation de privilèges, expiration inactive et absolue. Protection CSRF, contrôle d’origine et fermeture des flux privés à la déconnexion.

# Sécurité — Données, médias et intégrité des prix

L’impact d’un incident dépasse le compte compromis. Une fausse cotation peut changer plusieurs offres indexées et un document exposé peut identifier un acheteur.

## Mesures défensives

- **Web** — HTTPS, HSTS après vérification, CSP restrictive, rendu échappé, requêtes paramétrées, origines autorisées explicitement, erreurs sobres et limites par compte et adresse réseau.
- **Images et pièces** — taille et dimensions bornées, contrôle du type réel, décodage isolé, nouvelle génération des images sans métadonnées, analyse et quarantaine. Noms aléatoires, accès privé et liens temporaires après autorisation.
- **Marché** — surveiller ordres retirés en masse, concentration, échanges entre entités liées et prix aberrants. Exclure les opérations suspectes de l’indice pendant la revue. Journaliser les corrections et les décisions humaines.
- **Données personnelles** — limiter les coordonnées visibles et la durée d’accès des livreurs. Séparer preuves, adresses et journaux. Chiffrer stockage et sauvegardes. Rotation des clés et coffre de secrets. Aucune donnée bancaire brute dans les traces.
- **Export** — neutraliser les formules dans les CSV, limiter les colonnes, enregistrer les consultations sensibles, vérifier l’identité avant export ou rectification.

## Réponse aux incidents

| Signal | Réaction immédiate | Conditions de reprise |
|---|---|---|
| Écart de solde | Geler la ligne et arrêter les relances de paiement. | Confirmation du partenaire et double revue de la correction. |
| Indice incohérent | Suspendre les offres indexées touchées. Horodater le dernier indice valide. | Recalcul contrôlé, explication et réouverture tracée. |
| Lot dangereux | Bloquer les lots liés, identifier les destinataires, déclencher le protocole sanitaire. | Décision documentée du responsable habilité. |
| Compte exposé | Révoquer les sessions, préserver les preuves, isoler les accès. | Récupération vérifiée et analyse des obligations de notification. |


# Cadre tunisien — Autoriser chaque circuit de vente

Le projet couvre toutes les familles autorisées. La capacité à exécuter une transaction doit dépendre du produit, du rôle réel des opérateurs et du circuit de distribution retenu.

## Décisions préalables à l’argent réel

| Domaine | Contrôle à obtenir et effet dans le produit |
|---|---|
| Distribution agricole [R1] | Qualifier le rôle de la plateforme, les intervenants, lieux et exceptions à la règle des circuits autorisés. Examiner le cumul des stades par un professionnel également acheteur. Si nécessaire, raccorder les ordres à un opérateur ou marché habilité. |
| Prix [R2] | Identifier les régimes applicables au produit et les mesures temporaires. Vérifier prix, marges et plafonds dans le moteur. En cas de conflit avec le plancher, suspendre l’offre. |
| Vente au particulier [R3] | Faire valider les informations préalables, l’acceptation électronique, le mandat relatif à une limite différée et les conditions du retour. Conserver les preuves du récapitulatif et de la confirmation. |
| Comptabilité [R4] | Faire confirmer par l’expert-comptable l’émetteur des pièces, les taxes, les avoirs, la chronologie de facturation et, le cas échéant, les obligations de facturation électronique. |
| Transport et denrées [R1, R5] | Déterminer documents de circulation, obligations de traçabilité, températures, intervenants habilités et procédure de retrait. |
| Paiement [R6] | Faire valider le solde chez un partenaire habilité et obtenir la preuve que les réserves, les garanties et leurs restitutions sont réalisables. |
| Données [R7] | Cartographier finalités, destinataires, hébergement, sauvegardes et accès étrangers. Vérifier formalités déclaratives, autorisations, transferts et durées applicables auprès de l’INPDP. |

> **Condition de lancement**  
> Un responsable identifié conserve le texte à jour, la référence d’autorisation ou d’exception, les acteurs couverts, la date d’échéance et la décision de contrôle. Tant que ce périmètre est incertain, désactiver l’exécution réelle concernée. Ce dossier de conception ne constitue pas un avis juridique.

# Cadre tunisien — Une règle de retour par motif

L’application doit distinguer la reprise physique du lot, les droits du client, le partage financier demandé et l’évaluation du vendeur. Ces quatre décisions peuvent avoir des issues différentes.

| Situation à la livraison | Traitement à instruire |
|---|---|
| Absence ou refus ordinaire | Collecter les preuves de la tentative, organiser le retour, contrôler les conditions acceptées. Si le partage est applicable, 50 % sur la somme des deux trajets par partie. |
| Non-conformité ou délai dépassé pour un consommateur | Suspendre la retenue. L’article 31 prévoit, sous ses conditions, restitution dans les dix jours ouvrables de la livraison puis remboursement de la somme et des dépenses associées dans les dix jours ouvrables de la restitution [R3]. |
| Rétractation invoquée | Vérifier les articles 30 et 32, le délai, les exceptions liées au bien, les vices et les frais applicables. Un produit périssable ne justifie pas à lui seul d’écarter toute réclamation. |
| Température rompue ou colis détérioré | Isoler le produit, conserver les relevés, déterminer la responsabilité du transporteur et consulter le protocole sanitaire avant tout déplacement dangereux. |
| Preuve contestée ou réseau indisponible | Enregistrer l’incident et geler la décision financière. Empêcher toute validation d’office ou score dégradé par défaut. |

## Dossier de preuve minimal

Conserver la référence du lot, l’heure, l’identifiant du livreur mandaté, le motif, le poids constaté, les photos nécessaires, les relevés utiles et la preuve du trajet inverse. Limiter les données de localisation au besoin légitime. Accorder un accès contradictoire aux pièces pertinentes en masquant les tiers.

## Proposition pour le score

Ne publier un indicateur qu’à partir d’un échantillon suffisant. Afficher la période et le volume. Une décision motivée peut créer une variation négative. Une décision annulée produit une correction traçable. Prévoir une voie d’appel, le droit de réponse et une revue régulière des écarts entre petits et grands vendeurs.

# Maquettes — Consulter le marché

Le prix associé à une quantité précise apparaît en premier. La courbe représente l’indice et porte sa propre légende. L’utilisateur peut parcourir les familles de produits avant de créer un compte.

![Marché sur ordinateur](../04-maquettes/vues/market1270.jpg)

## Principes visuels

Typographie système, grandes valeurs monétaires, surfaces claires, vert profond et accent safran. L’information importante reste lisible par son libellé et sa position. Le thème suit la préférence claire ou sombre du système.

**Dans la maquette interactive**, choisir « Comparer les offres », puis « Se connecter pour acheter ». Les autres catégories illustrent les fiches du catalogue. Le scénario de transaction porte sur les tomates.

# Maquettes — Du produit au devis

Le mobile doit permettre de comparer, choisir un profil et préparer l’ordre sans ressaisir la quantité ni perdre le contexte du produit.

![Fiche de lot](../04-maquettes/vues/lot390.jpg)
![Accès simulé](../04-maquettes/vues/login390.jpg)
![Ordre d’achat](../04-maquettes/vues/buy390.jpg)

## Parcours à essayer

Choisir Particulier puis comparer les deux coûts livrés pour 100 kg. Basculer sur « À cours limité », saisir 2,349 et sélectionner A. L’ordre demeure en attente. L’annuler depuis le carnet pour retrouver le disponible initial.

> **Portée du prototype**  
> La sélection d’un profil remplace la connexion réelle. Aucun mot de passe, justificatif ni moyen de paiement n’est demandé. La navigation de démonstration donne accès aux différentes perspectives pour la revue.

# Maquettes — Vérifier deux livraisons

En passant la quantité à 250 kg, activer la recherche auprès de deux vendeurs. La confirmation finale reste bloquée tant que la répartition proposée n’a pas été acceptée.

![Accord de répartition](../04-maquettes/vues/review390.jpg)
![Carnet de l’acheteur](../04-maquettes/vues/book390.jpg)
![Contrôle du retour](../04-maquettes/vues/return390.jpg)

## À examiner pendant la revue

Signaler la réception du premier lot et valider son versement. Sur la seconde ligne, choisir « Retour par le livreur ». Le motif ordinaire permet de simuler le retour prouvé. Le motif de non-conformité suspend la retenue pour revue.

Les preuves, les mouvements bancaires et les contrôles d’identité sont simulés. Les montants des deux trajets sont affichés séparément. Le changement de score relève du contrôleur habilité.

# Maquettes — Solde et documents privés

La validation présente le bénéficiaire et la répartition du montant. Le détail de la facture reste consultable après la livraison dans le fil correspondant.

![Validation du versement](../04-maquettes/vues/approve390.jpg)
![Fil privé en mode sombre](../04-maquettes/vues/messages360.jpg)
![Solde après un retour](../04-maquettes/vues/balance390.jpg)

## Ergonomie et accessibilité

Conserver des cibles tactiles de 44 pixels, un focus visible, des erreurs associées aux champs et des annonces lisibles sans dépendre de la couleur. Prévoir un test manuel avec clavier et lecteur d’écran avant l’ouverture [T6].

**Proposition linguistique.** Préparer des traductions françaises et arabes ainsi qu’un sens de lecture de droite à gauche. Conserver les références et montants isolés typographiquement. Les maquettes livrées sont en français.

# Maquettes — Vendre et administrer

Le vendeur peut essayer son plancher et ses remises. L’administrateur simule une nouvelle grille. Le carnet garde l’historique des montants déjà engagés.

![Aperçu vendeur](../04-maquettes/vues/seller390.jpg)
![Administration](../04-maquettes/vues/admin390.jpg)
![Après versement et retour](../04-maquettes/vues/completed390.jpg)

## Vérifications conseillées

- Passer de prix fixe à prix indexé et observer la référence du calcul. Saisir un plancher supérieur au prix initial pour vérifier le blocage.
- Préparer une grille à 19,000 TND pour Korba vers La Marsa. Simuler l’approbation par une autre personne. Vérifier qu’un achat déjà exécuté conserve ses 18,000 TND.
- Générer l’aperçu du rapport de journée, puis réinitialiser les données de démonstration. La grille complète et un rapport fictif reproductible sont fournis au format CSV.

# Livraison technique — Itérations et critères de sortie

Le pilote vise l’ensemble des catégories autorisées. Les séquences ci-dessous ordonnent les capacités techniques nécessaires pour ouvrir chacune d’elles en sécurité.

| Étape | Travail à réaliser | Critère de sortie |
|---|---|---|
| 0 · Faisabilité | Mandats de vente, circuits, partenaire financier, obligations de retour, service de transport et hébergement. | Validation écrite par domaine. Démonstration du cycle de fonds en environnement d’essai. |
| 1 · Consultation | Familles configurables, gabarits, lots, filtres, profils, vérification professionnelle et médias. | Consultation publique sans fuite. Publication interdite pour toute filière non validée. |
| 2 · Marché simulé | Moteur, indexation, priorités, ordres, transport, répartition et flux. | Cas chiffrés reproductibles, rejeu déterministe, aucune survente sous concurrence. |
| 3 · Paiements de test | Réserve, garantie, crédit, rapprochement, non-réponse et retours. | Confirmation tardive et duplication sans double débit. Aucun écart inexpliqué. |
| 4 · Parcours complet | Livraison, facture, litige, score, rappel, rapport et contrôles administratifs. | Recette terrain, restauration, audit des accès et décision d’ouverture par filière. |

## Méthode de développement

Écrire le scénario échouant avant le code, implémenter le minimum puis simplifier sous tests. À chaque changement, rejouer les contrôles unitaires, d’intégration, fonctionnels et de sécurité. Documenter les décisions, conserver les résultats et présenter les fichiers modifiés à la validation du propriétaire avant diffusion.

## Indicateurs du pilote

Mesurer la part des ordres servis intégralement, le temps de service, le nombre de livraisons par achat, l’économie livrée, les retours par motif et la durée des réserves. Suivre séparément les incidents d’indexation, les paiements non rapprochés et les réclamations révisées en appel.

# Livraison technique — Résilience et tests d’acceptation

Les valeurs ci-dessous sont des objectifs de dimensionnement à confirmer par essai. Les résultats des simulateurs sont consignés dans le fichier de vérification de l’archive.

## Qualité de service proposée

| Indicateur | Cible à vérifier |
|---|---|
| Consultation | 95 % des réponses publiques en moins de 500 ms côté serveur. Mesurer séparément le rendu mobile. |
| Diffusion | 95 % des changements visibles en moins de deux secondes après validation SQL sur réseau nominal. |
| Charge d’essai | 1 000 lecteurs connectés, 20 demandes d’ordre par seconde, pointe concentrée sur un produit. Comparer les plans SQL et les temps de verrouillage. |
| Sauvegardes | Tester une perte maximale de cinq minutes de données locales et une reprise en deux heures. Réconcilier tous les mouvements avec le partenaire avant de rouvrir les paiements. |
| Disponibilité | Cible pilote de 99,5 % mensuels, suivi des incidents par fonction, procédure de consultation dégradée. |

## Tests à exiger pour le service réel

1. **Unitaires** — règles de prix et d’arrondi, seuils et péremption, répartition, horaires de Tunis, frais de retour, cas extrêmes de faible liquidité.
2. **Intégration** — migrations et contraintes PostgreSQL, concurrence réelle, file de tâches, signatures du partenaire en bac à sable, délais et reprise après défaillance.
3. **Fonctionnels** — appareils tactiles, connexion lente, clavier, lecteur d’écran, consultation publique, deux profils professionnels, acheteur particulier et livreur.
4. **Sécurité** — matrice des permissions par objet, protection des fichiers, audits des dépendances et secrets, revue des journaux, récupération de compte et tests défensifs en environnement isolé.

> **Limite de la livraison**  
> Le dossier fournit un schéma exécutable de revue, des calculs testés et une maquette locale. Le raccordement au prestataire, l’API métier, la persistance des parcours, les contrôles de production, la charge et la recette terrain restent à construire.

# Décisions — Les points qui restent ouverts

Le rôle des acteurs, les modes de prix, de paiement, de livraison et la règle générale de retour sont définis. Les arbitrages suivants conditionnent la première version exploitable.

| Décision à obtenir | Proposition initiale et responsable |
|---|---|
| Qui contracte avec l’acheteur et qui facture le transport ? | Vendeur identifié pour la marchandise et pièce transport distincte si requise. Direction, juriste et comptable. |
| Comment financer la part vendeur lors d’un refus ? | Garantie chez le partenaire avant engagement. Bloquer les ventes au-delà de la capacité garantie. Direction financière. |
| Quand un livreur peut-il repartir avec le lot ? | Fenêtre de contrôle par famille, deux tentatives documentées si absence et règle de secours hors connexion. Responsable logistique. |
| Comment définir les pénalités de score ? | Montant, seuil d’affichage, durée et procédure d’appel après responsabilité établie. Responsable qualité. |
| Qui valide la durée des limites ? | Échéance explicite, par défaut 18 h de Tunis pour l’exemple, bornée par les garanties, la fraîcheur et le mandat. Responsable marché. |
| Quel modèle de revenu ? | Simulations sans commission. Comparer abonnement vendeur et frais explicites par vente après mesure des volumes et des coûts. Direction produit. |
| Qui organise les tournées et la chaîne du froid ? | Transporteurs habilités avec suivi de capacité, preuves et couverture inverse. Responsable logistique. |
| Quel degré d’automatisation autoriser ? | Valider le mandat et l’offre ferme par profil. À défaut, transmettre une demande de confirmation avant engagement. Direction juridique. |

## Améliorations après le socle

**Priorité d’usage.** Ajouter alertes sur le prix livré, seuil de stock proche de la péremption et recherche par délégation. **À mesurer ensuite.** Regrouper les livraisons compatibles avec accord séparé, préparer un mode bas débit pour les livreurs et tester un tableau de saisonnalité excluant les segments trop peu liquides.

# Références — Textes tunisiens à vérifier

Ces références orientent la revue. Avant la mise en service, confirmer la version applicable, les textes d’exécution, les exceptions par filière et les contrats avec les professionnels concernés.

## Vente, denrées et transport

**[R1] Circuits de distribution.** [Loi n° 94-86 du 23 juillet 1994](https://faolex.fao.org/docs/pdf/tun11744.pdf) et [décret-loi n° 2022-47 du 4 juillet 2022, JORT n° 76](https://www.cejj-justice.tn/wp-content/uploads/2022/08/Journal0762022-1.pdf#page=4). Examiner notamment les espaces de vente, les dérogations, les intervenants et le transport. [Copie du texte modificatif](https://faolex.fao.org/docs/pdf/tun218097.pdf).

**[R2] Prix.** Ministère du Commerce, [régimes de formation des prix](https://commerce.gov.tn/regimes-de-formation-des-prix_11_103). Compléter par les décisions en vigueur au jour de la mise en vente.

**[R3] Commerce électronique.** Ministère du Commerce, [environnement du commerce électronique](https://commerce.gov.tn/presentation-de-lenvironnement-du-e-commerce-en-tunisie_11_187). [Loi n° 2000-83, articles 25 à 36, reproduction Jurisite Tunisie](https://www.jurisitetunisie.com/tunisie/codes/ce/ce1020.htm). Vérifier sur le texte officiel les contrats, délais et remèdes applicables.

**[R4] Facturation.** Ministère des Finances, [obligations de facturation des assujettis à la TVA](https://www.finances.gov.tn/fr/node/75). Faire préciser le régime exact de chaque intervenant par un expert-comptable tunisien.

**[R5] Sécurité sanitaire.** [Loi n° 2019-25 du 26 février 2019, notamment articles 29 et 30](https://faolex.fao.org/docs/pdf/tun220920.pdf#page=6). Construire le dispositif de traçabilité, de retrait et de rappel avec un responsable sanitaire.

## Paiement et données

**[R6] Banque centrale de Tunisie.** [Loi n° 2016-48, articles 20 et 21](https://www.bct.gov.tn/bct/siteprod/documents/Loi_2016_48_fr.pdf#page=4). Contrôler les habilitations, les plafonds et la compatibilité réglementaire des fonds réservés.

**[R7] INPDP.** [Loi organique n° 2004-63](https://www.inpdp.tn/ressources/loi_2004.pdf) et [manuel des procédures](https://www.inpdp.tn/Manuel_procedures_INPDP.pdf). Examiner les formalités applicables, y compris les transferts à l’étranger.

# Références — Référentiels et mode de revue

Le dossier s’appuie sur le socle Python existant, sans modifier ses sources. Les liens ci-dessous fournissent les critères à décliner en exigences de recette de la future application.

| Référence | Utilisation dans le projet |
|---|---|
| [T1 · OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) | Définir les contrôles et les preuves de vérification par fonctionnalité. |
| [T2 · OWASP Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) | Protéger les sessions et organiser la récupération de compte. |
| [T3 · OWASP File Upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) | Contrôler les médias, isoler les pièces et limiter leur exposition. |
| [T4 · OWASP Transaction Authorization](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) | Lier la confirmation à une opération déterminée et empêcher le rejeu. |
| [T5 · PostgreSQL, verrouillage](https://www.postgresql.org/docs/current/explicit-locking.html) | Vérifier la concurrence sur les stocks, l’ordre des verrous et les reprises. |
| [T6 · W3C, WCAG 2.2](https://www.w3.org/TR/WCAG22/) | Viser le niveau AA, inclure tests assistés et revue manuelle. |

## Ordre de revue recommandé

1. Relire les décisions du début et les arbitrages ouverts. Valider séparément les cas B2B et B2C.
2. Ouvrir la maquette HTML hors ligne. Essayer une limite, un plan fractionné et une livraison refusée. Contrôler les chiffres du rapport CSV.
3. Examiner les six diagrammes, le schéma SQL et les cas de recette en équipe métier, technique et sécurité.
4. Noter pour chaque fichier les points acceptés et les corrections dans le registre de validation fourni. Toute révision substantielle revient en revue.

> **Dossier de conception v0.1 · 24 décembre 2026**  
> Les illustrations des produits sont synthétiques. Aucun prix ne constitue un cours observé. Aucune opération réelle, publication ou mise en production n’a été effectuée.

