# Catalogue pilote · Migrations et jeux de test

**#007 · SILA-05 · 25 décembre 2026 · plan proposé**
Base `sila-app` à la révision `0377938`. Références v0.1 dans le dossier parent du dépôt, `03-donnees/schema.sql`, `03-donnees/dictionnaire.csv` et pages 22–23 du dossier. Les noms de 83 champs des 13 tables ci-dessous concordent lors du contrôle statique. Cela ne démontre ni les contraintes intertables ni les permissions. Le SQL de revue reste une référence. #014 construira des migrations distinctes après le [contrat de consultation](../architecture/pilote.md) et les tests rouges #013.

## Plan Alembic proposé

| Révision | Relations de départ | Compléments et vérifications |
|---|---|---|
| 001 · Identités et preuves | `compte` et `acteur` reliés par `habilitation`. `adresse` appartient à l’acteur. `fichier_prive` conserve les preuves. | Restreindre les états et les permissions, contrôler compte actif, profil professionnel, mandat de vente non expiré et suspension. Séparer rôle de migration et rôle applicatif. Aucune clé de chiffrement en base. Les octets de test ne constituent pas une preuve de chiffrement opérationnel. |
| 002 · Produits et circuits | `famille` parente de `produit`. `autorisation` relie vendeur et produit à la preuve privée et au valideur. | Ajouter des codes stables et des traductions FR/AR uniques par entité et langue. Interdire les cycles de famille. Définir unité, pas positif et gabarit d’attributs typés. Distinguer profil acheteur, circuit et service de transport, absent de l’autorisation actuelle. Refuser toute autorisation suspendue ou expirée. |
| 003 · Lots et médias | `lot` référence vendeur, produit et adresse du même vendeur. `media` relie lot et fichier privé. | Contrôler classe, qualité, origine publique distincte du départ, conditionnement et poids de transport mesuré en grammes. Exiger les caractéristiques du gabarit. Vérifier bornes de stock et multiples du pas. Les règles dépendant du produit se contrôlent dans le service transactionnel, avec tests d’intégrité. États explicitement autorisés, visibilité refusée par défaut. |
| 004 · Tarification et lecture | `offre` versionnée par lot, `palier` par offre et seuil, `indice` par segment, instant et révision. | Conserver une offre active au plus par lot. Vérifier seuils distincts, remises croissantes en points de base, prix exacts en millimes et plancher privé. Rendre explicite le rattachement au segment comparable avant affichage d’un indice. Le cas sans indice reste possible. |

Le service de lecture applique une liste fermée de champs publics. Il contrôle l’éligibilité à l’instant de lecture, y compris si le dossier a expiré après ouverture. Ne pas exposer les pièces ni les adresses. Prévoir un test des droits du rôle applicatif et un test négatif d’accès au contenu privé. Inspecter le plan SQL de la liste filtrée et du détail sur un jeu représentatif avant d’ajouter des index au-delà de ceux déjà proposés sur l’offre courante et les lots disponibles.

## Données synthétiques déterministes

Fixer l’horloge à `2026-12-25T09:00:00Z` (T). Réinitialiser avant chaque cas. Pour les témoins positifs, comptes et mandats actifs, autorisations de test validées jusqu’à T + 24 h, échéance des lots T + 48 h, stock initial égal au disponible, offres fixes version 1. Utiliser uniquement des identités et des références fictives. Les IDs sont réservés aux tests. Si attribués explicitement dans des colonnes identité, réaligner les séquences du schéma jetable avant les essais de création.

| Lot | Famille, produit et qualité | Stock et pas | Prix unitaires en millimes TND |
|---|---|---|---|
| A · 101 | `vegetables`, tomate ronde I de Korba, caisse de 10 kg | 200 kg, pas 10 | Base 2 500. À partir de 50 kg, 400 points de base. À partir de 100 kg, 800. Plancher privé 2 350. |
| B · 102 | Même produit, classe, calibre et conditionnement que A, Mornag, deuxième vendeur indépendant | 150 kg, pas 10 | Base 2 400, sans palier. |
| H · 103 | `oils`, huile d’olive, catégorie vierge, bidon de 5 L. Poids brut fictif mesuré de 4 800 g par colis | 40 L, pas 5 | Base fictive 12 000 par litre, sans palier. Le calcul du prix ne convertit jamais les litres en kg. |

Renseigner les noms et familles dans les deux langues. Pour le filtre de qualité, ajouter une tomate de classe II, visible sans filtre mais exclue avec `quality=I`. Préparer au moins deux comptes professionnels mandatés et un particulier. Cloner les témoins de façon indépendante pour les essais négatifs, afin qu’une autorisation invalide ne modifie pas les résultats de A et B. Utiliser un indice absent pour le cas nominal. Préparer à part un indice frais et un obsolète, sans activer le moteur d’indexation.

| Cas | Variation isolée | Preuve attendue |
|---|---|---|
| ACC-01 | Sans session, rechercher tomate I/kg puis huile/L. Tester brouillon, suspension, rappel, zéro unité, lot expiré à T et lot inexistant. | Résultats A et B, puis H seul. Tous les cas privés exclus de la liste et même 404 au détail. Média en quarantaine invisible, même sur un témoin public. |
| ACC-02 | Compte particulier authentifié avec demande de publication valide. | Refus serveur, nombre de lots et d’offres inchangé. Vérifier le service et la route. |
| CAT-01 | Professionnel sans preuve, preuve expirée à T, mandat révoqué ou autorisation suspendue. Tester séparément un dossier conforme. | Les dossiers incomplets restent en contrôle avec motif privé, jamais diffusés. Le témoin passe le contrôle sans publication réelle. |
| PRX-01 | A aux quantités 40, 50, 90 et 100 kg. Répéter à 13 kg et au-delà du stock. | Nets respectifs 2 500, 2 400, 2 400 et 2 350. Sous-total de 235 000 à 100 kg hors port. Rejet des quantités invalides. |

## Protocole de validation et de retour

1. #012 fournit une base PostgreSQL isolée, sans donnée réelle. Vérifier la cible, la révision et le propriétaire. Enregistrer l’état initial. Interdire le chargement des fixtures en dehors du test.
2. #014 applique `alembic upgrade head` depuis une base vide. Vérifier tables, clés, contraintes, rôles, valeurs par défaut et séquences. Charger les témoins par une tâche distincte et exécuter les essais de contraintes et de visibilité.
3. Sur cette base jetable uniquement, tester chaque descente en ordre inverse, puis `alembic downgrade base`. Vérifier l’absence des objets du pilote et la conservation des objets étrangers au schéma. Refaire la montée, recharger et comparer les mêmes résultats. Conserver révisions, durées, commandes, écarts et preuves.
4. En cas d’échec, interrompre les étapes dépendantes, conserver la trace et restaurer l’état initial sur copie. Une descente destructive sur des données conservées exige un plan de restauration éprouvé. Aucune migration ni restauration n’a été exécutée dans cette revue.

Reporter hors pilote les transactions financières et les ordres. #026 traite les tranches tarifaires disjointes, #027 les accords versionnés et la cohérence acteur–portefeuille–réservation–exécution, #030 la consommation concurrente du stock dans deux sessions. Le fragment de décrément fourni ne vérifie à lui seul ni le mandat, ni la version, ni le pas.
