"""ORD-06/07 against real, disposable PostgreSQL schemas."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest

from db.transactions import sandbox
from src.execution import execute

NOW = datetime(2026, 12, 26, tzinfo=UTC)


@dataclass(frozen=True)
class Line:
    lot: str = "A"
    qty: int = 150
    version: int = 1
    total: int = 376500


@dataclass(frozen=True)
class Plan:
    buyer: str = "buyer"
    id: str = "quote1"
    expires: datetime = NOW + timedelta(minutes=5)
    lines: tuple = (Line(),)
    approved: bool = True
    total: int = 376500


@pytest.fixture
def db():
    with sandbox() as instance:
        with instance.begin() as conn:
            conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',50,1)")
        yield instance


def race(db, commands):
    ready = Barrier(2, timeout=30)

    def run(command):
        key, plan = command
        ready.wait()
        try:
            return execute(db, plan.buyer, key, plan, NOW)
        except ValueError:
            return None

    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(run, commands))


def state(db):
    with db.begin() as conn:
        return conn.exec_driver_sql("""
            SELECT qty, version, (SELECT count(*) FROM execution),
            (SELECT count(*) FROM reservation), (SELECT count(*) FROM outbox)
            FROM stock WHERE lot_id='A'
        """).one()


def test_ord06(db):
    ids = race(db, [("one", Plan()), ("two", Plan(id="other", buyer="second"))])
    assert ids.count(None) == 1
    assert state(db) == (50, 2, 1, 1, 1)


def test_ord07(db):
    ids = race(db, [("one", Plan())] * 2)
    assert ids[0] and ids[0] == ids[1]
    assert execute(db, "buyer", "one", Plan(), Plan().expires) == ids[0]
    with pytest.raises(ValueError):
        execute(db, "buyer", "one", Plan(id="other"), NOW)
    with pytest.raises(ValueError):
        execute(db, "buyer", "one", Plan(lines=(Line(qty=100),)), NOW)
    assert state(db) == (50, 2, 1, 1, 1)


def test_atomic_split(db):
    a = Line(qty=200, total=494000)
    b = Line(lot="B", qty=50, total=127500)
    for bad in [replace(b, version=2), replace(b, qty=51), replace(b, lot="missing")]:
        with pytest.raises(ValueError):
            execute(db, "buyer", "key", Plan(lines=(bad, a), total=621500), NOW)
        assert state(db) == (200, 1, 0, 0, 0)
    execute(db, "buyer", "key", Plan(lines=(b, a), total=621500), NOW)
    assert state(db) == (0, 2, 1, 2, 1)


def test_invalid(db):
    for bad in [
        Plan(approved=False),
        Plan(buyer="other"),
        Plan(expires=NOW),
        Plan(total=1),
        Plan(lines=(Line(qty=-1),)),
        Plan(lines=(Line(),) * 2, total=753000),
    ]:
        with pytest.raises(ValueError):
            execute(db, "buyer", "key", bad, NOW)
    assert state(db) == (200, 1, 0, 0, 0)


def test_real_split_replay(db):
    from db.transport import demo_grid
    from src.allocation import allocate
    from src.orders import Book, offers

    book = Book("buyer")
    lines = allocate(offers(), 250, demo_grid(), NOW)
    proposal = book.propose(lines, None, NOW)
    approved = book.approve(proposal.id, "buyer", True, lines, NOW)
    assert approved.total == 621500
    ids = race(db, [("confirm", approved)] * 2)
    assert ids[0] and ids[0] == ids[1]
    book.commit(approved)
    assert state(db) == (0, 2, 1, 2, 1)
    with db.begin() as conn:
        assert (
            conn.exec_driver_sql("SELECT sum(amount) FROM reservation").scalar()
            == 621500
        )
