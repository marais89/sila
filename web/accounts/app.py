"""Private Sila simulator. Run one loopback worker with no external access."""

from contextlib import asynccontextmanager
from pathlib import Path
from secrets import token_urlsafe
from threading import RLock
from urllib.parse import parse_qs

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from db.transactions import sandbox

from .service import PERMISSIONS, Demo

BASE = Path(__file__).parent
templates = Environment(
    loader=FileSystemLoader(BASE), autoescape=True, undefined=StrictUndefined
)
templates.filters["money"] = lambda n: f"{n // 1000},{n % 1000:03d}"
COOKIE = "sila_private_demo"
lock = RLock()


@asynccontextmanager
async def lifespan(app):
    with sandbox() as db:
        app.state.demo = Demo(db)
        app.state.sessions = {}
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.mount(
    "/art", StaticFiles(directory=BASE.parent / "catalogue" / "static"), name="art"
)


@app.middleware("http")
async def privacy(request: Request, call_next):
    if request.method == "POST":
        origin = str(request.base_url).rstrip("/")
        if request.headers.get("origin", origin) != origin or request.headers.get(
            "sec-fetch-site", "same-origin"
        ) not in {"same-origin", "none"}:
            return Response(status_code=403)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "same-origin",
            "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'; object-src 'none'",
        }
    )
    return response


@app.get("/accounts.css")
def style():
    return FileResponse(BASE / "accounts.css")


def session(request):
    sid = request.cookies.get(COOKIE)
    if sid not in app.state.sessions:
        raise HTTPException(403)
    return app.state.sessions[sid]


@app.get("/")
def home(request: Request, lang: str = "fr", done: str = ""):
    with lock:
        sid = request.cookies.get(COOKIE)
        sessions = app.state.sessions
        if sid not in sessions:
            if len(sessions) >= 128:
                del sessions[next(iter(sessions))]
            sid = token_urlsafe()
            sessions[sid] = {"role": "buyer", "csrf": token_urlsafe()}
        s = sessions[sid]
        try:
            view = app.state.demo.view(s["role"])
        except PermissionError:
            raise HTTPException(403) from None
        html = templates.get_template("home.html").render(
            **view, ar=lang == "ar", csrf=s["csrf"], done=done
        )
        response = HTMLResponse(html)
        response.set_cookie(COOKIE, sid, httponly=True, samesite="strict", max_age=3600)
        return response


@app.get("/state")
def state(request: Request):
    with lock:
        try:
            view = app.state.demo.view(session(request)["role"])
            return {
                "role": view["role"],
                "wallet": view["wallet"],
                "lines": [
                    {"lot": c["lot"], "state": c["state"], "trip": c["trip"]}
                    for c in view["cards"]
                ],
            }
        except PermissionError:
            raise HTTPException(403) from None


@app.get("/invoice/{doc}")
def invoice(request: Request, doc: str):
    with lock:
        role = session(request)["role"]
        if role != "buyer":
            raise HTTPException(404)
        d = app.state.demo
        try:
            raw = d.vault.read(d.token(role), doc)
            if not any(c["invoice"] == doc for c in d.view(role)["cards"]):
                raise PermissionError
            return Response(
                content=raw,
                media_type="application/json",
                headers={
                    "Content-Disposition": 'attachment; filename="sila-demo.json"'
                },
            )
        except (ValueError, PermissionError):
            raise HTTPException(404) from None


def apply(request, form):
    with lock:
        s = session(request)
        kind = form.get("kind")
        if not form.get("csrf"):
            raise HTTPException(403)
        if form["csrf"] != s["csrf"]:
            raise HTTPException(409)
        value = form.get("value", "").strip()
        if len(value) > 240:
            raise HTTPException(400)
        try:
            if kind == "profile":
                if value not in PERMISSIONS:
                    raise PermissionError
                app.state.demo.token(value)
                s["role"] = value
            else:
                app.state.demo.act(s["role"], kind, form.get("lot", ""), value)
        except PermissionError:
            raise HTTPException(403) from None
        except ValueError:
            raise HTTPException(409) from None
        s["csrf"] = token_urlsafe()
        lang = "ar" if form.get("lang") == "ar" else "fr"
        return RedirectResponse(f"/?lang={lang}&done={kind}#result", status_code=303)


@app.post("/action")
async def action(request: Request):
    if (
        request.headers.get("content-type", "").split(";")[0]
        != "application/x-www-form-urlencoded"
    ):
        raise HTTPException(403)
    body = await request.body()
    if len(body) > 4096:
        raise HTTPException(413)
    try:
        values = parse_qs(
            body.decode(), keep_blank_values=True, max_num_fields=6, strict_parsing=True
        )
    except ValueError:
        raise HTTPException(400) from None
    if any(len(x) != 1 for x in values.values()):
        raise HTTPException(400)
    return await run_in_threadpool(apply, request, {k: v[0] for k, v in values.items()})


@app.exception_handler(HTTPException)
async def failed(request, error):
    return HTMLResponse(
        '<!doctype html><meta charset="utf-8"><title>Sila</title><p>Action indisponible. Actualisez votre espace.</p><p lang="ar" dir="rtl">العملية غير متاحة. حدّث صفحتك.</p><a href="/">Sila</a>',
        status_code=error.status_code,
    )
