"""PAY-01 and PAY-05 on the PostgreSQL pilot."""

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
from src.reserve import accounts, cancel, install, reconcile, reserve

NOW = datetime(2026, 12, 26, tzinfo=UTC)


@pytest.fixture
def env():
    with sandbox() as db:
        install(db)
        with db.begin() as conn:
            conn.exec_driver_sql("INSERT INTO stock VALUES ('A',200,1),('B',150,1)")
        registry = Registry(lambda: NOW)
        registry.grant("user", "buyer", "buyer", NOW + timedelta(days=1))
        yield db, registry, registry.login("user", "buyer")


def plan(qty=100):
    lines = allocate(offers(), qty, demo_grid(), NOW)
    book = Book("buyer")
    p = book.propose(lines, None, NOW)
    return book.approve(p.id, "buyer", True, lines, NOW)


def status(db):
    with db.begin() as c:
        return (
            balance(c, "buyer"),
            balance(c, "A"),
            balance(c, "B"),
            c.exec_driver_sql("SELECT sum(qty) FROM stock").scalar(),
            c.exec_driver_sql("SELECT count(*) FROM execution").scalar(),
        )


def test_pay01_one_millime_short_with_full_guarantee(env):
    db = env[0]
    credit_demo(db, "buyer", 252999, "fund")
    credit_demo(db, "A", 15000, "seller")
    with pytest.raises(ValueError):
        reserve(*env, "req", plan(), NOW)
    assert status(db) == (252999, 15000, 0, 350, 0)


def test_pay01_and_05(env):
    db, registry, token = env
    p = plan()
    credit_demo(db, "buyer", 252999, "fund")
    credit_demo(db, "A", 14999, "seller")
    with pytest.raises(ValueError):
        reserve(*env, "req", p, NOW)
    assert status(db) == (252999, 14999, 0, 350, 0)
    credit_demo(db, "buyer", 1, "plus-one")
    with pytest.raises(ValueError):
        reserve(*env, "req", p, NOW)
    assert status(db) == (253000, 14999, 0, 350, 0)
    credit_demo(db, "A", 1, "guarantee")
    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(lambda _: reserve(*env, "req", p, NOW), range(2))
    assert a == b
    assert status(db) == (0, 0, 0, 250, 1)
    with db.begin() as c:
        assert [balance(c, k) for k in accounts(a, "A")] == [253000, 15000]
    with pytest.raises(ValueError):
        reserve(*env, "req", replace(p, id="another"), NOW)
    cancel(*env, a, "A", NOW)
    cancel(*env, a, "A", NOW)
    assert status(db) == (253000, 15000, 0, 350, 1)
    registry.revoke("user", "buyer")
    with pytest.raises(PermissionError):
        reserve(db, registry, token, "req", p, NOW)


def test_split_and_rollback(env):
    db = env[0]
    p = plan(250)
    credit_demo(db, "buyer", 621500, "purchase")
    credit_demo(db, "A", 21000, "ga")
    with pytest.raises(ValueError):
        reserve(*env, "req", p, NOW)
    assert status(db) == (621500, 21000, 0, 350, 0)
    credit_demo(db, "B", 8000, "gb")
    a, b = p.lines
    with pytest.raises(ValueError):
        reserve(*env, "req", replace(p, lines=(a, replace(b, version=2))), NOW)
    assert status(db) == (621500, 21000, 8000, 350, 0)
    eid = reserve(*env, "req", p, NOW)
    assert status(db) == (0, 0, 0, 100, 1)
    cancel(*env, eid, "B", NOW)
    assert status(db) == (127500, 0, 8000, 150, 1)


def test_timeout_and_compensation(env):
    db = env[0]
    p = plan()
    credit_demo(db, "buyer", 300000, "buy")
    credit_demo(db, "A", 15000, "ga")
    with pytest.raises(TimeoutError):
        reserve(*env, "req", p, NOW, timeout=True)
    for key in ["req", "new"]:
        with pytest.raises(ValueError):
            reserve(*env, key, p, NOW)
    with pytest.raises(ValueError):
        reconcile(db, "buyer", "req", "different", NOW, confirmed=True)
    assert reconcile(db, "buyer", "req", p.id, NOW, confirmed=True)
    assert not reconcile(db, "buyer", "req", p.id, NOW, confirmed=True)
    assert status(db) == (300000, 15000, 0, 350, 0)


def test_refuse_stale_odd_or_unauthorized(env):
    db, registry, _ = env
    p = plan()
    line = p.lines[0]
    credit_demo(db, "buyer", 300000, "buy")
    credit_demo(db, "A", 20000, "ga")
    for bad in [
        replace(p, approved=False),
        replace(p, expires=NOW),
        replace(p, lines=(replace(line, inbound=12001),)),
    ]:
        with pytest.raises(ValueError):
            reserve(*env, "req", bad, NOW)
    registry.link("buyer", "A")
    with pytest.raises(PermissionError):
        reserve(*env, "req", p, NOW)
    assert status(db) == (300000, 20000, 0, 350, 0)
