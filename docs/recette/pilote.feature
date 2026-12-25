# language: fr
# #005 · SILA-03 · v0.1 · spécification avant TDD (#013), recette et TNR (#020).
# Références docs/demarrage.md et docs/architecture/pilote.md. A = 101, B = 102, H = 103.
# Isoler chaque exemple. En fin de cas, annuler les écritures, vider cache et session, rétablir l’horloge.
# Conserver révision, environnement, jeu, requêtes et réponses expurgées, état avant/après et capture si UI.
# Journaliser OK, KO, bloqué ou non exécuté. L’absence de service ne constitue pas un refus métier.
@pilote @P0
Fonctionnalité: Consulter deux familles sans autoriser de transaction
  Contexte:
    Étant donné une base isolée et une horloge figée au 25 décembre 2026 à 10 h à Tunis
    Et les lots publics de démonstration suivants
      | lot | produit      | origine | qualité | unité | stock | pas |
      | A   | tomate ronde | Korba   | I       | kg    | 200   | 10  |
      | B   | tomate ronde | Mornag  | I       | kg    | 150   | 10  |
    Et H est une huile d’olive vierge en bidons de 5 L avec 40 L disponibles à 12000 millimes par litre
    Et A vaut 2500 millimes par kg avec remises non cumulables de 4 % dès 50 kg et de 8 % dès 100 kg et plancher privé de 2350
    Et B vaut 2400 millimes par kg et le poids de transport de H est distinct de son volume
    Et les ordres, paiements et publications réels sont désactivés

  @ACC-01 @api @web
  Scénario: Distinguer les familles et ouvrir deux fiches sans session
    Étant donné un visiteur anonyme et une tomate témoin de classe II
    Quand il appelle GET /v1/marche?q=tomate&family=vegetables&quality=I&unit=kg en français
    Alors la réponse 200 contient seulement A puis B pour 10 kg chacun et un total de 2 résultats
    Quand il ouvre A via GET /v1/lots/101?quantity=100
    Alors la fiche indique Korba, classe I, disponibilité, pas de 10 kg, prix indicatif par kg, date et fraîcheur
    Et la page HTML du lot A invite à se connecter sans permettre de créer un ordre
    Quand il efface les filtres et recherche une huile en L puis ouvre GET /v1/lots/103
    Alors la fiche et le rendu indiquent la catégorie vierge, le conditionnement en bidon et le volume de 5 L
    Et le prix par défaut vaut 12000 millimes par litre et 60000 millimes pour 5 L sans conversion de poids
    Et ni A ni B ne figure dans cette comparaison
    Et les réponses JSON et HTML ne contiennent ni champ de plancher, adresse exacte, solde, ordre privé ni lien vers un média en quarantaine

  @ACC-01 @api @tnr
  Plan du scénario: Garder une ressource non publique invisible y compris après mise en cache
    Étant donné un lot témoin dans l’état « <état> » et un identifiant inconnu de même format
    Quand le visiteur appelle GET /v1/marche et GET /v1/lots/{id}?quantity=13 deux fois
    Alors le lot est absent des résultats et du décompte public
    Et la fiche renvoie 404 avec {"code":"lot_not_found"} comme pour l’identifiant inconnu
    Et chaque réponse indique Cache-Control no-store
    Et aucun détail privé ne figure dans le corps, les en-têtes ou le rendu HTML
    Exemples:
      | état                 |
      | brouillon            |
      | suspendu             |
      | rappelé              |
      | épuisé               |
      | expiré               |
      | justificatif expiré  |

  @ACC-02 @api @domaine
  Plan du scénario: Refuser une publication sans habilitation indépendamment de l’interface
    Étant donné un profil authentifié « <profil> » et une fiche de lot valide selon le contrat de publication
    Quand il demande la création via POST /v1/lots puis directement au service métier
    Alors la réponse HTTP vaut 403 avec {"code":"publication_forbidden"}
    Et le service refuse la publication pour défaut d’habilitation
    Et après chaque demande les lots, le stock et les événements de publication restent inchangés
    Et une route absente ou une erreur de validation de la fiche ne valide pas ce cas
    Exemples:
      | profil                               |
      | particulier                          |
      | professionnel suspendu               |
      | professionnel au mandat échu         |
      | professionnel avec mandat achat seul |

  @CAT-01 @domaine
  Plan du scénario: Contrôler les justificatifs avant diffusion
    Étant donné un professionnel mandaté avec un justificatif « <pièce> » et tous les autres critères satisfaits
    Quand le service évalue son dossier
    Alors le résultat métier est « <résultat> » avec le motif « <motif> »
    Et aucun lot supplémentaire ne paraît dans GET /v1/marche pendant le pilote
    Exemples:
      | pièce                           | résultat    | motif                  |
      | absent                          | en contrôle | justificatif manquant  |
      | expiré depuis hier              | en contrôle | justificatif expiré    |
      | expiré à l’instant du contrôle  | en contrôle | justificatif expiré    |
      | valable jusqu’à demain          | éligible    | aucun blocage métier   |

  @CAT-01 @domaine @tnr
  Scénario: Réévaluer le mandat malgré un justificatif toujours valide
    Étant donné un professionnel éligible avec un justificatif valable jusqu’à demain
    Quand le mandat de vente est révoqué puis le dossier réévalué
    Alors le contrôle refuse l’action avec un motif de révocation réservé au mandataire
    Et aucune offre ni aucun lot ne sont créés et aucun événement de publication n’est émis

  @PRX-01 @domaine @api
  Plan du scénario: Calculer les paliers de A en millimes hors transport
    Quand le service puis GET /v1/lots/101?quantity=<kg> chiffrent A
    Alors le prix net est <unitaire> millimes par kg et le total marchandise vaut <total> millimes
    Et aucun stock ni solde ne change
    Exemples:
      | kg  | unitaire | total  |
      | 40  | 2500     | 100000 |
      | 50  | 2400     | 120000 |
      | 60  | 2400     | 144000 |
      | 90  | 2400     | 216000 |
      | 100 | 2350     | 235000 |
      | 110 | 2350     | 258500 |
      | 200 | 2350     | 470000 |

  @PRX-01 @domaine @api @tnr
  Plan du scénario: Refuser une quantité invalide sans arrondir ni consommer le stock
    Quand le visiteur appelle GET /v1/lots/101?quantity=<kg>
    Alors le serveur répond 422 avec {"code":"invalid_parameter","field":"quantity"} sans produire de prix ni modifier le stock
    Exemples:
      | kg  |
      | 0   |
      | 13  |
      | 210 |

  @UX-01 @web
  Plan du scénario: Retrouver la recherche après une interruption sur mobile et ordinateur
    Étant donné un visiteur en « <langue> » avec direction « <sens> » et fenêtre de <largeur> par 900 pixels CSS
    Quand il effectue le parcours ACC-01 au clavier avec chargement retardé
    Alors chaque étape garde un focus visible et la largeur du document ne dépasse pas celle de la fenêtre
    Et le chargement est annoncé et les prix, unités et dates restent lisibles dans le bon sens
    Quand une recherche sans résultat est suivie d’une panne simulée sur la recherche de tomate
    Alors l’écran distingue liste vide et erreur réseau et conserve les derniers filtres
    Quand le réseau revient et le visiteur relance puis ouvre A et revient à la liste
    Alors il retrouve ses filtres et le focus sur A sans doublon
    Et une donnée marquée périmée par le serveur n’est jamais présentée comme actuelle
    Exemples:
      | langue | sens | largeur |
      | fr     | ltr  | 320     |
      | fr     | ltr  | 390     |
      | fr     | ltr  | 768     |
      | fr     | ltr  | 1280    |
      | ar     | rtl  | 320     |
      | ar     | rtl  | 390     |
      | ar     | rtl  | 768     |
      | ar     | rtl  | 1280    |
