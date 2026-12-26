# Sprint 3 · Contrat de simulation v1

Décision du 26 décembre 2026. La validation concerne uniquement le simulateur. Le ticket 11 reste ouvert. Aucune connexion à un établissement, aucun moyen de paiement réel, aucune collecte de données bancaires. Le code cible exclusivement les schémas temporaires de sila_test. Aucune option de bascule en production.

## Règles à vérifier

Montants en millimes entiers TND. Les horloges serveur et les dates des événements sont en UTC. Les comptes acheteur, vendeurs et transporteur sont fictifs et distincts. L’identité de la source est simulée par un objet interne de confiance. Elle ne constitue pas une signature de prestataire.

| Étape | Condition de réussite | Refus ou incertitude |
|---|---|---|
| Recharge | Événement confirmé par la source interne, référence attendue, compte, canal, devise et montant identiques. Fenêtre de 5 minutes, borne incluse. | Aucun crédit sur redirection. Référence absente, événement contradictoire, futur ou trop ancien en revue. Un seul crédit par opération et référence. |
| Réservation | Plan approuvé, mandat valide et devis non expiré. Bloquer la marchandise et l’aller chez l’acheteur. Bloquer chez chaque vendeur la moitié de la somme des deux trajets. | Refus à un millime manquant. Si le total est impair, le millime supplémentaire incombe au vendeur, conformément à la décision du porteur. |
| Incident | Écritures et stock sous une transaction unique. Aucun engagement partiel. | En cas de délai dépassé, ne pas réexécuter la demande. Rapprocher sa référence. Une confirmation tardive de réservation abandonnée impose une compensation unique, sans mouvement client local. |
| Réception | Facture privée de simulation disponible pour la ligne reçue. | Aucun versement sur réception, silence ou simple délai. Le litige suspend la ligne concernée. |
| Conformité et versement | L’acheteur habilité valide puis autorise explicitement le versement. Attendre la confirmation liée à la demande. Journaliser chaque transition. | En attente de réponse, conserver les réserves. Une réponse tardive conforme peut finaliser une seule fois. Tout écart reste à rapprocher. |
| Restitution | Après annulation autorisée avant réception, rendre la réserve et la garantie une seule fois et rétablir le stock. | Ne pas remettre en vente automatiquement un lot déjà reçu. Les retours physiques relèvent du sprint 4. |

## Valeurs de recette

- A, 100 kg. Avec 300 000 disponibles et 253 000 réservés, il reste 47 000. Garantie vendeur 15 000. Après conformité et confirmation, le vendeur reçoit 235 000 et le transporteur 18 000. La garantie est rendue.
- A, 200 kg et B, 50 kg. Réserves de 494 000 et 127 500, garanties de 21 000 et 8 000. Un incident sur B avant exécution annule tout. Après exécution, un litige sur B laisse A indépendante.
- Rapprocher les références, le journal des écritures équilibrées, les montants encore bloqués, les événements en revue et le stock. Un rejeu ne crée aucune seconde écriture.

## Conditions d’ouverture réelle

Conserver hors Git les justificatifs sensibles. Exiger les avis par filière et circuit du [registre 11](../circuits/ouverture.md), puis les références datées du contrat et des essais en environnement partenaire. Vérifier les plafonds, la durée de blocage, les garanties, la preuve de confirmation, l’annulation, la restitution, le partage et le rapprochement. Toutes ces preuves externes restent absentes. Les cinq minutes de fraîcheur sont une hypothèse du simulateur, sans engagement de délai du partenaire.
