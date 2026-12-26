from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.allocation import allocate
from src.closing import close_day
from src.delivery import Delivery, Event, install
from src.funding import balance, credit_demo
from src.identity import Registry
from src.orders import Book, offers
from src.reserve import reserve
from src.settlement import DemoPartner, Settlement


@pytest.mark.parametrize("extra", [0, 1])
def test_fin01_fin02(tmp_path, extra):
    now = datetime(2026, 12, 24, 10, tzinfo=UTC)
    reg = Registry(lambda: now)
    for a in ("buyer", "courier"):
        reg.grant(a, a, "professional", now + timedelta(days=1))
    token = reg.login("buyer", "buyer")
    courier = reg.login("courier", "courier")
    with sandbox() as db:
        install(db)
        with db.begin() as c:
            c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        for a, n in [("buyer", 1000000), ("A", 21000), ("B", 8000 + extra)]:
            credit_demo(db, a, n, a)
        lines = allocate(offers(), 250, demo_grid(), now)
        lines = (lines[0], replace(lines[1], inbound=8500 + extra))
        book = Book("buyer")
        plan = book.approve(
            book.propose(lines, None, now).id, "buyer", True, lines, now
        )
        eid = reserve(db, reg, token, "order", plan, now)
        partner = DemoPartner()
        service = Settlement(db, reg, partner)
        service.receive(token, eid, "A")
        service.accept(token, eid, "A", 494000)
        partner.confirm(service.authorize(token, eid, "A", 494000))
        req = service.authorize(token, eid, "A", 494000)
        assert service.reconcile(req.id) == "paid"
        with pytest.raises(ValueError):
            close_day(db, now.date(), tmp_path)
        route = Delivery(db, reg)
        route.assign(eid, "B", "courier", 2, 8)
        route.sync(
            courier,
            eid,
            "B",
            [
                Event(k, k, now, k, 50, 5)
                for k in ("dispatch", "arrival", "refusal", "return")
            ],
        )
        with db.begin() as c:
            assert balance(c, "buyer") == 498000
        with pytest.raises(InterruptedError):
            close_day(db, now.date(), tmp_path, interrupt=True)
        path = close_day(db, now.date(), tmp_path)
        assert close_day(db, now.date(), tmp_path) == path
        assert len(list(tmp_path.glob("*.csv"))) == 1
        if extra:
            assert (
                path.read_text(encoding="utf-8-sig")
                .splitlines()[-1]
                .endswith(";119,500;502,000;8,001;470,000;40,001;0,000")
            )
            return
        reference = (
            Path(__file__).resolve().parents[3]
            / "05-recette"
            / "cloture-2026-12-24.csv"
        )
        assert (
            path.read_text(encoding="utf-8-sig").splitlines()
            == reference.read_text(encoding="utf-8-sig").splitlines()
        )
