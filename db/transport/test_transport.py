from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from threading import Barrier

import pytest

from db.transport import demo_grid

NOW = datetime(2026, 12, 26, tzinfo=UTC)
FUTURE = NOW + timedelta(hours=2)
PAIR = ("Korba", "La Marsa", "Standard")


@pytest.mark.parametrize(
    "kg, out, back",
    [
        (Decimal("0.001"), 18000, 12000),
        (100, 18000, 12000),
        (Decimal("100.01"), 24000, 18000),
        (200, 24000, 18000),
    ],
)
def test_trp01(kg, out, back):
    grid = demo_grid()
    fare = grid.quote(*PAIR, kg, NOW)
    assert (fare.version, fare.outbound, fare.inbound) == (3, out, back)
    assert grid.quote("La Marsa", "Korba", "Standard", kg, NOW).outbound == back
    assert grid.quote("Korba", "La Marsa", "Froid", kg, NOW).outbound == out + 5000


@pytest.mark.parametrize("kg", [0, -1, 201, True, 0.1, "10 L", Decimal("NaN"), None])
def test_weight(kg):
    with pytest.raises(ValueError):
        demo_grid().quote(*PAIR, kg, NOW)


@pytest.mark.parametrize(
    "defect", ["duplicate", "hole", "overlap", "reverse", "negative", "tail"]
)
def test_trp01_bad_grid(defect):
    grid = demo_grid()
    rows = list(grid.versions[-1].rows)
    if defect == "duplicate":
        rows.append(rows[0])
    elif defect == "reverse":
        rows = [r for r in rows if r.origin != "La Marsa"]
    elif defect == "negative":
        rows[0] = replace(rows[0], price=-1)
    elif defect == "tail":
        rows.pop()
    else:
        rows[1] = replace(rows[1], lower=99 if defect == "overlap" else 101)
    with pytest.raises(ValueError):
        grid.propose(rows, FUTURE, "maker", NOW)
    assert len(grid.versions) == 1


def test_trp02():
    grid = demo_grid()
    rows = list(grid.versions[-1].rows)
    rows[0] = replace(rows[0], price=19000)
    with pytest.raises(ValueError):
        grid.propose(rows, NOW, "maker", NOW)
    pending = grid.propose(rows, FUTURE, "maker", NOW)
    rows.clear()
    with pytest.raises(ValueError):
        grid.approve(pending, "maker", NOW)
    with pytest.raises(ValueError):
        grid.approve(pending, "checker", FUTURE)
    assert grid.quote(*PAIR, 100, FUTURE).version == 3
    grid.approve(pending, "checker", NOW)
    old = grid.quote(*PAIR, 100, FUTURE - timedelta(microseconds=1))
    new = grid.quote(*PAIR, 100, FUTURE)
    assert (old.version, old.outbound) == (3, 18000)
    assert (new.version, new.outbound, new.inbound) == (4, 19000, 12000)
    assert grid.versions[-1].approver == "checker"


def test_competing_approvals():
    grid = demo_grid()
    proposals = [
        grid.propose(grid.versions[-1].rows, FUTURE, "maker", NOW) for _ in range(2)
    ]
    barrier = Barrier(2)

    def publish(key):
        barrier.wait(timeout=5)
        try:
            grid.approve(key, "checker", NOW)
        except ValueError:
            return False
        return True

    with ThreadPoolExecutor(2) as pool:
        assert sum(pool.map(publish, proposals)) == 1
    assert [v.version for v in grid.versions] == [3, 4]
