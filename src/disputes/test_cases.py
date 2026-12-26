from datetime import UTC, datetime, timedelta

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.disputes import Disputes, install
from src.funding import credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import reserve
from src.settlement import DemoPartner, Settlement


def test_ret02_to_04():
    now = datetime(2026, 12, 26, tzinfo=UTC)
    reg = Registry(lambda: now)
    for a in ("buyer", "admin", "A", "B"):
        reg.grant(a, a, "professional", now + timedelta(days=1))
    buyer, admin, seller, other = [
        reg.login(a, a) for a in ("buyer", "admin", "A", "B")
    ]
    with sandbox() as db:
        install(db)
        with db.begin() as c:
            c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1)")
        credit_demo(db, "buyer", 300000, "one")
        credit_demo(db, "A", 15000, "two")
        book = Book("buyer")
        lines = (offers()[0].line(100, demo_grid(), now),)
        plan = book.approve(
            book.propose(lines, None, now).id, "buyer", False, lines, now
        )
        eid = reserve(db, reg, buyer, "order", plan, now)
        payments = Settlement(db, reg, DemoPartner())
        payments.receive(buyer, eid, "A")
        cases = Disputes(db, reg)
        case = cases.open(buyer, eid, "A", "absence")
        with pytest.raises(ValueError):
            payments.accept(buyer, eid, "A", 253000)
        with pytest.raises(PermissionError):
            cases.history(other, case)
        with pytest.raises(PermissionError):
            cases.decide(seller, case, "buyer", "delivery")
        assert cases.score_delta("A") == 0
        cases.decide(admin, case, "seller", "inspection")
        assert cases.score_delta("A") == -1
        cases.appeal(seller, case, "counterproof")
        cases.decide(admin, case, "none", "correction")
        assert cases.score_delta("A") == 0
        assert [x["proof"] for x in cases.history(buyer, case)] == [
            "absence",
            "inspection",
            "counterproof",
            "correction",
        ]
