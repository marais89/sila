"""Exercise the actual ASGI service against the same seeded PostgreSQL snapshot."""

import json
import asyncio
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta

import httpx

from db.catalogue import pilot
from src.access import LotRequest, Seller, eligibility, permitted
from src.catalogue import actor, create_app


class Client:
    def __init__(self, app):
        self.app = app

    async def request(self, method, url, **kwargs):
        async with self.app.router.lifespan_context(self.app), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=self.app), base_url="http://test"
        ) as client:
            return await client.request(method,url,**kwargs)

    def get(self,url,**kwargs):
        return asyncio.run(self.request("GET",url,**kwargs))

    def post(self,url,**kwargs):
        return asyncio.run(self.request("POST",url,**kwargs))


class Pilot:
    unknown_id = 999

    def __init__(self, now, rows):
        self.now = now
        self.rows = rows
        end = now + timedelta(days=1)
        self.valid = Seller(True, True, True, end, end)
        self.profiles = {
            "visitor": None,
            "individual": replace(self.valid, professional=False),
            "suspended": replace(self.valid, active=False),
            "expired_mandate": replace(self.valid, mandate_until=now),
            "buy_only": replace(self.valid, sell=False),
            "eligible": self.valid,
        }

    def client(self, profile):
        app = create_app(rows=self.rows, now=self.now)
        app.dependency_overrides[actor] = lambda: self.profiles[profile]
        return Client(app)

    def snapshot(self):
        return json.dumps(self.rows, sort_keys=True)

    def hidden_id(self, state):
        return pilot.HIDDEN_IDS[state]

    def validate_lot(self, body):
        return LotRequest.model_validate(body)

    def can_publish(self, profile, body):
        return permitted(self.profiles[profile], self.validate_lot(body), self.now)

    def eligibility(self, document_until, revoked):
        return eligibility(
            replace(self.valid, document_until=document_until, revoked=revoked),
            self.now,
        )


@contextmanager
def open_pilot(now, rows):
    yield Pilot(now, rows)
