"""The app: routes and start-up.

``platform.setup`` gives it what every NexPatch app has (``/_app/health/...``,
``/_app/metrics``, ``/.well-known/nexpatch-app``, the design kit under
``/_kit/`` and the security headers). Start-up checks that every need in
app.toml came with its environment (failing with the variable's name) and
applies the migrations in ``migrations/``.

The notes are the example: a table, a list and a form. Replace them with
the app's own records.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from nexpatch_app import config as appconfig
from nexpatch_app import db, design, platform
from starlette.concurrency import run_in_threadpool

HERE = Path(__file__).resolve().parent
CONFIG = appconfig.load(HERE.parent / "app.toml")
log = logging.getLogger("app")

templates = design.templates(HERE / "templates")


def _migrate() -> None:
    with platform.connect() as conn:
        done = db.migrate(conn, HERE.parent / "migrations")
    if done:
        log.info("applied migrations: %s", ", ".join(done))


@asynccontextmanager
async def lifespan(_: FastAPI):
    platform.check_environment(CONFIG.needs)
    await run_in_threadpool(_migrate)
    yield


# The signed-in person, or 401 (for posts and downloads).
SignedIn = Annotated[platform.User, Depends(platform.require_user)]

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
platform.setup(app, config=CONFIG)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
# --frontend: the Vite app, built into app/ui/ with the image, served at /ui/.
if (HERE / "ui").is_dir():
    app.mount("/ui", StaticFiles(directory=HERE / "ui", html=True), name="ui")


# --- tools for other apps (contract 3) -----------------------------------------
# An exact, typed interface other apps and agents may call through the relay
# (NexPatch/app-kit contract/CONTRACT.md, "Provided tools"). Disabled: the app
# provides nothing until both the function and its [[provides]] entry in
# app.toml are there (`nexpatch-app check --live` and apphost compare them). To
# offer one: uncomment it (the import goes up to the others), adapt it, and add
# to app.toml:
#
#   [[provides]]
#   name = "latest_notes"
#   description = "The newest notes"
#
# from pydantic import BaseModel
#
#
# class NotesIn(BaseModel):
#     limit: int = 20
#
#
# class NotesOut(BaseModel):
#     notes: list[str]
#
#
# @platform.tool("latest_notes", "The newest notes")
# def latest_notes(data: NotesIn, call: platform.ToolCall) -> NotesOut:
#     # call.caller: the calling app or agent:<name>; call.email: for whom
#     with platform.connect() as conn:
#         rows = conn.execute(
#             "SELECT body FROM notes ORDER BY id DESC LIMIT %s", (data.limit,)
#         ).fetchall()
#     return NotesOut(notes=[row[0] for row in rows])


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    """A page from ``app/templates``; every page knows the app's name, title and the user."""
    context.setdefault("user", platform.current_user(request))
    context.setdefault("app_name", platform.app_name())
    context.setdefault("app_title", CONFIG.title)
    return templates.TemplateResponse(request, template, context, status_code=status_code)


def clean_note(text: str) -> str | None:
    """The note to keep, or None: trimmed, 1 to 500 characters."""
    text = " ".join(text.split())
    return text if 0 < len(text) <= 500 else None


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    notes = []
    if platform.has_database():
        with platform.connect() as conn:
            notes = conn.execute(
                "SELECT body, created_by, created_at FROM notes ORDER BY id DESC LIMIT 50"
            ).fetchall()
    return render(request, "index.html", notes=notes)


@app.post("/notes")
async def add_note(request: Request, user: SignedIn):
    form = await platform.read_form(request)
    body = clean_note(form.get("body", ""))
    if body is None:
        return render(request, "index.html", 400, notes=[], error="A note has 1 to 500 characters.")

    def insert() -> None:
        with platform.connect() as conn:
            conn.execute(
                "INSERT INTO notes (body, created_by) VALUES (%s, %s)", (body, user.display)
            )

    await run_in_threadpool(insert)
    return RedirectResponse("/", status_code=303)
