"""Projection, response and logging rules for the local catalogue."""

import re
from html import unescape
from urllib.parse import unquote

PUBLIC = frozenset(
    [
        "id",
        "family",
        "name",
        "quality",
        "packaging",
        "origin",
        "unit",
        "step",
        "available",
        "quantity",
        "unit_price_millimes",
        "subtotal_millimes",
        "as_of",
        "market_index",
        "freshness",
    ]
)
PRIVATE = re.compile(
    r"(?<![a-z0-9])(?:plancher|floor_millimes|floor_price|detail_chiffre|"
    r"contenu_chiffre|preuve_ref|poids_brut_g|object_ref|objet_ref|"
    r"compte_id|account_id|acteur_id|actor_id|vendeur_id|seller_id|"
    r"stock_initial|autorisation_id|depart_id|order_id|private_address|"
    r"fichier_prive|quarantaine|solde|balance_millimes|test_credential|"
    r"pgpassfile|traceback \(most recent call last\))"
    r"(?![a-z0-9])|postgresql(?:\+psycopg)?://",
    re.IGNORECASE,
)


def assert_clean(value):
    normalized = unescape(unquote(value)).replace("-", "_")
    if PRIVATE.search(normalized):
        raise AssertionError("Private field or internal diagnostic in public output")


def assert_public_item(item):
    assert set(item) == PUBLIC
    for key in PUBLIC - {"market_index"}:
        assert type(item[key]) in (str, int)
    if item["market_index"] is not None:
        index = item["market_index"]
        assert set(index) == {"calculated_at", "unit_price_millimes"}
        assert type(index["unit_price_millimes"]) is int
        assert isinstance(index["calculated_at"], str)


def assert_response(response, status, language, *, html=False):
    assert response.status_code == status
    assert_clean(response.text)
    headers = response.headers
    assert_clean(str(headers))
    assert "no-store" in headers["cache-control"].lower().split(", ")
    assert headers["content-language"] == language
    assert "accept-language" in headers["vary"].lower()
    assert "set-cookie" not in headers
    assert headers["x-content-type-options"].lower() == "nosniff"
    assert headers["content-type"].startswith(
        "text/html" if html else "application/json"
    )
    if html:
        csp = headers["content-security-policy"].lower()
        policies = {
            parts[0]: set(parts[1:])
            for part in csp.split(";")
            if (parts := part.split())
        }
        assert policies["default-src"] in ({"'self'"}, {"'none'"})
        assert policies["frame-ancestors"] == {"'none'"}
        assert policies.get("script-src", policies["default-src"]) <= {
            "'self'",
            "'none'",
        }
        assert "'unsafe-eval'" not in csp
