"""Loopback-only, single-operator order simulator with a disposable test schema."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import RLock
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from db.transactions import sandbox
from db.transport import demo_grid
from src.allocation import allocate
from src.execution import execute
from src.identity import Registry
from src.index import Index, Sale
from src.orders import Book, offers


def clock():
    return datetime.now(UTC)


class Quote(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    qty: int = Field(gt=0, le=350)
    limit: int | None = Field(default=None, gt=0, le=1000000)
    lot: Literal["auto", "A", "B"] = "auto"


class Action(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: str
    split: bool = False


class Market:
    def __init__(self, db):
        self.db = db
        self.grid = demo_grid()
        self.lock = RLock()
        self.events = []
        self.registry = Registry(clock)
        self.registry.grant("demo", "buyer", "buyer", clock() + timedelta(days=1))
        self.token = self.registry.login("demo", "buyer")
        self.reset()

    def emit(self):
        self.events.append(
            {"price": self.items[1].base, "version": len(self.events) + 1}
        )

    def reset(self):
        self.index = Index("tomato")
        self.book = Book("buyer")
        self.items = offers()
        self.receipt = None
        with self.db.begin() as conn:
            for o in self.items:
                conn.execute(
                    text(
                        "INSERT INTO stock VALUES (:lot,:qty,1) ON CONFLICT(lot_id) DO UPDATE SET qty=excluded.qty,version=1"
                    ),
                    {"lot": o.lot, "qty": o.stock},
                )
        self.emit()

    def buyer(self):
        return self.registry.account(self.token, "buy")

    def lines(self, p, now):
        items = {o.lot: o for o in self.items}
        return tuple(items[l.lot].line(l.qty, self.grid, now) for l in p.lines)

    def view(self, p):
        return {
            "cursor": len(self.events),
            "limit": p.limit,
            "id": p.id,
            "status": p.status,
            "held": self.book.held,
            "available": 1000000 - self.book.held,
            "expires": p.expires,
            "total": p.total,
            "lines": [{**asdict(l), "total": l.total} for l in p.lines],
        }

    def quote(self, q):
        now = clock()
        self.buyer()
        p = self.book.expire(now)
        if p and p.status in ("executed", "waiting"):
            raise ValueError
        eligible = [
            o
            for o in self.items
            if q.lot in ("auto", o.lot)
            and self.registry.purchase(self.token, o.lot) == "allowed"
        ]
        lines = allocate(eligible, q.qty, self.grid, now, q.limit)
        if sum(l.total for l in lines) > 1000000:
            raise ValueError
        return self.view(self.book.propose(lines, q.limit, now))

    def confirm(self, a):
        now = clock()
        buyer = self.buyer()
        p = self.book.expire(now)
        if (
            not p
            or p.id != a.id
            or any(
                self.registry.purchase(self.token, l.lot) != "allowed" for l in p.lines
            )
        ):
            raise ValueError
        if p.status == "executed":
            if self.receipt != a:
                raise ValueError
            return self.view(p)
        plan = self.book.approve(a.id, buyer, a.split, self.lines(p, now), now)
        execute(self.db, buyer, a.id, plan, now)
        self.receipt = a
        return self.view(self.book.commit(plan))

    def tick(self):
        self.buyer()
        a, b = self.items
        now = clock()
        target = 2360 if b.base == 2400 else 2400
        # A manual tick simulates a corrected dataset from three unrelated sellers.
        self.index.calculate(
            now,
            [
                Sale(str(i), str(i), "tomato", now, target + delta, kg)
                for i, (delta, kg) in enumerate(((-100, 100), (0, 200), (100, 100)))
            ],
            correction=True,
        )
        price = self.index.live(now, b.base)
        if price is None:
            raise ValueError("suspended")
        b = replace(b, base=price, version=b.version + 1)
        with self.db.begin() as conn:
            conn.execute(
                text("UPDATE stock SET version=:v WHERE lot_id='B'"), {"v": b.version}
            )
        self.items = (a, b)
        now = clock()
        p = self.book.expire(now)
        if p and p.status in ("waiting", "quoted"):
            self.book.refresh(self.lines(p, now), now)
        self.emit()
        return self.view(self.book.current) if p else {}


@asynccontextmanager
async def lifespan(app):
    with sandbox() as db:
        app.state.market = Market(db)
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method == "POST" and (
        request.headers.get("origin", str(request.base_url).rstrip("/"))
        != str(request.base_url).rstrip("/")
        or request.headers.get("content-type", "").split(";")[0] != "application/json"
    ):
        return Response(status_code=403)
    result = await call_next(request)
    result.headers["Cache-Control"] = "no-store"
    result.headers["X-Frame-Options"] = "DENY"
    return result


@app.get("/")
def home():
    return FileResponse(Path(__file__).with_name("index.html"))


def change(fn):
    m = app.state.market
    with m.lock:
        try:
            return fn(m)
        except (ValueError, PermissionError):
            raise HTTPException(409, "unavailable") from None


@app.post("/quote")
def quote(q: Quote):
    return change(lambda m: m.quote(q))


@app.get("/state")
def state():
    def read(m):
        m.buyer()
        plan = m.book.expire(clock())
        return m.view(plan) if plan else {}

    return change(read)


@app.post("/confirm")
def confirm(a: Action):
    return change(lambda m: m.confirm(a))


@app.post("/cancel")
def cancel(a: Action):
    return change(lambda m: m.view(m.book.cancel(a.id, m.buyer())))


@app.post("/tick")
def tick():
    return change(lambda m: m.tick())


@app.post("/reset")
def reset():
    return change(lambda m: m.reset() or {})


@app.get("/events")
def events(request: Request, once: bool = False):
    try:
        cursor = int(request.headers.get("last-event-id", "0"))
    except ValueError:
        raise HTTPException(400) from None
    m = app.state.market

    async def stream(position):
        yield "retry: 1200\n\n"
        while True:
            if not 0 <= position <= len(m.events):
                position = 0
            for event in m.events[position:]:
                position = event["version"]
                yield f"id: {position}\ndata: {json.dumps(event)}\n\n"
            if once:
                return
            await asyncio.sleep(0.5)

    return StreamingResponse(stream(cursor), media_type="text/event-stream")
