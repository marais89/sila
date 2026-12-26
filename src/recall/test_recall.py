from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from db.transactions import sandbox
from db.transport import demo_grid
from src.funding import move
from src.identity import Registry
from src.orders import Book, offers
from src.recall import Recall, install
from src.reserve import reserve


def test_cat03_ret05():
    now = datetime(2026, 12, 26, tzinfo=UTC)
    reg = Registry(lambda: now)
    users = ["buyer", "second", "admin", "other"]
    for a in users:
        reg.grant(a, a, "professional", now + timedelta(days=1))
    tokens = [reg.login(a, a) for a in users]
    with sandbox() as db:
        install(db)
        with db.begin() as c:
            c.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1)")
            for a in ["buyer", "second", "A"]:
                move(c, "seed" + a, "demo:source", a, 500000)
        for i, b in enumerate(users[:2]):
            book = Book(b)
            lines = (replace(offers()[0], version=i + 1).line(50, demo_grid(), now),)
            plan = book.approve(book.propose(lines, None, now).id, b, False, lines, now)
            reserve(db, reg, tokens[i], "order" + b, plan, now)
        service = Recall(db, reg)
        with pytest.raises(PermissionError):
            service.issue(tokens[0], "A", "trace")
        for _ in range(2):
            assert service.issue(tokens[2], "A", "trace") == 2
        assert [len(service.notices(t)) for t in tokens] == [1, 1, 2, 0]
        with db.begin() as c:
            assert c.exec_driver_sql("SELECT qty FROM stock").scalar() == 0
            assert (
                c.exec_driver_sql(
                    "SELECT count(*) FROM hold WHERE state='recalled'"
                ).scalar()
                == 2
            )
            with pytest.raises(Exception, match="isolated"):
                c.exec_driver_sql("UPDATE stock SET qty=100")
