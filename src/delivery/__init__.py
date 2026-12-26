"""Indicative return breakdown on a server-owned line. No accounting effects."""

from dataclasses import dataclass

from src.orders import Line


@dataclass(frozen=True)
class ReturnBreakdown:
    buyer_cost: int
    seller_cost: int
    carrier: int
    refund: int


def ordinary_return(line: Line) -> ReturnBreakdown:
    if not isinstance(line, Line) or not line.lot:
        raise ValueError("Missing quote line")
    if any(
        type(n) is not int or n <= 0
        for n in (line.unit, line.qty, line.tariff, line.version)
    ):
        raise ValueError("Invalid quote line")
    if any(type(n) is not int or n < 0 for n in (line.outbound, line.inbound)):
        raise ValueError("Missing or invalid freight")
    freight = line.outbound + line.inbound
    share, remainder = divmod(freight, 2)
    if remainder or share > line.total:
        raise ValueError("Manual review required")
    return ReturnBreakdown(share, share, freight, line.total - share)
