from dataclasses import replace
from datetime import timedelta

import pytest

from db.catalogue.pilot import NOW
from src.access import Seller, eligibility

VALID = Seller(True, True, True, NOW + timedelta(days=1), NOW + timedelta(days=1))


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({}, "eligible"),
        ({"professional": False}, "not_professional"),
        ({"active": False}, "suspended"),
        ({"sell": False}, "sale_not_authorized"),
        ({"mandate_until": NOW}, "expired_mandate"),
        ({"revoked": True}, "revoked_mandate"),
        ({"document_until": NOW}, "expired_document"),
        ({"document_until": None}, "missing_document"),
        ({"approved": False}, "not_approved"),
    ],
)
def test_seller(changes, expected):
    assert eligibility(replace(VALID, **changes), NOW) == expected
