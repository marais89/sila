from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from db.transactions import sandbox
from src.funding import Event, Funding, balance

T = datetime(2026, 12, 26, tzinfo=UTC)


def test_pay04():
    with sandbox() as db:
        source = object()
        f = Funding(db, source, lambda: T)
        f.expect("ref", "buyer", "card", 253000)
        e = Event("e", "op", "ref", "buyer", "card", 253000, T)
        assert f.receive(e, object()) == "untrusted"
        for n, bad in enumerate(
            [
                {"ref": ""},
                {"account": "B"},
                {"channel": "wire"},
                {"amount": 253001},
                {"amount": 253000.0},
                {"currency": "EUR"},
                {"at": T - timedelta(seconds=301)},
                {"at": T + timedelta(seconds=1)},
                {"status": "redirect"},
            ]
        ):
            assert f.receive(replace(e, id=str(n), **bad), source) == "review"
        with db.begin() as c:
            assert balance(c, "buyer") == 0
        with ThreadPoolExecutor(2) as pool:
            assert sorted(
                pool.map(lambda i: f.receive(replace(e, id=i), source), ["e", "again"])
            ) == ["credited", "duplicate"]
        assert f.receive(e, source) == "duplicate"
        assert f.receive(replace(e, amount=1), source) == "review"
        f.expect("second", "buyer", "wire", 1000)
        wire = Event(
            "wire", "other", "second", "buyer", "wire", 1000, T - timedelta(minutes=5)
        )
        assert (
            f.receive(replace(wire, id="conflict", operation="op"), source) == "review"
        )
        assert f.receive(wire, source) == "credited"
        with db.begin() as c:
            assert balance(c, "buyer") == 254000
            assert c.exec_driver_sql("select sum(delta) from ledger").scalar() == 0
            assert c.exec_driver_sql("select count(*) from execution").scalar() == 0
            assert (
                c.exec_driver_sql("select count(*) from funding_review").scalar() == 11
            )
