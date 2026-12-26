"""Private eligibility decisions. The pilot has no publication command."""

from dataclasses import dataclass
from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


class LotRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    product_id: int = Field(strict=True, gt=0)
    lot_code: str = Field(min_length=1, max_length=64)
    origin: str = Field(min_length=1, max_length=100)
    quality: str = Field(min_length=1, max_length=40)
    quantity: int = Field(strict=True, gt=0)
    expires_at: AwareDatetime


@dataclass(frozen=True)
class Seller:
    professional: bool
    active: bool
    sell: bool
    mandate_until: datetime
    document_until: datetime | None
    revoked: bool = False
    approved: bool = True
    product_id: int = 501


def eligibility(seller: Seller, now: datetime) -> str:
    """Return a private reason. Equality with the expiration instant is invalid."""
    if not seller.professional:
        return "not_professional"
    if not seller.active:
        return "suspended"
    if seller.revoked:
        return "revoked_mandate"
    if not seller.sell:
        return "sale_not_authorized"
    if seller.mandate_until <= now:
        return "expired_mandate"
    if seller.document_until is None:
        return "missing_document"
    if seller.document_until <= now:
        return "expired_document"
    return "eligible" if seller.approved else "not_approved"


def permitted(seller: Seller | None, lot: LotRequest, now: datetime) -> bool:
    return bool(
        seller
        and seller.product_id == lot.product_id
        and lot.expires_at > now
        and eligibility(seller, now) == "eligible"
    )
