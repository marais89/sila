"""Server-owned quotes for a single synthetic buyer, amounts in millimes."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from uuid import uuid4

from src.pricing import quote


@dataclass(frozen=True)
class Line:
    lot: str
    qty: int
    version: int
    unit: int
    outbound: int
    inbound: int
    tariff: int

    @property
    def total(self):
        return self.qty * self.unit + self.outbound


@dataclass(frozen=True)
class Offer:
    lot: str
    stock: int
    version: int
    base: int
    origin: str
    floor: int
    tiers: tuple = ()

    def line(self, qty, grid, now):
        unit, _ = quote(
            qty,
            base_millimes=self.base,
            floor_millimes=self.floor,
            available=self.stock,
            step=10,
            tiers=self.tiers,
        )
        fare = grid.quote(self.origin, "La Marsa", "Standard", qty, now)
        return Line(
            self.lot, qty, self.version, unit, fare.outbound, fare.inbound, fare.version
        )


def offers():
    return (
        Offer("A", 200, 1, 2500, "Korba", 2350, ((50, 400), (100, 800))),
        Offer("B", 150, 1, 2400, "Mornag", 2250),
    )


@dataclass(frozen=True)
class Plan:
    id: str
    buyer: str
    lines: tuple[Line, ...]
    limit: int | None
    expires: datetime
    status: str
    approved: bool = False

    @property
    def total(self):
        return sum(line.total for line in self.lines)


class Book:
    def __init__(self, buyer):
        self.buyer = buyer
        self.current = None
        self.held = 0

    def propose(self, lines, limit, now):
        if not lines or (limit is not None and (type(limit) is not int or limit <= 0)):
            raise ValueError("invalid quote")
        waiting = limit is not None and any(l.unit > limit for l in lines)
        if waiting and len(lines) > 1:
            raise ValueError("line over limit")
        if self.current and self.current.status == "waiting":
            raise ValueError("cancel first")
        self.held = sum(l.qty * limit + l.outbound for l in lines) if waiting else 0
        self.current = Plan(
            uuid4().hex,
            self.buyer,
            tuple(lines),
            limit,
            now + (timedelta(days=1) if waiting else timedelta(minutes=5)),
            "waiting" if waiting else "quoted",
        )
        return self.current

    def expire(self, now):
        p = self.current
        if p and p.status in ("waiting", "quoted") and now >= p.expires:
            self.held = 0
            self.current = replace(p, status="expired")
        return self.current

    def refresh(self, lines, now):
        p = self.expire(now)
        if not p or p.status not in ("waiting", "quoted") or p.lines == lines:
            return p
        if (
            p.status == "waiting"
            and len(lines) == 1
            and (lines[0].lot, lines[0].qty, lines[0].outbound)
            == (p.lines[0].lot, p.lines[0].qty, p.lines[0].outbound)
        ):
            if lines[0].unit > p.limit:
                return p
            self.held = lines[0].total
            self.current = replace(
                p,
                id=uuid4().hex,
                lines=lines,
                status="quoted",
                expires=min(p.expires, now + timedelta(minutes=5)),
            )
        else:
            self.held = 0
            self.current = replace(p, status="changed")
        return self.current

    def _check(self, key, buyer):
        if not self.current or self.current.id != key or buyer != self.buyer:
            raise ValueError("unknown plan")

    def cancel(self, key, buyer):
        self._check(key, buyer)
        if self.current.status not in ("waiting", "quoted"):
            raise ValueError("inactive")
        self.held = 0
        self.current = replace(self.current, status="cancelled")
        return self.current

    def approve(self, key, buyer, split, lines, now):
        self._check(key, buyer)
        p = self.refresh(lines, now)
        if (
            p.id != key
            or p.status != "quoted"
            or (len(p.lines) > 1 and split is not True)
        ):
            raise ValueError("confirmation required")
        return replace(p, approved=True)

    def commit(self, approved):
        if not approved.approved or replace(approved, approved=False) != self.current:
            raise ValueError("invalid approval")
        self.held = approved.total
        self.current = replace(approved, status="executed")
        return self.current
