"""Simulateur déterministe d'un marché fictif. Aucune réservation ni écriture réseau.

Périmètre réduit à une offre par vendeur, prix en millimes, kg entiers par pas de
10. L'appelant filtre les autorisations, les trajets et la qualité avant le plan.
"""

from dataclasses import dataclass
from itertools import combinations


@dataclass(frozen=True)
class Offre:
    vendeur: str
    origine: str
    brut: int
    plancher: int
    stock: int
    paliers: tuple[tuple[int, int], ...]
    priorite: int
    valide: bool = True

    def __post_init__(self):
        if self.brut <= 0 or self.stock < 0 or not 0 <= self.plancher <= self.brut:
            raise ValueError("Données de vente invalides")
        if any(q <= 0 or not 0 <= bps < 10000 for q, bps in self.paliers):
            raise ValueError("Seuil ou remise invalide")
        if any(
            q >= r or b > c for (q, b), (r, c) in zip(self.paliers, self.paliers[1:])
        ):
            raise ValueError("Paliers non croissants")


@dataclass(frozen=True)
class Devis:
    marchandise: int
    port: int

    @property
    def livre(self) -> int:
        return self.marchandise + self.port


def prix_net(o: Offre, q: int) -> int:
    bps = max((b for seuil, b in o.paliers if seuil <= q), default=0)
    return max(1, o.plancher, (o.brut * (10000 - bps) + 5000) // 10000)


def cotation(
    o: Offre,
    q: int,
    port: int | None,
    limite: int | None,
    vendeur_acheteur: str | None = None,
    port_accepte: int | None = None,
) -> str:
    """Vérifie une offre, indépendamment de la durée et du mandat d'exécution."""
    if type(q) is not int or q <= 0 or q % 10:
        return "QUANTITE_INVALIDE"
    if not o.valide:
        return "INELIGIBLE"
    if o.vendeur == vendeur_acheteur:
        return "AUTO_ACHAT"
    if o.stock < q:
        return "STOCK_INSUFFISANT"
    if limite is not None and prix_net(o, q) > limite:
        return "ATTENTE"
    if port is None or port < 0:
        return "TARIF_ABSENT"
    if port_accepte is not None and port > port_accepte:
        return "PORT_A_VALIDER"
    return "EXECUTABLE"


def devis(o: Offre, q: int, port: int) -> Devis:
    raison = cotation(o, q, port, None)
    if raison != "EXECUTABLE":
        raise ValueError(raison)
    return Devis(prix_net(o, q) * q, port)


def meilleur(offres: list[Offre], q: int) -> Offre | None:
    candidats = (o for o in offres if cotation(o, q, 0, None) == "EXECUTABLE")
    return min(
        candidats, key=lambda o: (prix_net(o, q), o.priorite, o.vendeur), default=None
    )


def plan(
    offres: list[Offre],
    q: int,
    *,
    autoriser_deux: bool = False,
    limite: int | None = None,
) -> tuple[tuple[str, int, int], ...]:
    """Recherche exhaustive pédagogique, plafonnée à deux vendeurs. Jamais d'achat."""
    if type(q) is not int or q <= 0 or q % 10 or q > 10000:
        return ()
    eligibles = sorted(
        (o for o in offres if o.valide), key=lambda o: (o.priorite, o.vendeur)
    )
    if len({o.vendeur for o in eligibles}) != len(eligibles):
        raise ValueError("Une offre par vendeur pour ce simulateur")
    seul = meilleur(eligibles, q)
    if seul and (limite is None or prix_net(seul, q) <= limite):
        return ((seul.vendeur, q, prix_net(seul, q)),)
    if not autoriser_deux:
        return ()
    choix = ()
    cout = None
    for a, b in combinations(eligibles, 2):
        for x in range(q - 10, 0, -10):
            y = q - x
            if x > a.stock or y > b.stock:
                continue
            pa, pb = prix_net(a, x), prix_net(b, y)
            if limite is not None and max(pa, pb) > limite:
                continue
            total = x * pa + y * pb
            if cout is None or total < cout:
                cout = total
                choix = ((a.vendeur, x, pa), (b.vendeur, y, pb))
    return choix


def indice(lignes: list[tuple[int, int]], vendeurs: int) -> int | None:
    """L'appelant vérifie la fenêtre, la comparabilité et l'indépendance."""
    if any(p <= 0 or q <= 0 for p, q in lignes):
        raise ValueError("Exécution invalide")
    volume = sum(q for _, q in lignes)
    if len(lignes) < 3 or not 3 <= vendeurs <= len(lignes) or volume < 100:
        return None
    return (sum(p * q for p, q in lignes) + volume // 2) // volume


@dataclass
class Solde:
    """Projection fictive d'une réservation unique, après retour du prestataire.

    Modèle pédagogique sans identifiants, écritures durables ou appels externes.
    La validation représente l'accord explicite de l'acheteur après réception.
    """

    disponible: int
    bloque: int = 0
    verse: int = 0
    fret: int = 0
    etat: str = "LIBRE"

    def bloquer(self, montant: int) -> str:
        if montant <= 0 or self.etat != "LIBRE":
            return "REFUSE"
        if montant > self.disponible:
            return "INSUFFISANT"
        self.disponible -= montant
        self.bloque = montant
        self.etat = "BLOQUE"
        return self.etat

    def ajuster(self, montant: int) -> str:
        if self.etat != "BLOQUE" or not 0 < montant <= self.bloque:
            return "REFUSE"
        self.disponible += self.bloque - montant
        self.bloque = montant
        return self.etat

    def contester(self) -> str:
        if self.etat != "BLOQUE":
            return "REFUSE"
        self.etat = "LITIGE"
        return self.etat

    def valider(self) -> str:
        if self.etat != "BLOQUE":
            return "REFUSE"
        self.etat = "VALIDE"
        return self.etat

    def verser(self, vendeur: int, fret: int) -> str:
        if self.etat == "VERSE":
            return "DEJA_VERSE"
        if self.etat != "VALIDE":
            return "VALIDATION_REQUISE"
        if vendeur <= 0 or fret < 0 or vendeur + fret != self.bloque:
            return "REFUSE"
        self.verse = vendeur
        self.fret = fret
        self.bloque = 0
        self.etat = "VERSE"
        return self.etat

    def restituer(self) -> str:
        """Annulation ou remboursement déjà autorisé et confirmé par le partenaire."""
        if self.etat not in ("BLOQUE", "LITIGE"):
            return "REFUSE"
        self.disponible += self.bloque
        self.bloque = 0
        self.etat = "RESTITUE"
        return self.etat


def indexer(offre: Offre, reference: int | None) -> Offre:
    """Politique proposée. Une variation de plus de 10 % suspend la cotation."""
    from dataclasses import replace

    if reference is None or abs(reference - offre.brut) * 10 > offre.brut:
        return replace(offre, valide=False)
    return replace(offre, brut=max(reference, offre.plancher))


def retour(marchandise: int, aller: int, inverse: int) -> tuple[int, int, int]:
    """Renvoie le crédit acheteur, puis les parts acheteur et vendeur.

    Simulation après constat du retour. La réserve du vendeur est indépendante.
    Le millime indivisible va à la charge du vendeur, à valider contractuellement.
    """
    if marchandise <= 0 or min(aller, inverse) < 0:
        raise ValueError("Montant invalide")
    part_acheteur = (aller + inverse) // 2
    montant_initial = max(marchandise + aller, part_acheteur)
    return (
        montant_initial - part_acheteur,
        part_acheteur,
        aller + inverse - part_acheteur,
    )
