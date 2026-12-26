"""Private audit history for one comparable product segment."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


@dataclass(frozen=True)
class Sale:
    id: str
    group: str
    segment: str
    at: datetime
    price: int
    kg: int
    state: str = "final"


@dataclass(frozen=True)
class Revision:
    version: int
    at: datetime
    price: int | None
    included: tuple[Sale, ...]
    excluded: tuple[tuple[str, str], ...]


class Index:
    def __init__(self, segment, minimum_kg=100):
        self.segment = segment
        self.minimum_kg = minimum_kg
        self.history = ()

    def calculate(self, now, sales, *, correction=False):
        if now.tzinfo is None:
            raise ValueError("UTC required")
        now = now.astimezone(UTC)
        if self.history:
            elapsed = now - self.history[-1].at
            if elapsed < timedelta():
                raise ValueError("clock reversed")
            if not correction and elapsed < timedelta(minutes=5):
                return self.history[-1]
        seen = set()
        included = []
        excluded = []
        for sale in sales:
            if not sale.id or sale.id in seen:
                raise ValueError("invalid sale id")
            seen.add(sale.id)
            if sale.segment != self.segment:
                reason = "segment"
            elif not now - timedelta(days=1) < sale.at <= now:
                reason = "window"
            elif sale.state != "final":
                reason = sale.state
            elif not sale.group or any(
                type(n) is not int or n <= 0 for n in (sale.kg, sale.price)
            ):
                reason = "invalid"
            else:
                included.append(sale)
                continue
            excluded.append((sale.id, reason))
        kg = sum(s.kg for s in included)
        price = None
        if kg >= self.minimum_kg and len({s.group for s in included}) >= 3:
            price = (2 * sum(s.kg * s.price for s in included) + kg) // (2 * kg)
        result = Revision(
            len(self.history) + 1, now, price, tuple(included), tuple(excluded)
        )
        self.history += (result,)
        return result

    def live(self, now, accepted):
        if not self.history or type(accepted) is not int or accepted <= 0:
            return None
        last = self.history[-1]
        if (
            last.price is None
            or not last.at <= now <= last.at + timedelta(minutes=15)
            or abs(last.price - accepted) * 10 > accepted
        ):
            return None
        return last.price
