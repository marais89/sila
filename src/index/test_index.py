from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from src.index import Index, Sale

T = datetime(2026, 12, 26, 12, tzinfo=UTC)
S = [
    Sale(str(i), str(i), "tomato", T, p, q)
    for i, (p, q) in enumerate([(2300, 100), (2400, 200), (2500, 100)])
]


def test_prx03():
    idx = Index("tomato")
    v = idx.calculate(T, S)
    assert v.price == 2400
    assert idx.calculate(T, S) == v
    for bad in [
        {"group": "1"},
        {"segment": "oil"},
        {"state": "returned"},
        {"at": T - timedelta(days=1)},
        {"at": T + timedelta(seconds=1)},
    ]:
        assert (
            idx.calculate(T, [replace(S[0], **bad), *S[1:]], correction=True).price
            is None
        )
    assert idx.history[0] == v
    with pytest.raises(ValueError):
        idx.calculate(T, [*S, S[0]], correction=True)
    assert Index("tomato").calculate(T, [replace(s, kg=33) for s in S]).price is None
    assert (
        Index("tomato")
        .calculate(
            T, [replace(s, price=p) for s, p in zip(S, [2400, 2401, 2400], strict=True)]
        )
        .price
        == 2401
    )


def test_prx02():
    idx = Index("tomato")
    assert idx.live(T, 2400) is None
    idx.calculate(T, S)
    assert idx.live(T + timedelta(minutes=15), 2400) == 2400
    assert idx.live(T + timedelta(seconds=901), 2400) is None
    for p in (2160, 2640, 2159, 2641):
        idx.calculate(T, [replace(s, price=p) for s in S], correction=True)
        assert idx.live(T, 2400) == (p if abs(p - 2400) <= 240 else None)
