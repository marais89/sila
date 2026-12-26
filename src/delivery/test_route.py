"""RET-01 — independent proof and settlement on a disposable PostgreSQL schema."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.delivery import Delivery, Event, install
from src.funding import balance, credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import accounts, reserve
from src.settlement import DemoPartner, Settlement

NOW = datetime(2026, 12, 26, tzinfo=UTC)


@pytest.fixture
def case():
    registry = Registry(lambda: NOW + timedelta(minutes=10))
    for name in ("buyer", "courier", "other"):
        registry.grant(name, name, "professional", NOW + timedelta(days=1))
    buyer = registry.login("buyer", "buyer")
    courier = registry.login("courier", "courier")
    with sandbox() as db:
        install(db)
        with db.begin() as c:
            c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1)")
        credit_demo(db, "buyer", 300000, "buy")
        credit_demo(db, "A", 15000, "guarantee")
        book = Book("buyer")
        lines = (offers()[0].line(100, demo_grid(), NOW),)
        proposal = book.propose(lines, None, NOW)
        plan = book.approve(proposal.id, "buyer", False, lines, NOW)
        eid = reserve(db, registry, buyer, "order", plan, NOW)
        service = Delivery(db, registry)
        service.assign(eid, "A", "courier", 2, 8)
        yield service, courier, eid, buyer


def events(*kinds):
    return [
        Event(str(n), kind, NOW + timedelta(minutes=n), "proof-" + str(n), 100, 5)
        for n, kind in enumerate(kinds)
    ]


def funds(s, eid):
    with s.db.begin() as c:
        return tuple(
            balance(c, k) for k in ("buyer", "A", "carrier", *accounts(eid, "A"))
        )


def test_ret01(case):
    s, token, eid, buyer = case
    batch = events("dispatch", "arrival", "refusal", "return")
    with pytest.raises(PermissionError):
        s.record(buyer, eid, "A", batch[0])
    s.sync(token, eid, "A", batch[:2])
    Settlement(s.db, s.registry, DemoPartner()).receive(buyer, eid, "A")
    assert s.sync(token, eid, "A", batch) == "isolated"
    assert s.sync(token, eid, "A", batch) == "isolated"
    assert funds(s, eid) == (285000, 0, 30000, 0, 0)
    with s.db.begin() as c:
        assert c.exec_driver_sql("SELECT qty FROM stock").scalar_one() == 100
        assert (
            c.exec_driver_sql("SELECT count(*) FROM delivery_event").scalar_one() == 4
        )
    s.registry.revoke("courier", "courier")
    with pytest.raises(PermissionError):
        s.sync(token, eid, "A", batch)


def test_absence(case):
    s, token, eid, _ = case
    batch = events("dispatch", "arrival", "absence", "absence", "return")
    s.sync(token, eid, "A", batch[:3])
    for event in [
        batch[-1],
        replace(batch[3], proof=""),
        replace(batch[3], at=batch[2].at),
    ]:
        with pytest.raises(ValueError):
            s.record(token, eid, "A", event)
    assert funds(s, eid) == (47000, 0, 0, 253000, 15000)
    assert s.sync(token, eid, "A", batch[3:]) == "isolated"


def test_cold_and_conflict(case):
    s, token, eid, _ = case
    batch = events("dispatch", "arrival", "refusal", "return")
    with pytest.raises(ValueError):
        s.record(token, eid, "A", replace(batch[0], at=NOW + timedelta(days=5)))
    s.record(token, eid, "A", batch[0])
    with pytest.raises(ValueError):
        s.record(token, eid, "A", replace(batch[0], proof="replaced"))
    assert s.record(token, eid, "A", replace(batch[1], temperature=9)) == "review"
    with pytest.raises(ValueError):
        s.record(token, eid, "A", batch[-1])
    assert funds(s, eid) == (47000, 0, 0, 253000, 15000)


def test_dispute_or_recall(case):
    s, token, eid, _ = case
    batch = events("dispatch", "arrival", "refusal", "return")
    s.sync(token, eid, "A", batch[:-1])
    for state in ("disputed", "recalled", "requested", "paid"):
        with s.db.begin() as c:
            c.exec_driver_sql("UPDATE hold SET state=%s", (state,))
        with pytest.raises(ValueError):
            s.record(token, eid, "A", batch[-1])
        assert funds(s, eid) == (47000, 0, 0, 253000, 15000)
