from datetime import UTC, datetime

import pytest

from db.transport import demo_grid
from src.allocation import allocate
from src.orders import Book, offers


def test_ord03_to_05():
    t = datetime(2026, 12, 26, tzinfo=UTC)
    lines = allocate(offers(), 250, demo_grid(), t)
    assert [(l.lot, l.qty) for l in lines] == [("A", 200), ("B", 50)]
    book = Book("buyer")
    plan = book.propose(lines, None, t)
    assert plan.total == 621500 and not plan.approved and book.held == 0
    with pytest.raises(ValueError):
        book.approve(plan.id, "buyer", False, lines, t)
    assert book.approve(plan.id, "buyer", True, lines, t).approved
    for qty, cap in [(250, 2399), (251, None), (360, None)]:
        with pytest.raises(ValueError):
            allocate(offers(), qty, demo_grid(), t, cap)
    assert len(allocate(offers(), 150, demo_grid(), t)) == 1
