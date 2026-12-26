import asyncio
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from src.identity import Registry, private_api

NOW = datetime(2026, 12, 26, tzinfo=UTC)


@pytest.fixture
def registry():
    r = Registry(lambda: NOW)
    r.grant("alice", "A", "professional", NOW + timedelta(days=1))
    r.grant("bob", "B", "buyer", NOW + timedelta(days=1))
    return r


@pytest.mark.parametrize("kind", ["invoice", "feed"])
def test_acc03(registry, kind):
    registry.objects[kind, "1"] = ("A", "private")
    token = registry.login("alice", "A")
    transport = httpx.ASGITransport(app=private_api(registry))

    def get(url, token):
        async def run():
            async with httpx.AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                return await client.get(url, headers={"session": token})

        return asyncio.run(run())

    path = f"/{kind}/1"
    assert get(path, token).json() == "private"
    other = registry.login("bob", "B")
    denied = get(path, other)
    assert denied.status_code == 404
    assert denied.content == get(f"/{kind}/2", other).content
    assert registry.audit[-1] == (NOW, kind, "denied")
    registry.revoke("alice", "A")
    assert get(path, token).status_code == 404
    assert len(registry.history["alice", "A"]) == 2


def test_acc04(registry):
    token = registry.login("bob", "B")
    assert not registry.authorized(token, "sell")
    assert registry.purchase(token, "B") == "denied"
    assert registry.purchase(token, "A") == "allowed"
    registry.link("A", "C")
    registry.link("B", "C")
    assert registry.purchase(token, "A") == "review"
    registry.clock = lambda: NOW + timedelta(days=1)
    assert registry.purchase(token, "D") == "denied"


def test_sec01(registry):
    first, second = [registry.login("alice", "A") for _ in range(2)]
    registry.freeze("alice")
    assert not registry.authorized(first, "sell")
    assert not registry.authorized(second, "buy")
    assert not registry.recover("alice", "unverified")
    with pytest.raises(PermissionError):
        registry.login("alice", "A")
    registry.verified["case"] = "alice"
    assert registry.recover("alice", "case")
    assert not registry.authorized(first, "sell")
    assert registry.authorized(registry.login("alice", "A"), "sell")
