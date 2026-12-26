"""Read-only Sila pilot, with frozen synthetic data and closed public representations."""

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from pydantic import BaseModel, ConfigDict
from sqlalchemy.exc import OperationalError

from db.catalogue.pilot import NOW
from src.access import LotRequest, Seller, permitted
from src.pricing import InvalidQuantity, quote

from .store import snapshot

WEB = Path(__file__).resolve().parents[2] / "web/catalogue"
templates = Environment(
    loader=FileSystemLoader(WEB), autoescape=True, undefined=StrictUndefined
)
templates.filters["tunis_time"] = lambda value: (
    datetime.fromisoformat(value)
    .astimezone(ZoneInfo("Africa/Tunis"))
    .strftime("%d/%m/%Y %H:%M")
)


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: int
    family: str
    name: str
    quality: str
    origin: str
    packaging: str
    unit: str
    step: int
    available: int
    quantity: int
    unit_price_millimes: int
    subtotal_millimes: int
    as_of: str
    market_index: None = None
    freshness: str = "insufficient_data"


class Page(BaseModel):
    items: list[Item]
    total: int
    page: int
    size: int


def matching(items, filters):
    q = filters.get("q", "").casefold().strip()
    return [
        item
        for item in items
        if q in item["name"].casefold()
        and all(
            not filters.get(k) or filters[k] == item[k]
            for k in ("family", "quality", "unit")
        )
    ]


def actor():
    """Public pilot has no login. Test identities are injected only in process."""
    return


def present(row, lang, quantity, now):
    amount = row["step"] if quantity is None else quantity
    price, total = quote(
        amount,
        base_millimes=row["base"],
        floor_millimes=row["plancher"],
        available=row["available"],
        step=row["step"],
        tiers=tuple(map(tuple, row["tiers"])),
    )
    return Item(
        id=row["id"],
        family=row["family"],
        name=row["nom_" + lang],
        packaging=row["emballage_" + lang],
        quality=row["quality"],
        origin=row["origin"],
        unit=row["unit"],
        step=row["step"],
        available=row["available"],
        quantity=amount,
        unit_price_millimes=price,
        subtotal_millimes=total,
        as_of=now.isoformat().replace("+00:00", "Z"),
    ).model_dump()


def positive(value):
    if (
        not value.isascii()
        or not value.isdecimal()
        or len(value) > 12
        or int(value) < 1
    ):
        raise ValueError
    return int(value)


def create_app(*, rows=None, now=NOW):
    async def load_rows(app):
        async with app.state.load_lock:
            if app.state.rows is None:
                try:
                    app.state.rows = await asyncio.to_thread(snapshot, now)
                except OperationalError:
                    return False
            return True

    @asynccontextmanager
    async def lifespan(app):
        app.state.load_lock = asyncio.Lock()
        app.state.rows = rows
        await load_rows(app)
        yield

    app = FastAPI(
        title="Sila · Pilote", lifespan=lifespan, docs_url=None, redoc_url=None
    )
    app.mount("/static", StaticFiles(directory=WEB / "static"), name="static")

    @app.middleware("http")
    async def headers(request, call_next):
        pref = request.headers.get("accept-language", "fr").lower().split(",")[0]
        lang = "ar" if pref.startswith("ar") else "fr"
        requested = request.query_params.get("lang")
        if not request.url.path.startswith("/v1/") and requested in ("fr", "ar"):
            lang = requested
        request.state.lang = lang
        response = await call_next(request)
        response.headers.update(
            {
                "Content-Language": lang,
                "Cache-Control": "no-store",
                "Vary": "Accept-Language",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'",
            }
        )
        return response

    def render(request, template, data, status=200, error=None, field=None):
        if request.url.path.startswith("/v1/"):
            if not error:
                return data
            return JSONResponse(
                {"code": error, **({"field": field} if field else {})},
                status_code=status,
            )
        html = templates.get_template(template + ".html").render(
            request=request,
            data=data,
            filters=dict(request.query_params),
            lang=request.state.lang,
            error=error,
        )
        return HTMLResponse(html, status_code=status)

    @app.exception_handler(RequestValidationError)
    async def invalid_body(request, exc):
        return JSONResponse(
            {"code": "invalid_parameter", "field": "body"}, status_code=422
        )

    @app.post("/v1/lots", status_code=403)
    async def publication(lot: LotRequest, seller: Annotated[Seller | None, Depends(actor)]):
        if permitted(seller, lot, now):
            return {"code": "publication_disabled"}
        return {"code": "publication_forbidden"}

    @app.get("/", include_in_schema=False)
    @app.get("/v1/marche", response_model=Page)
    async def market(
        request: Request,
        q: str = "",
        family: str = "",
        quality: str = "",
        unit: str = "",
        page: str = "1",
        size: str = "20",
    ):
        for field, value in (("page", page), ("size", size)):
            try:
                if field == "size" and positive(value) > 50:
                    raise ValueError
                positive(value)
            except ValueError:
                return render(request, "market", None, 422, "invalid_parameter", field)
        number, count = int(page), int(size)
        if not await load_rows(request.app):
            return render(request, "market", None, 503, "catalogue_unavailable")
        items = matching(
            [present(r, request.state.lang, None, now) for r in request.app.state.rows],
            {"q": q, "family": family, "quality": quality, "unit": unit},
        )
        start = (number - 1) * count
        return render(
            request,
            "market",
            {
                "items": items[start : start + count],
                "total": len(items),
                "page": number,
                "size": count,
            },
        )

    @app.get("/lots/{id}", include_in_schema=False)
    @app.get("/v1/lots/{id}", response_model=Item)
    async def detail(request: Request, id: str, quantity: str | None = None):
        try:
            lot_id = positive(id)
        except ValueError:
            return render(request, "detail", None, 422, "invalid_parameter", "id")
        if not await load_rows(request.app):
            return render(request, "detail", None, 503, "catalogue_unavailable")
        row = next((r for r in request.app.state.rows if r["id"] == lot_id), None)
        if row is None:
            return render(request, "detail", None, 404, "lot_not_found")
        try:
            amount = positive(quantity) if quantity is not None else None
        except ValueError:
            amount = 0
        try:
            item = present(row, request.state.lang, amount, now)
        except InvalidQuantity:
            return render(
                request,
                "detail",
                present(row, request.state.lang, None, now),
                422,
                "invalid_parameter",
                "quantity",
            )
        return render(request, "detail", item)

    return app
