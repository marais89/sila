# Cotation et exécution · Simulation v1 · #024

Contrat de recette du 26 décembre 2026 pour les tickets #025 et #027 à #031. Les valeurs sont des hypothèses de démonstration. Aucune exécution réelle.

## Indice tomate

Toutes les cinq minutes UTC, sélectionner les ventes finalisées sur les 24 dernières heures, borne basse exclue et borne haute incluse. Séparer produit, variété, classe, calibre, unité, conditionnement et bassin. Écarter les annulations, retours, opérations liées, litiges et anomalies en examen. Compter les vendeurs par groupe indépendant. Conserver la version, les références admises, les exclusions motivées et l’instant de calcul. Une correction crée une nouvelle version.

Exiger trois ventes, trois vendeurs indépendants et 100 kg au minimum. Calculer en millimes le rapport entre la somme des produits prix net × quantité et la quantité totale, hors port. Arrondir une seule fois, demi-millime vers le haut.

| Cas | Entrée | Résultat |
|---|---|---|
| PRX-03 | 100 kg à 2 300, 200 à 2 400 et 100 à 2 500, vendeurs indépendants | 2 400 millimes/kg |
| PRX-03 | Même série pour un seul vendeur, ou 99 kg au total | Données insuffisantes |
| PRX-02 | Base acceptée 2 400, référence âgée de 15 minutes, nouvelle base 2 160 ou 2 640 | Borne admise |
| PRX-02 | 2 159 ou 2 641 | Suspendre et demander une revue |
| PRX-02 | Référence absente ou âgée de 15 minutes et une seconde | Suspendre la cotation indexée |

## Ordres fictifs

1. Revalider mandat, échéance, qualité, stock, livraison et indépendance à chaque tentative. Refuser toute action après révocation. Un ordre expire à son échéance UTC explicite. Pour les essais, durée maximale de 24 h et devis valable cinq minutes au plus, sans dépasser la validité des offres.
2. Classer les acheteurs par meilleure limite compatible, puis heure serveur et identifiant stable. Une modification de prix ou de quantité perd le rang. Départager les vendeurs capables de tout livrer par prix net, ancienneté serveur et identifiant. Le plancher reste privé.
3. Si aucun vendeur unique ne convient, proposer au plus deux vendeurs pour le scénario A/B. Minimiser la marchandise après remise, respecter les pas, vérifier les deux trajets de chaque ligne. Exiger un accord distinct sur la version et les lignes exactes. Tout changement impose une nouvelle confirmation. Réserver tout ou rien.
4. ORD-01 et ORD-02 à 100 kg sur A avec 18 000 millimes de port. Une limite de 2 350 accepte le prix net de 2 350. À 2 349, attendre puis restituer intégralement la réserve fictive à l’annulation.

Les limites de durée et de nombre de vendeurs sont des paramètres de test. Commission et revenus simulés nuls. Mandat limité au profil fictif et à la portée accordée. Aucun mandat commercial, tarif réel ou droit d’exploitation n’est déduit de ces essais.
