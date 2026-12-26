"""Enumerate exact two-seller splits for the tomato pilot in server arrival order."""

from itertools import combinations


def allocate(offers, qty, grid, now, limit=None):
    if type(qty) is not int or qty <= 0 or qty % 10 or qty > 350:
        raise ValueError("invalid quantity")
    single = [o.line(qty, grid, now) for o in offers if o.stock >= qty]
    if single:
        return (min(single, key=lambda line: line.unit),)
    candidates = []
    for a, b in combinations(offers, 2):
        if a.lot == b.lot:
            continue
        for n in range(qty - 10, 0, -10):
            if n <= a.stock and qty - n <= b.stock:
                lines = (a.line(n, grid, now), b.line(qty - n, grid, now))
                if limit is None or all(l.unit <= limit for l in lines):
                    candidates.append(lines)
    if not candidates:
        raise ValueError("no complete plan")
    return min(candidates, key=lambda lines: sum(l.unit * l.qty for l in lines))
