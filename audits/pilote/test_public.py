"""Defensive checks against the local synthetic pilot, without network requests."""

import asyncio
import json
import logging
from pathlib import Path

import httpx
import pytest

from .checks import assert_clean, assert_public_item, assert_response


@pytest.mark.parametrize(
    "value",
    [
        "plancher=123",
        '{"floor_millimes": 100}',
        '<main data-compte-id="7">',
        "detail_chiffre=fictif",
        "traceback (most recent call last)",
        "postgresql+psycopg://local",
    ],
)
def test_private_markers_are_rejected(value):
    with pytest.raises(AssertionError):
        assert_clean(value)


def test_public_projection_is_closed():
    fixture = Path("docs/architecture/pilote.md").read_text(encoding="utf-8-sig")
    item = json.loads(fixture.split("```json", 1)[1].split("```", 1)[0])
    assert_public_item(item)
    with pytest.raises(AssertionError):
        assert_public_item({**item, "unlisted_property": 1})
    with pytest.raises(AssertionError):
        assert_public_item({**item, "origin": {"unlisted_property": 1}})


def test_catalogue_projection_and_logs(caplog):
    from src.catalogue import create_app

    async def run():
        app = create_app()
        async with (
            app.router.lifespan_context(app),
            httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test"
            ) as client,
        ):
            for language in ("fr", "ar"):
                client.headers["Accept-Language"] = language
                for path in ("/", "/lots/101", "/lots/103"):
                    response = await client.get(path)
                    assert_response(response, 200, language, html=True)
                fragment = await client.get(
                    "/",
                    params={"lang": language},
                    headers={
                        "HX-Request": "true",
                        "Accept-Language": "ar" if language == "fr" else "fr",
                    },
                )
                assert_response(fragment, 200, language, html=True)
                market = await client.get("/v1/marche")
                assert_response(market, 200, language)
                listing = market.json()
                assert set(listing) == {"page", "size", "items", "total"}
                assert listing["total"] == 4
                assert [item["id"] for item in listing["items"]] == [101, 102, 103, 104]
                for item in listing["items"]:
                    assert_public_item(item)
                    detail = await client.get(f"/v1/lots/{item['id']}")
                    assert_response(detail, 200, language)
                    assert_public_item(detail.json())
                contract = Path("docs/contrats/pilote.md").read_text(
                    encoding="utf-8-sig"
                )
                payload = json.loads(contract.split("```json", 1)[1].split("```", 1)[0])
                refusal = await client.post("/v1/lots", json=payload)
                assert_response(refusal, 403, language)
                assert refusal.json() == {"code": "publication_forbidden"}
                assert (await client.get("/v1/marche")).json() == listing
                invalid = await client.get("/v1/lots/101?quantity=13")
                assert_response(invalid, 422, language)
                assert invalid.json() == {
                    "code": "invalid_parameter",
                    "field": "quantity",
                }
                for lot in (201, 202, 203, 204, 205, 206, 999):
                    hidden = await client.get(f"/v1/lots/{lot}?quantity=13")
                    assert_response(hidden, 404, language)
                    assert hidden.json() == {"code": "lot_not_found"}
                    page = await client.get(f"/lots/{lot}")
                    assert_response(page, 404, language, html=True)
                # Ordinary punctuation in a user search must remain literal text.
                value = 'Huile & légumes "A" < B'
                search = await client.get("/", params={"q": value})
                assert_response(search, 200, language, html=True)
                assert value not in search.text

    with caplog.at_level(logging.INFO):
        asyncio.run(run())
    for record in caplog.records:
        assert_clean(record.getMessage())
        assert "TEST-ACC-02" not in record.getMessage()
