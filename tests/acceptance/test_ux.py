"""UX-01 and public catalogue regression against the local, read-only Sila pilot."""

import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

BASE = "http://127.0.0.1:8787"
WIDTHS = (320, 390, 768, 1280)
TOMATO = {"fr": "tomate", "ar": "طماطم"}
ARTIFACTS = (
    Path(__file__).parent / ".artifacts" / datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
)
LOT = '[data-lot="101"]'


@pytest.fixture(scope="module")
def browser():
    root = Path(__file__).resolve().parents[2]
    relevant = ["src", "web/catalogue", "db/catalogue", "tests/acceptance"]
    hashes = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for folder in relevant
        for path in sorted((root / folder).rglob("*"))
        if path.suffix in {".py", ".js", ".css", ".html"}
    }
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS / "sources.json").write_text(
        json.dumps(hashes, indent=2), encoding="utf-8"
    )
    with sync_playwright() as pw:
        engine = pw.chromium.launch(
            executable_path=os.getenv(
                "CHROMIUM_PATH",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            )
        )
        try:
            yield engine
        finally:
            engine.close()


@pytest.fixture
def page(browser, lang, width, request):
    p = browser.new_page(
        viewport={"width": width, "height": 900},
        has_touch=True,
        locale=lang,
        java_script_enabled="no_script" not in request.node.name,
        color_scheme="dark" if width in (320, 768) else "light",
        reduced_motion="reduce",
    )
    errors = []
    p.on("pageerror", lambda error: errors.append(str(error)))
    p.set_default_timeout(5000)
    try:
        yield p
    finally:
        p.close()
    assert not errors


def visit(page, lang, path="/", status=200):
    response = page.goto(BASE + path + ("&" if "?" in path else "?") + "lang=" + lang)
    assert response.status == status
    assert response.headers["content-language"] == lang
    assert "no-store" in response.headers["cache-control"]
    expect(page.locator("html")).to_have_attribute("lang", lang)
    expect(page.locator("html")).to_have_attribute(
        "dir", "rtl" if lang == "ar" else "ltr"
    )


def evidence(page, lang, width, step):
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    name = f"{lang}-{width}-{step}"
    page.screenshot(
        path=ARTIFACTS / (name + ".png"), full_page=True, animations="disabled"
    )
    layout = page.evaluate("""() => ({
        client: document.documentElement.clientWidth,
        document: document.documentElement.scrollWidth,
        readyMs: performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,
        direction: getComputedStyle(document.documentElement).direction
    })""")
    assert layout["client"] == width
    assert layout["document"] <= width, (name, layout)
    assert layout["direction"] == ("rtl" if lang == "ar" else "ltr")
    return layout


def tab_to(page, selector):
    target = page.locator(selector)
    for _ in range(25):
        if target.evaluate("el => el === document.activeElement"):
            break
        page.keyboard.press("Tab")
    expect(target).to_be_focused()
    assert target.evaluate("""el => {
        const style = getComputedStyle(el);
        return (style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0) ||
            style.boxShadow !== 'none';
    }"""), f"Missing focus indication on {selector}"


def check_filters(page, lang):
    for field, value in (
        ("q", TOMATO[lang]),
        ("family", "vegetables"),
        ("quality", "I"),
        ("unit", "kg"),
    ):
        expect(page.locator("#" + field)).to_have_value(value)


def authorize_public_only(page):
    assert page.locator("form[method=post i]").count() == 0
    source = page.content().lower()
    for token in (
        "floor_millimes",
        "plancher",
        "detail_chiffre",
        "preuve_ref",
        "poids_brut_g",
        "contenu_chiffre",
    ):
        assert token not in source


@pytest.mark.parametrize("lang", ["fr", "ar"])
@pytest.mark.parametrize("width", WIDTHS)
def test_UX_01_keyboard_recovery(page, lang, width, browser):
    """Simulate one lost search and delay its retry, without mocking any success."""
    visit(page, lang)
    metrics = {"browser": browser.version, "lang": lang, "width": width, "delayMs": 300}
    metrics["initial"] = evidence(page, lang, width, "market")
    tab_to(page, "#q")
    page.keyboard.insert_text("aucun-lot-0000")
    page.keyboard.press("Enter")
    expect(page.locator("[data-lot]")).to_have_count(0)
    expect(page.locator("main")).to_contain_text(
        "Aucun lot" if lang == "fr" else "لم يتم العثور"
    )
    page.locator("#q").fill(TOMATO[lang])
    for field, value in (("family", "vegetables"), ("quality", "I"), ("unit", "kg")):
        page.locator("#" + field).select_option(value)
    attempts = []

    def interrupt(route):
        url = urlsplit(route.request.url)
        if url.path == "/" and parse_qs(url.query).get("q") == [TOMATO[lang]]:
            attempts.append(route.request.method)
            if len(attempts) == 1:
                route.abort("internetdisconnected")
                return
            time.sleep(0.3)
        route.continue_()

    page.route(BASE + "/**", interrupt)
    tab_to(page, "#submit")
    page.keyboard.press("Enter")
    expect(page.locator("#offline")).to_be_visible()
    check_filters(page, lang)
    metrics["error"] = evidence(page, lang, width, "offline")
    page.evaluate("""() => {
        window.busySeen = false;
        const observer = new MutationObserver(() => {
            if (document.querySelector('#results[aria-busy="true"]') &&
                document.querySelector('#status[role="status"]')?.textContent.trim()) window.busySeen = true;
        });
        observer.observe(document.body, {subtree:true, childList:true, attributes:true});
    }""")
    tab_to(page, "#retry")
    start = time.monotonic()
    page.keyboard.press("Enter")
    expect(page.locator("[data-lot]")).to_have_count(2)
    expect(page.locator("#offline")).to_be_hidden()
    metrics["retryMs"] = round((time.monotonic() - start) * 1000)
    assert page.evaluate("window.busySeen")
    assert attempts == ["GET", "GET"]
    assert page.locator("[data-lot]").evaluate_all(
        "els => els.map(el=>el.dataset.lot)"
    ) == ["101", "102"]
    check_filters(page, lang)
    authorize_public_only(page)
    metrics["filtered"] = evidence(page, lang, width, "filtered")
    tab_to(page, LOT)
    page.keyboard.press("Enter")
    expect(page.locator("#quantity")).to_be_visible()
    assert urlsplit(page.url).path == "/lots/101"
    authorize_public_only(page)
    page.locator("#quantity").fill("100")
    expect(page.locator("#stale")).to_be_visible()
    page.locator("#quantity").press("Enter")
    expect(page.locator("#subtotal")).to_contain_text(re.compile(r"235[,.]000"))
    expect(page.locator("#stale")).to_be_hidden()
    metrics["lot"] = evidence(page, lang, width, "lot")
    tab_to(page, "#back")
    page.keyboard.press("Enter")
    expect(page.locator(LOT)).to_be_focused()
    expect(page.locator("[data-lot]")).to_have_count(2)
    check_filters(page, lang)
    metrics["return"] = evidence(page, lang, width, "return")
    page.locator("#clear").tap()
    expect(page.locator("#q")).to_have_value("")
    page.locator("#q").fill("huile" if lang == "fr" else "زيت")
    page.locator("#unit").select_option("L")
    page.locator("#submit").tap()
    expect(page.locator("[data-lot]")).to_have_count(1)
    expect(page.locator("[data-lot]")).to_have_attribute("data-lot", "103")
    (ARTIFACTS / f"{lang}-{width}.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )


@pytest.mark.parametrize("lang", ["fr", "ar"])
@pytest.mark.parametrize("width", [390])
def test_ACC_01_PRX_01_public_detail(page, lang, width):
    visit(page, lang, "/lots/101?quantity=100")
    expect(page.locator("#subtotal")).to_contain_text(re.compile(r"235[,.]000"))
    expect(page.locator("main")).to_contain_text(re.compile(r"2[,.]350"))
    expect(page.locator("aside")).to_contain_text(
        "Connectez-vous" if lang == "fr" else "الدخول"
    )
    expect(page.locator("time")).to_contain_text("10:00")
    expect(page.locator("main")).to_contain_text(
        "hors transport" if lang == "fr" else "دون تكاليف النقل"
    )
    authorize_public_only(page)
    visit(page, lang, "/lots/101?quantity=13", 422)
    expect(page.locator("#quantity")).to_have_value("13")
    expect(page.locator("#quantity")).to_have_attribute("aria-invalid", "true")
    expect(page.locator("#quantity")).to_have_attribute(
        "aria-describedby", re.compile("quantity-error")
    )
    expect(page.locator("#quantity-error")).to_be_visible()
    expect(page.locator("#subtotal")).to_have_count(0)
    evidence(page, lang, width, "invalid")
    visit(page, lang, "/lots/103")
    expect(page.locator("main")).to_contain_text(re.compile(r"60[,.]000"))
    expect(page.locator("main")).to_contain_text(re.compile(r"12[,.]000"))
    expect(page.locator("main")).to_contain_text(
        "Bidon de 5 L" if lang == "fr" else "عبوة 5 لترات"
    )
    authorize_public_only(page)
    evidence(page, lang, width, "oil")
    visit(page, lang, "/lots/201", 404)
    private = page.locator("main").inner_text()
    visit(page, lang, "/lots/999", 404)
    assert private == page.locator("main").inner_text()
    authorize_public_only(page)


@pytest.mark.parametrize("lang", ["fr", "ar"])
@pytest.mark.parametrize("width", [320])
def test_ACC_01_no_script(page, lang, width):
    visit(page, lang)
    page.locator("#q").fill(TOMATO[lang])
    page.locator("#quality").select_option("I")
    page.locator("#submit").tap()
    expect(page.locator("[data-lot]")).to_have_count(2)
    page.locator(LOT).tap()
    expect(page.locator("#quantity")).to_be_visible()
    page.locator("#quantity").fill("100")
    page.locator("#calculate").tap()
    expect(page.locator("#subtotal")).to_contain_text(re.compile(r"235[,.]000"))
    evidence(page, lang, width, "noscript")
