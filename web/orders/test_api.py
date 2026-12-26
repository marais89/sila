import asyncio

import httpx

from web.orders.app import app


def test_full():
    async def run():
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:8788"
            ) as c,
        ):
            r = await c.post("/quote", json={"qty": 250})
            assert r.status_code == 200
            key = r.json()["id"]
            assert (
                await c.post("/confirm", json={"id": key, "split": False})
            ).status_code == 409
            data = {"id": key, "split": True}
            first = (await c.post("/confirm", json=data)).json()
            assert first["available"] == 378500
            assert (await c.post("/confirm", json=data)).json() == first
            await c.post("/reset", json={})
            p = (
                await c.post("/quote", json={"qty": 100, "limit": 2349, "lot": "A"})
            ).json()
            assert p["held"] == 252900
            assert (await c.post("/cancel", json={"id": p["id"]})).json()["held"] == 0
            p = (await c.post("/quote", json={"qty": 100, "lot": "B"})).json()
            await c.post("/tick", json={})
            assert (
                await c.post("/confirm", json={"id": p["id"], "split": False})
            ).status_code == 409
            assert (
                await c.get("/events?once=true", headers={"Last-Event-ID": "1"})
            ).text.count("data:") == 2
            await c.post("/reset", json={})
            pending = (
                await c.post("/quote", json={"qty": 100, "lot": "B", "limit": 2375})
            ).json()
            assert pending["held"] == 245000
            ready = (await c.post("/tick", json={})).json()
            assert ready["cursor"] == 5 and ready["held"] == 243500
            assert ready["id"] != pending["id"] and ready["status"] == "quoted"
            assert (await c.get("/state")).json() == ready
            assert (
                await c.post("/confirm", json={"id": pending["id"]})
            ).status_code == 409
            assert (await c.post("/confirm", json={"id": ready["id"]})).json()[
                "status"
            ] == "executed"

    asyncio.run(run())
