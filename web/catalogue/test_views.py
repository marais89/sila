"""Check localized pages with public API examples independently of a running server."""

import json
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).parent


def render(view, data, *, lang="fr", error=None, **filters):
    env = Environment(
        loader=FileSystemLoader(ROOT), autoescape=True, undefined=StrictUndefined
    )
    env.filters["tunis_time"] = lambda _: "25/12/2026 10:00"
    return env.get_template(view + ".html").render(
        lang=lang, data=data, filters=filters, error=error
    )


@pytest.fixture
def lot():
    doc = (ROOT.parents[1] / "docs/architecture/pilote.md").read_text(
        encoding="utf-8-sig"
    )
    return json.loads(doc.split("```json", 1)[1].split("```", 1)[0])


@pytest.mark.parametrize(("lang", "direction"), [("fr", "ltr"), ("ar", "rtl")])
def test_market(lot, lang, direction):
    data = {"items": [lot], "total": 1, "page": 1, "size": 20}
    html = render("market", data, lang=lang, q="<em>user</em>")
    assert f'dir="{direction}"' in html
    assert "/lots/101?" in html and "2,350" in html and "100 kg" in html
    assert "<em>user</em>" not in html and "&lt;em&gt;user&lt;/em&gt;" in html
    assert "Korba" in html or "قربة" in html


def test_detail(lot):
    html = render("detail", lot)
    assert "235,000" in html and "Connectez-vous pour acheter" in html
    invalid = render("detail", lot, error="invalid_parameter", quantity="13")
    assert 'aria-invalid="true"' in invalid and 'value="13"' in invalid
    assert "235,000" not in invalid


def test_stale(lot):
    lot.update(
        freshness="stale",
        market_index={"unit_price_millimes": 2220, "calculated_at": lot["as_of"]},
    )
    html = render("detail", lot)
    assert "Indice ancien" in html and "2,220" in html


def test_errors():
    assert "Lot indisponible" in render("detail", None, error="lot_not_found")
    assert "Marché indisponible" in render(
        "market", None, error="catalogue_unavailable"
    )
    assert "Aucun lot trouvé" in render(
        "market", {"items": [], "total": 0, "page": 1, "size": 20}
    )
