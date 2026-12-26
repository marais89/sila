"""DOC-01. Use the actual simulated receipt, private grants and PostgreSQL."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.allocation import allocate
from src.documents import Vault, _protect, install
from src.funding import credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import reserve
from src.settlement import DemoPartner, Settlement


def test_protection():
    key = Vault.new_key()
    ciphertext = _protect(b"private", key)
    assert b"private" not in ciphertext
    assert _protect(ciphertext, key, decrypt=True) == b"private"
    with pytest.raises(ValueError):
        _protect(ciphertext, Vault.new_key(), decrypt=True)


def test_doc01():
    now = datetime(2026, 12, 26, tzinfo=UTC)
    registry = Registry(lambda: now)
    for account in ("buyer", "A", "B"):
        registry.grant(
            account,
            account,
            "buyer" if account == "buyer" else "professional",
            now + timedelta(days=1),
        )
    buyer, a, b = (registry.login(i, i) for i in ("buyer", "A", "B"))
    with sandbox() as db:
        install(db)
        with db.begin() as conn:
            conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        credit_demo(db, "buyer", 300000, "buyer")
        credit_demo(db, "A", 15000, "seller")
        book = Book("buyer")
        lines = allocate(offers(), 100, demo_grid(), now)
        proposal = book.propose(lines, None, now)
        plan = book.approve(proposal.id, "buyer", False, lines, now)
        eid = reserve(db, registry, buyer, "order", plan, now)
        v = Vault(db, registry, Vault.new_key())
        with pytest.raises(ValueError):
            v.deliver(buyer, eid, "A")
        Settlement(db, registry, DemoPartner()).receive(buyer, eid, "A")
        with ThreadPoolExecutor(2) as pool:
            first, second = pool.map(lambda _: v.deliver(buyer, eid, "A"), range(2))
        assert first == second
        assert len(v.thread(buyer, eid, "A")) == 1
        assert v.thread(a, eid, "A") == []
        assert json.loads(v.read(buyer, first))["total"] == 253000
        for outsider in (a, b):
            with pytest.raises(PermissionError):
                v.read(outsider, first)
        with pytest.raises(PermissionError):
            v.thread(b, eid, "A")
        msg = v.send(a, eid, "A", "m1", "message", "bonjour")
        assert v.read(buyer, msg) == b"bonjour"
        assert v.send(a, eid, "A", "m1", "message", "bonjour") == msg
        with pytest.raises(ValueError):
            v.send(a, eid, "A", "m1", "message", "altered")
        with pytest.raises(PermissionError):
            v.send(b, eid, "A", "m2", "proof", b"denied")
        first_proof = v.send(buyer, eid, "A", "p1", "proof", b"private")
        second_proof = v.send(buyer, eid, "A", "p2", "proof", b"revision")
        assert v.read(a, first_proof) == b"private"
        assert v.read(a, second_proof) == b"revision"
        assert [
            x["version"] for x in v.thread(a, eid, "A") if x["kind"] == "proof"
        ] == [1, 2]
        registry.revoke("A", "A")
        with pytest.raises(PermissionError):
            v.read(a, first_proof)
