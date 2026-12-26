"""Parcours hors ligne. Définir CHROMIUM_PATH pour un navigateur déjà installé."""

import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright


@pytest.fixture
def page():
    url = (
        Path(__file__).resolve().parents[1] / "04-maquettes" / "Maquettes-Sila.html"
    ).as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        onglet = browser.new_page(viewport={"width": 390, "height": 844})
        onglet.set_default_timeout(3000)
        erreurs = []
        onglet.on("pageerror", lambda e: erreurs.append(str(e)))
        onglet.goto(url)
        yield onglet
        browser.close()
        assert erreurs == []


def action(page, nom):
    page.locator(f'[data-a="{nom}"]:visible').first.click()


def test_commande_et_facture(page):
    action(page, "lot")
    action(page, "login")
    action(page, "buyer")
    action(page, "review")
    assert "253,000" in page.locator("main").inner_text()
    action(page, "confirm")
    assert "253,000" in page.locator("main").inner_text()
    action(page, "receive")
    assert "Facture" in page.locator("main").inner_text()
    action(page, "approve")
    action(page, "pay")
    assert "Versé" in page.locator("main").inner_text()


def test_accord_explicite(page):
    action(page, "login")
    action(page, "buyer")
    page.fill("#qty", "250")
    assert page.locator('[data-a="review"]:enabled').count() == 0
    page.check("#split")
    action(page, "review")
    assert "Mornag" in page.locator("main").inner_text()
    assert page.locator('[data-a="confirm"]').is_disabled()
    page.check("#consent")
    action(page, "confirm")
    assert page.locator('[data-a="receive"]').count() == 2
    action(page, "receive")
    action(page, "dispute")
    assert "Litige" in page.locator("main").inner_text()
    assert page.locator('[data-a="pay"]').count() == 0


def test_limite_annulation_et_solde(page):
    action(page, "login")
    action(page, "buyer")
    action(page, "limit")
    page.fill("#cap", "2,349")
    action(page, "review")
    action(page, "confirm")
    assert "En attente" in page.locator("main").inner_text()
    action(page, "cancel")
    assert "1 000,000" in page.locator("main").inner_text().replace("\xa0", "\u202f")


def test_vues_adaptatives(page):
    for taille in [320, 390, 768, 1280]:
        page.set_viewport_size({"width": taille, "height": 900})
        for vue in [
            "market",
            "lot",
            "login",
            "buyer",
            "seller",
            "admin",
            "book",
            "messages",
            "balance",
        ]:
            action(page, vue)
            assert page.evaluate(
                "document.documentElement.scrollWidth <= innerWidth"
            ), (vue, taille)
        action(page, "reset")


def test_retour_et_solde(page):
    action(page, "login")
    action(page, "buyer")
    action(page, "review")
    action(page, "confirm")
    action(page, "return")
    action(page, "finalize")
    assert "Retourné" in page.locator("main").inner_text()
    assert "15,000" in page.locator("main").inner_text()
    assert page.locator('[data-a="pay"]').count() == 0


def test_prix_vendeur_et_grille(page):
    action(page, "seller")
    page.select_option("#mode", index=1)
    assert "2,350 TND/kg" in page.locator("#calc").inner_text()
    page.fill("#floor", "2,600")
    assert page.locator('[data-a="save"]').is_disabled()
    action(page, "admin")
    page.fill("#rate", "19,000")
    action(page, "stage")
    action(page, "publish")
    assert "Grille v4" in page.locator("main").inner_text()
    assert "19,000" in page.locator("main").inner_text()


def test_recharge_et_limite_declenchee(page):
    action(page, "login")
    action(page, "buyer")
    action(page, "balance")
    action(page, "credit")
    assert "Crédit confirmé" in page.locator("main").inner_text()
    action(page, "buy")
    action(page, "limit")
    page.fill("#cap", "2,375")
    page.locator('[data-a="pick"][data-i="1"]').click()
    action(page, "review")
    action(page, "confirm")
    action(page, "move")
    assert "Exécuté" in page.locator("main").inner_text()


def test_protection_consommateur(page):
    action(page, "login")
    action(page, "buyer")
    action(page, "review")
    action(page, "confirm")
    action(page, "return")
    page.select_option("#reason", index=1)
    assert page.locator('[data-a="finalize"]').is_disabled()
    action(page, "hold")
    assert "Litige" in page.locator("main").inner_text()
    assert "Retourné" not in page.locator("main").inner_text()
