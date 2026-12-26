"""Trusted server-side simulation. No public login or recovery endpoints."""

from collections import defaultdict
from secrets import token_urlsafe
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Response

RIGHTS = {
    "buyer": {"invoice", "feed", "buy"},
    "professional": {"invoice", "feed", "buy", "sell"},
}


class Registry:
    def __init__(self, clock):
        self.clock = clock
        self.history = defaultdict(list)
        self.sessions = {}
        self.frozen = set()
        self.verified = {}
        self.links = defaultdict(set)
        self.objects = {}
        self.audit = []

    def grant(self, user, account, profile, until):
        if profile not in RIGHTS or until.tzinfo is None or until <= self.clock():
            raise ValueError("Invalid mandate")
        self.history[user, account].append((self.clock(), profile, until))

    def revoke(self, user, account):
        now = self.clock()
        self.history[user, account].append((now, None, now))

    def login(self, user, account):
        key = user, account
        history = self.history.get(key)
        if user in self.frozen or not history or history[-1][2] <= self.clock():
            raise PermissionError
        token = token_urlsafe()
        self.sessions[token] = key, len(history)
        return token

    def authorized(self, token, action):
        if token not in self.sessions:
            return False
        key, version = self.sessions[token]
        history = self.history[key]
        start, profile, end = history[-1]
        return (
            key[0] not in self.frozen
            and version == len(history)
            and start <= self.clock() < end
            and action in RIGHTS.get(profile, ())
        )

    def account(self, token, action):
        if self.authorized(token, action):
            return self.sessions[token][0][1]
        raise PermissionError

    def freeze(self, user):
        self.frozen.add(user)
        for token, (key, _) in list(self.sessions.items()):
            if key[0] == user:
                del self.sessions[token]
        for case, owner in list(self.verified.items()):
            if owner == user:
                del self.verified[case]

    def recover(self, user, case):
        if user not in self.frozen or self.verified.get(case) != user:
            return False
        del self.verified[case]
        self.frozen.remove(user)
        return True

    def link(self, first, second):
        self.links[first].add(second)
        self.links[second].add(first)

    def purchase(self, token, seller):
        if not self.authorized(token, "buy") or not seller:
            return "denied"
        buyer = self.account(token, "buy")
        if buyer == seller:
            return "denied"
        seen, pending = {buyer}, [buyer]
        while pending:
            for other in self.links[pending.pop()] - seen:
                if other == seller:
                    return "review"
                seen.add(other)
                pending.append(other)
        return "allowed"


def private_api(registry):
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/{kind}/{object_id}")
    async def read(
        kind: str,
        object_id: str,
        response: Response,
        session: Annotated[str | None, Header()] = None,
    ):
        item = registry.objects.get((kind, object_id))
        allowed = (
            kind in ("invoice", "feed")
            and item is not None
            and registry.authorized(session, kind)
            and registry.account(session, kind) == item[0]
        )
        registry.audit.append(
            (
                registry.clock(),
                kind if kind in ("invoice", "feed") else "unknown",
                "allowed" if allowed else "denied",
            )
        )
        headers = {"Cache-Control": "no-store"}
        if not allowed:
            raise HTTPException(404, headers=headers)
        response.headers.update(headers)
        return item[1]

    return app
