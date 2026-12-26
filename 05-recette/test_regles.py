"""Contrats métier exécutables. Montants en millimes et poids entiers en kg."""

from dataclasses import replace

from regles import Offre, cotation, devis, indice, meilleur, prix_net

A = Offre("A", "Korba", 2500, 2350, 200, ((50, 400), (100, 800)), 1)
B = Offre("B", "Mornag", 2400, 2250, 150, (), 2)


def test_paliers_non_cumulables():
    assert prix_net(A, 40) == 2500
    assert prix_net(A, 50) == 2400


def test_plancher_et_remise_effective():
    assert prix_net(A, 100) == 2350
    assert devis(A, 100, 18000).marchandise == 235000


def test_limite_ne_porte_que_sur_la_marchandise():
    assert cotation(A, 100, 18000, 2350) == "EXECUTABLE"
    assert cotation(A, 100, 18000, 2349) == "ATTENTE"


def test_transport_inconnu_ne_devient_pas_gratuit():
    assert cotation(A, 100, None, None) == "TARIF_ABSENT"
    assert cotation(A, 100, 0, None) == "EXECUTABLE"


def test_priorite_prix_puis_anciennete():
    assert meilleur([B, A], 100) == A
    assert meilleur([B, A], 50) == A


def test_distinguer_prix_et_total():
    assert devis(A, 100, 18000).livre == 253000
    assert devis(B, 100, 7500).livre == 247500


def test_auto_achat_et_date_limite():
    assert cotation(A, 100, 18000, None, vendeur_acheteur="A") == "AUTO_ACHAT"
    assert cotation(replace(A, valide=False), 100, 18000, None) == "INELIGIBLE"


def test_quantite_et_stock():
    assert cotation(A, 0, 18000, None) == "QUANTITE_INVALIDE"
    assert cotation(A, 13, 18000, None) == "QUANTITE_INVALIDE"
    assert cotation(A, 210, 18000, None) == "STOCK_INSUFFISANT"


def test_arrondi_au_millime_superieur_a_la_demi_unite():
    assert (
        prix_net(replace(A, brut=2501, plancher=100, paliers=((10, 5000),)), 10) == 1251
    )


def test_cours_pondere_sur_transactions_admissibles():
    assert indice([(2300, 100), (2400, 200), (2500, 100)], vendeurs=3) == 2400


def test_pas_de_faux_cours():
    assert indice([], 0) is None
    assert indice([(2300, 100), (2400, 200), (2500, 100)], 1) is None


def test_changement_transport_ne_change_pas_limite():
    assert cotation(A, 100, 18000, 2350, port_accepte=16000) == "PORT_A_VALIDER"
    assert cotation(A, 100, 16000, 2350, port_accepte=18000) == "EXECUTABLE"


def test_un_seul_par_defaut():
    from regles import plan

    assert plan([A, B], 250) == ()
    assert plan([A, B], 100, autoriser_deux=True) == (("A", 100, 2350),)


def test_deux_apres_accord_et_limite_par_ligne():
    from regles import plan

    assert plan([B, A], 250, autoriser_deux=True) == (("A", 200, 2350), ("B", 50, 2400))
    assert plan([A, B], 250, autoriser_deux=True, limite=2399) == ()
    assert plan([A, B], 360, autoriser_deux=True) == ()


def test_remise_sur_quantite_reelle():
    from regles import plan

    a = replace(A, stock=60)
    b = replace(B, stock=50)
    assert plan([a, b], 100, autoriser_deux=True) == (("A", 60, 2400), ("B", 40, 2400))


def test_solde_et_validation():
    from regles import Solde

    s = Solde(300000)
    assert s.bloquer(253000) == "BLOQUE"
    assert (s.disponible, s.bloque, s.verse) == (47000, 253000, 0)
    assert s.verser(235000, 18000) == "VALIDATION_REQUISE"
    assert s.valider() == "VALIDE"
    assert s.verser(235000, 18000) == "VERSE"
    assert s.verser(235000, 18000) == "DEJA_VERSE"
    assert (s.disponible, s.bloque, s.verse, s.fret) == (47000, 0, 235000, 18000)


def test_refus_sans_fonds_et_gel():
    from regles import Solde

    s = Solde(252999)
    assert s.bloquer(253000) == "INSUFFISANT"
    assert s.bloquer(200000) == "BLOQUE"
    assert s.contester() == "LITIGE"
    assert s.valider() == "REFUSE"
    assert s.verser(190000, 10000) == "VALIDATION_REQUISE"
    assert s.bloque == 200000
    assert s.restituer() == "RESTITUE"
    assert s.disponible == 252999


def test_restitution_du_reliquat_et_silence():
    from regles import Solde

    s = Solde(300000)
    s.bloquer(268000)
    assert s.ajuster(253000) == "BLOQUE"
    assert s.ajuster(255000) == "REFUSE"
    assert s.disponible == 47000
    assert s.verser(235000, 18000) == "VALIDATION_REQUISE"


def test_prix_indexe():
    from regles import indexer

    assert indexer(A, 2400).brut == 2400
    assert indexer(A, 2320).brut == 2350
    assert indexer(A, None).valide is False
    assert indexer(A, 3000).valide is False


def test_retour():
    from regles import retour

    assert retour(235000, 18000, 12000) == (238000, 15000, 15000)
    achat, acheteur, vendeur = retour(235000, 18001, 12000)
    assert acheteur + vendeur == 30001
    assert achat + acheteur == 253001


def test_cloture_et_reconciliation():
    from journee import rapport, tarifs

    assert len(tarifs()) == 32
    assert rapport()[-1] == (
        "TOTAL",
        250,
        590000,
        31500,
        8500,
        621500,
        119500,
        502000,
        8000,
        470000,
        40000,
        0,
    )
