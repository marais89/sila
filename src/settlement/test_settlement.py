"""PAY-02/03 using real disposable PostgreSQL transactions and fake identities."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.allocation import allocate
from src.funding import balance, credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import accounts, cancel, reserve
from src.settlement import DemoPartner, Settlement, install

NOW = datetime(2026, 12, 26, 12, tzinfo=UTC)


@pytest.fixture
def case(request):
    qty = getattr(request, "param", 100)
    clock = [NOW]
    registry = Registry(lambda: clock[0])
    registry.grant("alice", "buyer", "buyer", NOW + timedelta(days=1))
    registry.grant("bob", "B", "professional", NOW + timedelta(days=1))
    token = registry.login("alice", "buyer")
    other = registry.login("bob", "B")
    with sandbox() as db:
        install(db)
        with db.begin() as conn:
            conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        for name, amount in [
            ("buyer", 300000 if qty == 100 else 1000000),
            ("A", 15000 if qty == 100 else 21000),
            ("B", 8000),
        ]:
            credit_demo(db, name, amount, "seed-" + name)
        order = Book("buyer")
        lines = allocate(offers(), qty, demo_grid(), NOW)
        proposal = order.propose(lines, None, NOW)
        approved = order.approve(proposal.id, "buyer", True, lines, NOW)
        execution = reserve(db, registry, token, "demo", approved, NOW)
        partner = DemoPartner()
        yield Settlement(db, registry, partner), token, other, execution, partner, clock


def funds(service, execution, lot):
    with service.db.begin() as conn:
        return tuple(
            balance(conn, a)
            for a in ("buyer", lot, "carrier", *accounts(execution, lot))
        )


def test_pay02_private_receipt_without_release(case):
    s, token, other, eid, _, _ = case
    assert s.invoice(token, eid, "A") is None
    with pytest.raises(PermissionError):
        s.receive(other, eid, "A")
    with pytest.raises(ValueError):
        s.accept(token, eid, "A", 253000)
    first = s.receive(token, eid, "A")
    assert s.receive(token, eid, "A") == first == s.invoice(token, eid, "A")
    assert (first.goods, first.outbound, first.total) == (235000, 18000, 253000)
    with pytest.raises(ValueError):
        cancel(s.db, s.registry, token, eid, "A", NOW)
    with pytest.raises(PermissionError):
        s.invoice(other, eid, "A")
    with pytest.raises(ValueError):
        s.authorize(token, eid, "A", 253000)
    with pytest.raises(ValueError):
        s.accept(token, eid, "A", 252999)
    s.accept(token, eid, "A", 253000)
    s.registry.revoke("alice", "buyer")
    with pytest.raises(PermissionError):
        s.authorize(token, eid, "A", 253000)
    assert funds(s, eid, "A") == (47000, 0, 0, 253000, 15000)


def test_dispute_before_late_receipt(case):
    s, token, _, eid, partner, clock = case
    s.receive(token, eid, "A")
    s.accept(token, eid, "A", 253000)
    req = s.authorize(token, eid, "A", 253000)
    s.dispute(token, eid, "A")
    clock[0] += timedelta(days=2)
    partner.confirm(req)
    assert s.reconcile(req.id) == "disputed"
    assert funds(s, eid, "A") == (47000, 0, 0, 253000, 15000)


def test_pay03_late_and_concurrent_confirmation(case):
    s, token, _, eid, partner, clock = case
    s.receive(token, eid, "A")
    s.accept(token, eid, "A", 253000)
    with pytest.raises(ValueError):
        s.authorize(token, eid, "A", 252999)
    req = s.authorize(token, eid, "A", 253000)
    assert req == s.authorize(token, eid, "A", 253000)
    assert s.reconcile(req.id) == "pending"
    assert funds(s, eid, "A") == (47000, 0, 0, 253000, 15000)
    clock[0] += timedelta(days=2)
    partner.confirm(req)
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert list(pool.map(s.reconcile, [req.id, req.id])) == ["paid", "paid"]
    assert s.reconcile(req.id) == "paid"
    assert funds(s, eid, "A") == (47000, 250000, 18000, 0, 0)
    with s.db.begin() as conn:
        assert conn.exec_driver_sql(
            "SELECT state FROM settlement_event ORDER BY seq"
        ).scalars().all() == ["received", "compliant", "requested", "paid"]
        assert conn.exec_driver_sql("SELECT sum(delta) FROM ledger").scalar() == 0


@pytest.mark.parametrize("case", [250], indirect=True)
def test_dispute_isolates_only_its_line(case):
    s, token, _, eid, partner, _ = case
    for lot in ("A", "B"):
        s.receive(token, eid, lot)
    s.dispute(token, eid, "B")
    with pytest.raises(ValueError):
        s.accept(token, eid, "B", 127500)
    s.accept(token, eid, "A", 494000)
    req = s.authorize(token, eid, "A", 494000)
    partner.confirm(req)
    assert s.reconcile(req.id) == "paid"
    assert funds(s, eid, "B") == (378500, 0, 24000, 127500, 8000)


def test_inconsistent_confirmation_goes_to_review(case):
    s, token, _, eid, partner, _ = case
    s.receive(token, eid, "A")
    s.accept(token, eid, "A", 253000)
    req = s.authorize(token, eid, "A", 253000)
    partner.confirm(replace(req, goods=235001))
    assert s.reconcile(req.id) == "review"
    assert s.reconcile(req.id) == "review"
    assert funds(s, eid, "A") == (47000, 0, 0, 253000, 15000)
