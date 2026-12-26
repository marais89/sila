"""Directional transport rates. Identities and clock come from the trusted service."""

import csv
from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from threading import RLock
from uuid import uuid4


@dataclass(frozen=True, slots=True)
class Rate:
    origin: str
    destination: str
    service: str
    lower: int
    upper: int
    price: int


@dataclass(frozen=True, slots=True)
class Edition:
    version: int
    rows: tuple[Rate, ...]
    effective: datetime
    author: str
    proposed: datetime
    approver: str | None = None
    approved: datetime | None = None


@dataclass(frozen=True, slots=True)
class Fare:
    version: int
    outbound: int
    inbound: int


def _instant(now):
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("Timezone required")
    return now.astimezone(UTC)


def _agent(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Agent required")
    return name.strip().casefold()


def validate(rows):
    groups = defaultdict(list)
    for r in rows:
        if not isinstance(r, Rate) or not all(
            isinstance(s, str) and s.strip() == s and s
            for s in (r.origin, r.destination, r.service)
        ):
            raise ValueError("Invalid route")
        if r.origin == r.destination or r.service not in ("Standard", "Froid"):
            raise ValueError("Invalid direction or service")
        if (
            any(type(n) is not int for n in (r.lower, r.upper, r.price))
            or r.price < 0
            or r.lower >= r.upper
        ):
            raise ValueError("Invalid tariff or bounds")
        groups[r.origin, r.destination, r.service].append((r.lower, r.upper))
    if not groups:
        raise ValueError("Empty tariff")
    for (origin, destination, service), bounds in groups.items():
        if (destination, origin, service) not in groups:
            raise ValueError("Missing return route")
        previous = 0
        for lower, upper in sorted(bounds):
            if lower != previous:
                raise ValueError("Gap or overlap")
            previous = upper
        if previous != 200:
            raise ValueError("Incomplete coverage")
    return frozenset(groups)


class Grid:
    """One immutable snapshot per approval, serialized for a single pilot process."""

    def __init__(self, base):
        self._coverage = validate(base.rows)
        if (
            not base.approved
            or _agent(base.author) == _agent(base.approver)
            or not base.proposed <= base.approved < base.effective
        ):
            raise ValueError("Invalid initial approval")
        self._versions = (replace(base, rows=tuple(base.rows)),)
        self._pending = {}
        self._lock = RLock()

    @property
    def versions(self):
        with self._lock:
            return self._versions

    def propose(self, rows, effective, author, now):
        rows = tuple(rows)
        if validate(rows) != self._coverage:
            raise ValueError("Coverage changed")
        effective, now = _instant(effective), _instant(now)
        with self._lock:
            last = self._versions[-1]
            if effective <= max(last.effective, now) or now < last.approved:
                raise ValueError("Invalid effective date")
            key = uuid4()
            self._pending[key] = Edition(
                last.version + 1, rows, effective, _agent(author), now
            )
            return key

    def approve(self, key, approver, now):
        approver, now = _agent(approver), _instant(now)
        with self._lock:
            draft = self._pending.get(key)
            if draft is None or draft.version != self._versions[-1].version + 1:
                raise ValueError("Unknown or stale proposal")
            if draft.author == approver or not draft.proposed <= now < draft.effective:
                raise ValueError("Independent approval required before activation")
            edition = replace(draft, approver=approver, approved=now)
            self._versions += (edition,)
            self._pending.clear()
            return edition

    def quote(self, origin, destination, service, kg, now):
        now = _instant(now)
        if (
            type(kg) not in (Decimal, int)
            or not Decimal(kg).is_finite()
            or not 0 < kg <= 200
        ):
            raise ValueError("Invalid billable kg")
        active = next((v for v in reversed(self.versions) if v.effective <= now), None)
        if active is None:
            raise ValueError("No effective tariff")

        def price(start, end):
            for r in active.rows:
                if (r.origin, r.destination, r.service) == (
                    start,
                    end,
                    service,
                ) and r.lower < kg <= r.upper:
                    return r.price
            raise ValueError("Missing route")

        return Fare(
            active.version, price(origin, destination), price(destination, origin)
        )


def demo_grid():
    rows = []
    with Path(__file__).with_name("grille-v3.csv").open(encoding="utf-8-sig") as file:
        reader = csv.reader(file, delimiter=";")
        next(reader)
        for start, end, service, lower, upper, amount in reader:
            millimes = Decimal(amount.replace(",", ".")) * 1000
            if int(millimes) != millimes:
                raise ValueError("Fractional millime")
            rows.append(
                Rate(start, end, service, int(lower), int(upper), int(millimes))
            )
    at = datetime(2000, 1, 1, tzinfo=UTC)
    return Grid(
        Edition(
            3,
            tuple(rows),
            datetime(2000, 1, 2, tzinfo=UTC),
            "demo-maker",
            at,
            "demo-checker",
            at,
        )
    )
