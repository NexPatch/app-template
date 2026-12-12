"""The app: routes and start-up.

Start-up checks that every need in app.toml came with its environment
(failing with the variable's name) and, when the app has a database, applies
the migrations in ``migrations/``.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.concurrency import run_in_threadpool

from app import appconfig, db, platform

HERE = Path(__file__).resolve().parent
log = logging.getLogger("app")

templates = Jinja2Templates(directory=HERE / "templates")

# Everything the page loads comes from the app itself: no CDN, no outside fonts.
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
        "form-action 'self'; frame-ancestors 'self'; base-uri 'none'; object-src 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}


def _migrate() -> None:
    with platform.connect() as conn:
        done = db.migrate(conn)
    if done:
        log.info("applied migrations: %s", ", ".join(done))


@asynccontextmanager
async def lifespan(_: FastAPI):
    config = appconfig.load()
    platform.check_environment(config.needs)
    if platform.has_database():
        await run_in_threadpool(_migrate)
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    for key, value in SECURITY_HEADERS.items():
        response.headers.setdefault(key, value)
    return response


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    """A page from ``app/templates``; every page knows the app's name and the user."""
    context.setdefault("user", platform.current_user(request))
    context.setdefault("app_name", platform.app_name())
    return templates.TemplateResponse(request, template, context, status_code=status_code)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """apphost switches traffic to a new version once this answers 200."""
    return {"status": "ok"}


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return render(request, "index.html")
