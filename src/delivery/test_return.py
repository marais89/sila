from dataclasses import replace
from datetime import UTC, datetime

import pytest

from db.transport import demo_grid
from src.delivery import ordinary_return
from src.orders import offers


def test_ret01():
    line = offers()[0].line(100, demo_grid(), datetime(2026, 12, 26, tzinfo=UTC))
    result = ordinary_return(line)
    assert result.buyer_cost == result.seller_cost == 15000
    assert result.refund == 238000
    assert result.carrier == 30000
    assert result.refund + result.carrier == line.total + result.seller_cost


def test_odd_millime_is_paid_by_seller():
    line = offers()[0].line(100, demo_grid(), datetime(2026, 12, 26, tzinfo=UTC))
    result = ordinary_return(replace(line, inbound=12001))
    assert (result.buyer_cost, result.seller_cost) == (15000, 15001)
    assert result.refund == 238000 and result.carrier == 30001


@pytest.mark.parametrize(
    "change",
    [
        {"inbound": None},
        {"qty": False},
        {"unit": 0},
        {"outbound": -2},
        {"inbound": 999998},
        {"tariff": 0},
    ],
)
def test_review(change):
    line = offers()[0].line(100, demo_grid(), datetime(2026, 12, 26, tzinfo=UTC))
    with pytest.raises(ValueError):
        ordinary_return(replace(line, **change))
