from datetime import UTC, datetime, timedelta

import pytest

from src.access import LotRequest, Seller
from src.identity import Registry
from src.publication import Drafts, chunk, image

NOW = datetime(2026, 12, 26, tzinfo=UTC)
END = NOW + timedelta(hours=1)


@pytest.fixture
def store():
    registry = Registry(lambda: NOW)
    registry.grant("alice", "A", "professional", END)
    seller = Seller(True, True, True, END, END)
    return Drafts(registry, {"A": seller}, {"A": (True, True)}), registry.login(
        "alice", "A"
    )


def submit(store, data, unit="kg"):
    drafts, token = store
    lot = LotRequest(
        product_id=501,
        lot_code="T",
        origin="Korba",
        quality="I",
        quantity=10,
        expires_at=END,
    )
    return drafts.submit(token, lot, unit, "image/png", data)


@pytest.mark.parametrize("data", [b"invalid", b"<svg/>", b"x" * 1000001])
def test_cat02(store, data):
    drafts, token = store
    key = submit(store, data)
    assert drafts.preview(token, key) is None
    assert drafts.audit[-1][-1] == "quarantine"


def test_clean_private_preview(store):
    drafts, token = store
    raw = image(1, 1, b"\0abc")
    data = raw[:-12] + chunk(b"tEXt", b"key\0private") + raw[-12:]
    key = submit(store, data)
    assert drafts.preview(token, key) == raw
    drafts.registry.revoke("alice", "A")
    assert drafts.preview(token, key) is None


def test_invalid_unit(store):
    with pytest.raises(PermissionError):
        submit(store, b"invalid", "L")


def test_oil_private_preview(store):
    drafts, token = store
    lot = LotRequest(
        product_id=502,
        lot_code="O",
        origin="Korba",
        quality="Extra",
        quantity=5,
        expires_at=END,
    )
    raw = image(1, 1, b"\0abc")
    for owner in ("A", "B"):
        drafts.sellers[owner] = Seller(True, True, True, END, END, product_id=502)
        drafts.checks[owner] = (True, True)
    drafts.registry.grant("bob", "B", "professional", END)
    other = drafts.registry.login("bob", "B")
    key = drafts.submit(token, lot, "L", "image/png", raw)
    assert drafts.preview(token, key) == raw
    assert drafts.preview(other, key) is None
    drafts.checks["A"] = (True, False)
    assert drafts.preview(token, key) is None
