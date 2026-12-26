"""Executable contracts for the first four Sila pilot references."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 25, 9, tzinfo=UTC)
OFFER_A = {
    "base_millimes": 2500,
    "floor_millimes": 2350,
    "available": 200,
    "step": 10,
    "tiers": ((50, 400), (100, 800)),
}
PRICES = [
    (40, 2500, 100000),
    (50, 2400, 120000),
    (60, 2400, 144000),
    (90, 2400, 216000),
    (100, 2350, 235000),
    (110, 2350, 258500),
    (200, 2350, 470000),
]


def example(section):
    source = (ROOT / "docs" / section / "pilote.md").read_text(encoding="utf-8-sig")
    return json.loads(source.split("```json", 1)[1].split("```", 1)[0])


@pytest.fixture(scope="module")
def seeded_rows():
    from src.catalogue.store import snapshot

    return snapshot(NOW)


@pytest.fixture
def pilot(seeded_rows):
    from copy import deepcopy

    from sila_pilot_adapter import open_pilot

    with open_pilot(now=NOW, rows=deepcopy(seeded_rows)) as service:
        before = service.snapshot()
        yield service
        assert service.snapshot() == before, (
            "Lots, offres, stocks, soldes ou événements modifiés"
        )


def test_ACC_01_public(pilot):
    client = pilot.client("visitor")
    response = client.get("/v1/marche?q=tomate&family=vegetables&quality=I&unit=kg")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2
    assert [(x["id"], x["quantity"]) for x in data["items"]] == [(101, 10), (102, 10)]
    expected = example("architecture")
    for item in data["items"]:
        assert set(item) == set(expected)
    detail = client.get("/v1/lots/101?quantity=100")
    assert detail.status_code == 200
    assert detail.json() == expected
    oil = client.get("/v1/lots/103")
    assert oil.status_code == 200
    result = oil.json()
    assert set(result) == set(expected)
    assert result["quality"] == "virgin"
    assert result["packaging"] == "Bidon de 5 L"
    assert (
        result["unit"],
        result["quantity"],
        result["unit_price_millimes"],
        result["subtotal_millimes"],
    ) == ("L", 5, 12000, 60000)


@pytest.mark.parametrize(
    "state", ["draft", "suspended", "recalled", "empty", "expired", "document_expired"]
)
def test_ACC_01_private(pilot, state):
    client = pilot.client("visitor")
    hidden = pilot.hidden_id(state)
    for _ in range(2):
        listing = client.get("/v1/marche?size=50")
        assert listing.status_code == 200
        assert "no-store" in listing.headers["cache-control"]
        page = listing.json()
        ids = [row["id"] for row in page["items"]]
        assert page["total"] == len(ids) == 4
        assert hidden not in ids
        for lot in (hidden, pilot.unknown_id):
            response = client.get(f"/v1/lots/{lot}?quantity=13")
            assert response.status_code == 404
            assert response.json() == {"code": "lot_not_found"}
            assert "no-store" in response.headers["cache-control"]


@pytest.mark.parametrize(
    "profile", ["individual", "suspended", "expired_mandate", "buy_only"]
)
def test_ACC_02_forbidden(pilot, profile):
    payload = example("contrats")
    pilot.validate_lot(payload)
    assert pilot.can_publish(profile, payload) is False
    response = pilot.client(profile).post("/v1/lots", json=payload)
    assert response.status_code == 403
    assert response.json() == {"code": "publication_forbidden"}


@pytest.mark.parametrize(
    ("expiry", "expected"),
    [
        (None, "missing_document"),
        (-1, "expired_document"),
        (0, "expired_document"),
        (1, "eligible"),
    ],
)
def test_CAT_01_documents(pilot, expiry, expected):
    until = None if expiry is None else NOW + timedelta(days=expiry)
    assert pilot.eligibility(document_until=until, revoked=False) == expected


def test_CAT_01_revocation(pilot):
    until = NOW + timedelta(days=1)
    assert pilot.eligibility(document_until=until, revoked=False) == "eligible"
    assert pilot.eligibility(document_until=until, revoked=True) == "revoked_mandate"


@pytest.mark.parametrize(("kg", "unit", "total"), PRICES)
def test_PRX_01_domain(kg, unit, total):
    from src.pricing import quote

    assert quote(kg, **OFFER_A) == (unit, total)


@pytest.mark.parametrize("kg", [0, 13, 210])
def test_PRX_01_domain_invalid(kg):
    from src.pricing import InvalidQuantity, quote

    with pytest.raises(InvalidQuantity):
        quote(kg, **OFFER_A)


@pytest.mark.parametrize(("kg", "unit", "total"), PRICES)
def test_PRX_01_http(pilot, kg, unit, total):
    response = pilot.client("visitor").get(f"/v1/lots/101?quantity={kg}")
    assert response.status_code == 200
    result = response.json()
    assert (result["unit_price_millimes"], result["subtotal_millimes"]) == (unit, total)


@pytest.mark.parametrize("kg", [0, 13, 210])
def test_PRX_01_invalid(pilot, kg):
    response = pilot.client("visitor").get(f"/v1/lots/101?quantity={kg}")
    assert response.status_code == 422
    assert response.json() == {"code": "invalid_parameter", "field": "quantity"}


def test_reference_consistency():
    """Check reference data only. This is not a functional pass."""
    public = example("architecture")
    request = example("contrats")
    assert request["product_id"] == 501
    assert "actor_id" not in request
    assert (
        public["quantity"],
        public["unit_price_millimes"],
        public["subtotal_millimes"],
    ) in PRICES
    assert all(kg * unit == total for kg, unit, total in PRICES)


def test_ACC_02_eligible_but_disabled(pilot):
    body = example("contrats")
    assert pilot.can_publish("eligible", body)
    client = pilot.client("eligible")
    denied = client.post("/v1/lots",json=body)
    assert denied.status_code == 403
    assert denied.json()=={"code":"publication_disabled"}
    assert client.post("/v1/lots", json={**body,"actor_id":1}).status_code==422


def test_ACC_01_pagination_and_locale(pilot):
    client = pilot.client("visitor")
    page = client.get("/v1/marche?size=1&page=2&quality=I",headers={"Accept-Language":"ar"})
    assert page.headers["content-language"]=="ar"
    assert page.json()["total"]==2
    assert page.json()["items"][0]["name"]=="طماطم مستديرة"
    assert page.json()["items"][0]["id"]==102
    for query in ("size=51","page=0","page=x"):
        assert client.get("/v1/marche?"+query).status_code==422


def test_market_unavailable(monkeypatch):
    from sqlalchemy.exc import OperationalError
    from src.catalogue import create_app
    from sila_pilot_adapter import Client
    def offline(now):
        raise OperationalError("read",{},RuntimeError("test"))
    monkeypatch.setattr("src.catalogue.snapshot",offline)
    response=Client(create_app()).get("/v1/marche")
    assert response.status_code==503
    assert response.json()=={"code":"catalogue_unavailable"}
