"""Rejouer les deux livraisons fictives du 24/12/2026. Aucune opération réelle."""

import csv
from pathlib import Path

from regles import Offre, plan, retour


def tarifs():
    resultat = {}
    for origine, aller, inverse in [("Korba", 18000, 12000), ("Mornag", 7500, 8500)]:
        for arrivee, zone in [("La Marsa", 0), ("Carthage", 3000)]:
            for a, b, prix in [(origine, arrivee, aller), (arrivee, origine, inverse)]:
                for service, extra in [("Standard", 0), ("Froid", 5000)]:
                    for debut, poids in [(0, 0), (100, 6000)]:
                        resultat[a, b, service, debut, debut + 100] = (
                            prix + zone + extra + poids
                        )
    return resultat


def rapport():
    grille = tarifs()
    offres = [
        Offre("A", "Korba", 2500, 2350, 200, ((50, 400), (100, 800)), 1),
        Offre("B", "Mornag", 2400, 2250, 150, (), 2),
    ]
    lignes = []
    for vendeur, kg, prix in plan(offres, 250, autoriser_deux=True):
        origine = next(o.origine for o in offres if o.vendeur == vendeur)
        debut = 100 if kg > 100 else 0
        aller = grille[origine, "La Marsa", "Standard", debut, debut + 100]
        valeur = kg * prix
        reserve = valeur + aller
        if vendeur == "B":
            retour_du = grille["La Marsa", origine, "Standard", debut, debut + 100]
            rendu, _, participation = retour(valeur, aller, retour_du)
            verse = 0
        else:
            retour_du = rendu = participation = 0
            verse = valeur
        depense = reserve - rendu
        port = aller + retour_du
        ecart = depense + participation - verse - port
        lignes.append(
            (
                vendeur,
                kg,
                valeur,
                aller,
                retour_du,
                reserve,
                rendu,
                depense,
                participation,
                verse,
                port,
                ecart,
            )
        )
    lignes.append(("TOTAL", *(sum(col) for col in list(zip(*lignes))[1:])))
    return lignes


def tnd(v):
    return f"{v // 1000},{v % 1000:03d}"


def ecrire(dossier: Path):
    dossier.mkdir(exist_ok=True, parents=True)
    with (dossier / "grille-v3.csv").open("w", encoding="utf-8-sig", newline="") as f:
        csvout = csv.writer(f, delimiter=";")
        csvout.writerow(
            ["Départ", "Arrivée", "Service", "Kg min exclus", "Kg max inclus", "TND"]
        )
        for dimensions, cout in tarifs().items():
            csvout.writerow([*dimensions, tnd(cout)])
    with (dossier / "cloture-2026-12-24.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        csvout = csv.writer(f, delimiter=";")
        csvout.writerow(
            [
                "Vendeur",
                "Kg exécutés",
                "Brut produit TND",
                "Aller TND",
                "Retour réalisé TND",
                "Réservé TND",
                "Restitué TND",
                "Dépense acheteur TND",
                "Part vendeur TND",
                "Versé vendeur TND",
                "Transport dû TND",
                "Écart TND",
            ]
        )
        for vendeur, q, *valeurs in rapport():
            csvout.writerow([vendeur, q, *(tnd(v) for v in valeurs)])


if __name__ == "__main__":
    ecrire(Path("simulation"))
    for ligne in rapport():
        print(
            ligne[0],
            ligne[1],
            "kg / dépense acheteur",
            tnd(ligne[7]),
            "TND / écart",
            tnd(ligne[-1]),
            "TND",
        )
