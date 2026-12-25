# SILA-08 · Consulter le marché en français et en arabe

Sprint 0 · #010 · Proposition pour #018 et #020 · Révision 0.1

Un visiteur doit pouvoir répondre à trois questions avant de quitter la fiche. Quel lot est proposé, pour quelle quantité et à quel prix hors transport ? Le pilote présente des données fictives. Il ne permet ni engagement ni paiement.

Références — [cadrage](../demarrage.md), [règles métier](../metier/pilote.md), [contrat de lecture](../architecture/pilote.md) et [cahier de recette](../recette/pilote.feature).

## Parcours de référence

1. **Trouver.** Afficher la langue active, la mention « Démonstration » et le titre du marché. Proposer une recherche libellée, puis famille, qualité et unité. Appliquer les critères ensemble sur validation. Le formulaire HTML fonctionne sans JavaScript. Les fragments HTMX conservent le même résultat et la même URL de recherche. Le dernier envoi remplace le précédent même si les réponses arrivent dans le désordre.
2. **Comparer.** Chercher « tomate » ou « طماطم », légumes, classe I, kg. Conserver les codes `vegetables`, `I`, `kg` dans les paramètres. Montrer deux résultats dans l’ordre du serveur. À 10 kg, A à Korba vaut 2,500 TND/kg et B à Mornag 2,400 TND/kg. Afficher la quantité de référence sur chaque carte. Ne désigner aucun gagnant si les volumes ou les qualités diffèrent.
3. **Vérifier.** Ouvrir la fiche A. Montrer le nom, l’origine, la qualité, les 200 kg disponibles et le pas de 10 kg. Pour 100 kg, `GET /v1/lots/101?quantity=100` fournit 2,350 TND/kg et 235,000 TND hors transport. Afficher montant, unité et quantité ensemble. Le serveur calcule le prix. Ne jamais embarquer de règle de plancher dans le navigateur. Après une saisie, marquer le précédent calcul comme obsolète jusqu’à une nouvelle réponse.
4. **Décider.** Afficher la date locale à Tunis, puis l’état de l’indice distinct du prix fixe. Rendre l’invitation à se connecter sous forme de texte si la connexion n’est pas disponible. Aucun formulaire de commande, bouton de paiement ou lien sans destination.
5. **Revenir.** Le retour restaure langue, critères, page, position et focus sur la carte consultée. Revalider la disponibilité. Si la carte a disparu, annoncer le changement et cibler le titre de la liste. Effacer les filtres puis chercher l’huile en L. Sur H, afficher les litres sans conversion ni comparaison avec les tomates. Afficher la catégorie vierge, le libellé localisé du conditionnement (bidon de 5 L), le volume sélectionné et le prix au litre. Ne pas exposer le poids logistique.

## Bibliothèque visuelle

| Élément | Règle de composition |
|---|---|
| Couleurs | Clair — fond `#F6F8F6`, surface `#FFFFFF`, texte `#132F28`, action `#086551` sur texte blanc. Sombre — fond `#101916`, surface `#192521`, texte `#F0F7F4`, action `#83E3BE` sur texte foncé. Toujours associer état, mot et pictogramme. |
| Typographie | Pile système locale compatible arabe. Texte 16 px minimum, titre 28 à 40 px, prix 24 px à chiffres tabulaires. Interligne 1,5 en français et 1,7 en arabe. Respecter les réglages de taille et éviter tout espacement artificiel des lettres arabes. |
| Espacement | Échelle de 4, 8, 12, 16, 24 et 32 px. Cartes de rayon 16 px à bord discret. Laisser respirer le prix et le libellé de quantité. |
| Disposition | Marges de 16 px sur mobile. Une colonne à 320 et 390 px, deux dès 768 px si le texte tient, trois dès 1 200 px, largeur utile maximale de 1 152 px. Aucun carrousel obligatoire. |
| Interaction | Cibles tactiles d’au moins 44 × 44 px. Focus bicolore contrasté, jamais masqué. Retour visuel immédiat, transition facultative de 150 ms supprimée sous `prefers-reduced-motion`. |
| Carte de lot | Titre lié à la fiche, origine, qualité, stock, quantité, prix par unité, date. Lien accessible distinct pour chaque lot, par exemple « Tomate ronde, Korba, classe I ». Le prix et les états restent lisibles sans image. |

## Contenu bilingue

| Français | العربية |
|---|---|
| Marché de démonstration | سوق تجريبية |
| Rechercher un produit | البحث عن منتج |
| Famille · Qualité · Unité | الفئة · الجودة · الوحدة |
| Appliquer les filtres | تطبيق عوامل التصفية |
| Effacer les filtres | مسح عوامل التصفية |
| Prix indicatif hors transport | سعر استرشادي دون تكاليف النقل |
| Données insuffisantes pour calculer l’indice | البيانات غير كافية لاحتساب المؤشر |
| Indice ancien | مؤشر غير محدّث |
| Connectez-vous pour acheter | سجّل الدخول للشراء |
| Les achats sont désactivés dans cette démonstration. | الشراء غير متاح في هذه النسخة التجريبية. |

Utiliser `lang="fr" dir="ltr"` ou `lang="ar" dir="rtl"` sur le document. Traduire les messages d’assistance, noms accessibles et titres. Marquer chaque choix de langue dans sa propre langue. Transmettre `Accept-Language` et vérifier `Content-Language`. Inverser les flèches directionnelles en RTL, garder l’ordre du DOM et utiliser les propriétés CSS logiques. La recherche libre accepte `dir="auto"`. Isoler les chaînes mixtes, par exemple <bdi dir="rtl">سعر الطماطم <bdi dir="ltr">2,350 TND/kg</bdi></bdi>. Conserver trois décimales pour les dinars et les codes stables des unités. Faire relire les libellés arabes par des utilisateurs tunisiens en #021.

## États à reproduire

| Déclencheur | Comportement et texte FR / AR |
|---|---|
| Réponse retardée | Marquer la région occupée et annoncer une seule fois « Chargement… » / « جارٍ التحميل… ». Garder les contrôles utilisables. |
| Liste vide, HTTP 200 | « Aucun lot trouvé » / « لم يتم العثور على أي دفعة ». Proposer d’effacer les filtres. |
| Fiche introuvable, HTTP 404 | « Lot indisponible » / « الدفعة غير متاحة ». Même rendu pour lot inconnu ou privé. Retour à la recherche. |
| Quantité de 13 kg sur A, HTTP 422 | « Saisissez un multiple de 10 kg entre 10 et 200 kg » / « أدخل مضاعفًا للعدد 10 بين 10 و200 كغ ». Conserver la saisie et relier le message au champ avec `aria-describedby` et `aria-invalid`. |
| Réseau coupé ou HTTP 503 | « Marché indisponible. Réessayer » / « السوق غير متاحة. إعادة المحاولة ». Conserver les filtres, relancer une seule lecture et annoncer le nombre de résultats. |
| Indice absent ou ancien | `insufficient_data` laisse le prix fixe visible sans afficher d’indice à zéro. `stale` affiche le libellé d’ancienneté et l’heure du calcul. Ne pas calculer localement de délai de péremption. |

## Protocole avant validation

Pour ACC-01, PRX-01 et UX-01, commencer par les attentes visibles du [cahier](../recette/pilote.feature). Vérifier au clavier puis au tactile les quatre largeurs 320, 390, 768 et 1 280 px dans les deux sens de lecture, en clair et sombre. Inclure zoom 200 %, texte arabe long, navigation sans script, réseau ralenti et retour navigateur. Cibler 4,5:1 pour le texte courant et 3:1 pour les contrôles. Vérifier l’absence de dépassement du document, de perte de focus et de doublon après relance.

Conserver avec la révision les captures expurgées, navigateur et profil de réseau, mesures de rendu initial, décalages de page et latence d’interaction. Documenter les essais de lecteur d’écran disponibles. Ce document prépare la recette. Il ne constitue pas un résultat de test.
