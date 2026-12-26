# Sprint 4 · Livraison et retour ordinaire · Ticket 36

Le premier incrément calcule la ventilation d’un retour à partir des prix figés de la ligne acceptée. Ce calcul ne déplace aucun fonds. L’écriture comptable et les contrôles de tournée restent à intégrer.

## Recette RET-01

Pour 100 kg de tomates du vendeur A, la réserve acheteur inclut 235 000 millimes de produit et 18 000 d’aller. La grille v3 donne 12 000 pour le trajet inverse. Chaque partie supporte 15 000. La restitution acheteur est de 238 000, portant son disponible de 47 000 à 285 000. La garantie du vendeur couvre sa part. Aucun prix de marchandise n’est versé. Un total impair reste suspendu sans arrondi.

## Suite de l’intégration

- Vérifier le mandat du livreur et son affectation à la tournée. Conserver les heures, la température, le poids facturable et les références de preuve par ligne.
- Distinguer arrivée, réception et décision de conformité. Pour une absence, tester deux tentatives documentées en simulation. Le silence ne vaut jamais accord.
- Rejouer les événements hors connexion dans l’ordre et une seule fois. Isoler les doublons contradictoires pour examen.
- Exiger les conditions acceptées et la preuve du retour. Bloquer les cas de litige, rappel, versement engagé ou tarif absent. Aucun débit automatique dans ces cas.
- Dans une transaction unique, vérifier les réserves et la garantie puis restituer et payer le transport une seule fois. Ne pas remettre le lot retourné en vente et ne pas modifier la réputation automatiquement.
