# #006 · Contrôles de sécurité du catalogue

Base 0377938. Revue de conception. Pour chaque ligne, conserver la révision, le rôle synthétique, les données avant et après, la commande et une preuve expurgée. Un contrôle absent reste à exécuter.

| Frontière | Essai sur données fictives | Résultat bloquant la livraison |
|---|---|---|
| Visiteur → projection publique | ACC-01, comparer les propriétés API, HTML, attributs, cache et traces à la liste publique | Plancher, adresse exacte, justificatif, identifiant privé, ordre ou solde visibles |
| Catalogue → lots et médias | Demander un identifiant absent puis un lot suspendu, expiré ou rappelé. Inspecter le cache après retrait | Lot identifié ou lien vers un média privé ou en quarantaine |
| Particulier → publication | ACC-02, rejouer une demande valide avec rôle non autorisé | Création, modification ou événement de publication malgré le refus |
| Professionnel → habilitation | CAT-01, comparer preuve manquante, expirée, acteur suspendu et témoin habilité | Diffusion non autorisée ou activation effective des ventes du pilote |
| Recherche → stockage et rendu | Vérifier requêtes paramétrées, encodage des caractères spéciaux, CSP et échappement des gabarits | Entrée réinterprétée comme code ou erreur révélant le stockage |
| API → calcul | PRX-01, recalcul côté serveur et comparaison des seuils | Prix imposé par le navigateur ou divulgation du champ plancher |

Avant #019, joindre l’inventaire des versions, les analyses de dépendances et de secrets, les avis datés, leur applicabilité et les contre-tests. Tout incident de confidentialité ou droit indu bloque le lot. Enregistrer le responsable, la correction et le test de non-régression. Aucun visa de sécurité délivré par cette fiche.
