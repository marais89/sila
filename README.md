# Sila · Place de marché agricole et alimentaire en Tunisie

**Dossier de conception v0.1 soumis à validation le 24 décembre 2026.** Les prix, courbes, photos illustratives et comptes sont fictifs. Le dossier est autonome et ne modifie pas le projet Python existant.

## Commencer par une simulation

1. Lire [Dossier-Sila.pdf](Dossier-Sila.pdf). Les pages 3 à 5 décrivent les décisions et les rôles. Les pages 13 à 15 chiffrent les cas d’achat et de retour. Les pages 26 et 27 présentent les points à faire vérifier avant une vente réelle.
2. Ouvrir [Maquettes-Sila.html](04-maquettes/Maquettes-Sila.html) dans un navigateur local avec JavaScript activé. Si la visionneuse du téléphone bloque l’interactivité, enregistrer le fichier et l’ouvrir dans un navigateur. Les captures sont intégrées au PDF.
3. Choisir la tomate ronde puis « Se connecter pour acheter » et sélectionner un profil d’essai. À 100 kg, choisir A ou B. À 250 kg, rechercher deux vendeurs, consulter les frais de retour, accepter la répartition et confirmer.
4. Signaler la réception du lot A et autoriser son versement. Sur B, simuler un retour ordinaire. Le solde final attendu est de **498,000 TND** sur les 1 000,000 de départ. Le motif de non-conformité ouvre à la place une revue sans retenue automatique.
5. Pour une limite différée, réinitialiser, choisir B à 100 kg et fixer 2,375 TND/kg. Utiliser l’action de simulation de changement de prix ou annuler l’ordre. Le bouton de simulation fait atteindre exactement la limite. Le dossier montre aussi un prix inférieur plus favorable.
6. Consulter Vendeur, Administration, Solde et Messages. Une actualisation efface les essais. Aucun réseau ni compte réel ne sont nécessaires.

## Contenu

| Répertoire | Documents |
|---|---|
| 01-cadrage | [Spécifications modifiables](01-cadrage/specifications.md) avec règles, ergonomie, sécurité, conformité et sources. |
| 02-architecture | Six schémas SVG modifiables, de la vue générale aux relations de données. |
| 03-donnees | [Schéma de revue](03-donnees/schema.sql), [dictionnaire](03-donnees/dictionnaire.csv) de 268 champs et fragment de réservation de stock. |
| 04-maquettes | Démonstrateur HTML autonome et 13 captures extraites des parcours. |
| 05-recette | [35 cas à vérifier](05-recette/recette.csv), exemples de calcul en Python, 32 tests, [matrice fictive](05-recette/grille-v3.csv) et [rapport de clôture](05-recette/cloture-2026-12-24.csv). |
| 06-livraison | [Contexte pour la suite](06-livraison/contexte.md) et [procédure de vérification](06-livraison/verification.md). |

## Validation par fichier

Le [registre de validation](Validation-Sila.csv) recense chaque livrable par identifiant et empreinte SHA-256. Le registre lui-même n’est pas inclus dans son propre calcul. Pour chaque ligne, indiquer « Validé », « À corriger » ou « À discuter », avec un commentaire si nécessaire. Les fichiers séparés fournis dans la conversation sont identiques à leur exemplaire dans l’archive.

Les CSV utilisent un point-virgule comme séparateur et une virgule décimale. Les chiffres de la clôture supposent que les deux livraisons sont terminées le même jour. Les dates de la maquette restent illustratives. Aucun dépôt, paiement ni déploiement n’est déclenché par ces fichiers.

