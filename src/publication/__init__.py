"""Private, in-memory drafts. Never feeds the public catalogue."""

import subprocess
import sys
from pathlib import Path
from secrets import token_urlsafe

from src.access import LotRequest, permitted

from .clean import chunk as chunk
from .clean import image as image

PRODUCTS = {501: ("kg", 10), 502: ("L", 5)}


class Drafts:
    def __init__(self, registry, sellers, checks):
        self.registry = registry
        self.sellers = sellers
        self.checks = checks
        self.audit = []
        self._drafts = {}

    def _owner(self, token, lot, unit):
        owner = self.registry.account(token, "sell")
        expected, step = PRODUCTS.get(lot.product_id, ("", 1))
        if (
            not expected
            or unit != expected
            or lot.quantity % step
            or self.checks.get(owner) != (True, True)
            or not permitted(self.sellers.get(owner), lot, self.registry.clock())
        ):
            raise PermissionError
        return owner

    def submit(self, token, lot, unit, mime, data):
        lot = LotRequest.model_validate(lot.model_dump())
        owner = self._owner(token, lot, unit)
        key = token_urlsafe()
        self._drafts[key] = (owner, lot, unit, None)
        self.audit.append((self.registry.clock(), key, 1, "quarantine"))
        if (
            mime != "image/png"
            or not isinstance(data, bytes)
            or not 0 < len(data) <= 1000000
        ):
            return key
        try:
            result = subprocess.run(
                [sys.executable, "-I", "-B", str(Path(__file__).with_name("clean.py"))],
                input=data,
                capture_output=True,
                timeout=4,
                check=True,
            )
            if result.stdout and self._owner(token, lot, unit) == owner:
                self._drafts[key] = (owner, lot, unit, result.stdout)
                self.audit.append((self.registry.clock(), key, 2, "private_preview"))
        except (OSError, subprocess.SubprocessError, PermissionError):
            pass
        return key

    def preview(self, token, key):
        if key in self._drafts:
            owner, lot, unit, media = self._drafts[key]
            try:
                if self._owner(token, lot, unit) == owner:
                    return media
            except PermissionError:
                pass
        return None
