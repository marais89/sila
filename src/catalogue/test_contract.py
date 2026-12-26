import asyncio

import httpx
from sqlalchemy.exc import OperationalError

from src.catalogue import create_app, matching


def test_filter():
    lots = [
        {"name": "Tomate", "quality": "I"},
        {"name": "Tomate", "quality": "II"},
        {"name": "Huile", "quality": "I"},
    ]
    assert matching(lots, {"q": "TOMATE", "quality": "I"}) == lots[:1]


def test_catalogue_recovers_without_restart(monkeypatch):
    offline = True

    def snapshot(now):
        if offline:
            raise OperationalError("private_query", {}, RuntimeError("offline"))
        return []

    async def scenario():
        nonlocal offline
        app = create_app()
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client,
        ):
            for path in ("/", "/lots/101?lang=ar", "/v1/lots/101"):
                response = await client.get(path)
                assert response.status_code == 503
                assert "private_query" not in response.text
            offline = False
            response = await client.get("/v1/marche")
            assert response.status_code == 200
            assert response.json()["items"] == []

    monkeypatch.setattr("src.catalogue.snapshot", snapshot)
    asyncio.run(scenario())
