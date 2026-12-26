# Grilles de transport · #026

L’aller et le retour sont deux tarifs indépendants. La clé de recherche comprend la version applicable à la date du devis, les délégations ordonnées, le service et le poids facturable mesuré. Les tranches sont ouvertes à gauche et fermées à droite. Les montants sont en millimes. Un volume en litres exige un poids distinct.

## Recette sur la grille fictive v3

| Trajet standard | 100 kg | 101 kg | 200 kg |
|---|---:|---:|---:|
| Korba vers La Marsa | 18 000 | 24 000 | 24 000 |
| La Marsa vers Korba | 12 000 | 18 000 | 18 000 |

TRP-01 exige une seule tranche par trajet et par service. Rejeter les poids nuls, négatifs ou hors couverture, les doublons, trous et chevauchements. Contrôler chaque sens avant de proposer la vente. Une grille Froid ne remplace jamais une grille Standard. La source des exemples est `../../../05-recette/grille-v3.csv`.

TRP-02 propose 19 000 millimes pour le premier tarif aller Standard en v4. Un second agent distinct valide une date future. Tester le refus de l’auto-approbation et de la rétroactivité. Basculer atomiquement à la date d’effet UTC. À cet instant, un nouveau devis à 100 kg vaut 19 000. Une transaction v3 conserve 18 000. Un devis recalculé doit être reconfirmé. Conserver les versions approuvées immuables et la trace des deux décisions.
