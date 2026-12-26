"""Cross-role authorizations and end-to-end account actions on the disposable database."""

import asyncio
import re

import httpx

from web.accounts.app import app


def test_workspaces():
    async def run():
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1:8789"
            ) as client,
        ):

            async def visit(lang="fr"):
                page = await client.get("/?lang=" + lang)
                assert page.status_code == 200
                assert page.headers["cache-control"] == "no-store"
                return page.text

            async def act(kind, lot="A", value="", expected=303):
                page = await visit()
                csrf = re.search(r'name="csrf" value="([^"]+)"', page)[1]
                data = {"csrf": csrf, "kind": kind, "lot": lot, "value": value}
                result = await client.post("/action", data=data)
                assert result.status_code == expected, (kind, result.text)
                if expected == 303:
                    assert (await client.post("/action", data=data)).status_code == 409

            assert 'dir="rtl"' in await visit("ar")
            assert (
                await client.post("/action", data={"kind": "pay"})
            ).status_code == 403
            await act("decide", value="seller", expected=403)
            await act("receive", expected=409)
            await act("profile", value="courier")
            await act("dispatch")
            await act("arrival")
            await act("receive", expected=403)
            await act("profile", value="buyer")
            await act("receive")
            assert "494,000" in await visit()
            await act("message", value="Bonjour <b>!</b>")
            await act("profile", value="A")
            html = await visit()
            assert "Bonjour &lt;b&gt;!&lt;/b&gt;" in html
            assert 'data-lot="B"' not in html
            await act("message", "B", "refus", 403)
            await act("offer", value="2490")
            await act("profile", value="buyer")
            await act("dispute", value="Qualité à vérifier")
            await act("profile", value="admin")
            await act("decide", value="seller")
            await act("profile", value="A")
            await act("appeal", value="Preuve de départ")
            await act("profile", value="admin")
            await act("decide", value="none")
            await act("recall", "B", "confirm")
            await act("profile", value="buyer")
            assert "Rappel" in await visit()

    asyncio.run(run())
