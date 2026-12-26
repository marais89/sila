from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from db.transport import demo_grid
from src.orders import Book, offers

T = datetime(2026, 12, 26, tzinfo=UTC)


def test_ord01():
    book = Book("buyer")
    line = offers()[0].line(100, demo_grid(), T)
    assert line.unit == 2350 and line.total == 253000
    plan = book.propose((line,), 2350, T)
    assert book.approve(plan.id, "buyer", False, (line,), T).approved
    with pytest.raises(ValueError):
        book.approve(plan.id, "other", False, (line,), T)
    with pytest.raises(ValueError):
        book.approve(plan.id, "buyer", False, (replace(line, version=2),), T)


def test_ord02():
    book = Book("buyer")
    line = offers()[0].line(100, demo_grid(), T)
    p = book.propose((line,), 2349, T)
    assert book.held == 252900
    book.cancel(p.id, "buyer")
    assert book.held == 0
    p = book.propose((line,), 2349, T)
    book.expire(T + timedelta(days=1))
    assert book.held == 0
    line = offers()[1].line(100, demo_grid(), T)
    p = book.propose((line,), 2375, T)
    assert book.held == 245000
    updated = replace(line, unit=2360, version=2)
    assert book.refresh((updated,), T).status == "quoted"
    assert book.held == 243500
    with pytest.raises(ValueError):
        book.approve(p.id, "buyer", False, (updated,), T)
