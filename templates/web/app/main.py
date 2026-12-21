"""The app: routes and start-up.

``platform.setup`` gives it what every NexPatch app has (``/_app/health/...``,
``/_app/metrics``, ``/.well-known/nexpatch-app``, the design kit under
``/_kit/`` and the security headers). Start-up checks that every need in
app.toml came with its environment (failing with the variable's name) and
applies the migrations in ``migrations/``.

The notes are the example: a table, a list, a form and a tool for agents.
Replace them with the app's own records. Pages follow NexPatch/app-kit ``contract/UX.md``: every
word from ``say`` (``app/words.py``, German and English), times with
``|when``, the kit's parts (``nexpatch/ui.html``), errors at the field with
the input kept, and a page, never JSON, when something goes wrong.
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
from nexpatch_app import db, design, pages, platform
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.words import WORDS

HERE = Path(__file__).resolve().parent
CONFIG = appconfig.load(HERE.parent / "app.toml")
log = logging.getLogger("app")

# say (the words), |when and |day, and the kit's parts in every page.
templates = design.templates(HERE / "templates", app_words=WORDS)
# The same words in Python (for messages a route puts on a page).
say = pages.Words(WORDS)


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


# Who may change something (app.toml [[role]], NexPatch/infra plan 059): 401
# without sign-in, 403 without the role. Every route that changes something
# takes the role it needs; a hidden button protects nothing. The start page
# takes none: everyone site.toml's `group` lets into the app sees the notes. A
# page not all of them may see takes require_role("viewer") the same way.
Editor = Annotated[platform.User, Depends(platform.require_role("editor"))]

app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
# words: a browser gets an error page in the person's language, never JSON.
platform.setup(app, config=CONFIG, words=WORDS)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
# --frontend: the Vite app, built into app/ui/ with the image, served at /ui/
# inside the platform's frame (the shell is drawn on the server, plan 045 D313).
if (HERE / "ui").is_dir():
    platform.front_end(app, "/ui", HERE / "ui", templates=templates)


# --- tools for agents and other apps (contract 3) ------------------------------
# An exact, typed interface agents and other apps may call through the relay
# (NexPatch/app-kit contract/CONTRACT.md, "Provided tools"). A tool is a
# function here, its [[provides]] entry in app.toml, and the role that may
# call it ([[role]] tools): the kit refuses an agent without that role before
# this function runs. `nexpatch-app check --live` and apphost compare them.
#
# effect (plan 049) says what a call does: "read" (nothing changes), "change"
# (the app's own data, which the app can undo) or "outside" (something leaves
# our systems: a mail, a post, a file in Drive). An agent's call to an
# "outside" tool, or to one that does not say, waits for a person. Say it
# honestly: the review checks it. Without tools, take out this part, the
# [[provides]] entry and the role's `tools`.


class NotesIn(BaseModel):
    limit: int = Field(20, ge=1, le=50, description="How many notes, the newest first")


class NotesOut(BaseModel):
    notes: list[str]


@platform.tool("latest_notes", "The newest notes")
def latest_notes(data: NotesIn, call: platform.ToolCall) -> NotesOut:
    # call.caller: the calling app or agent:<name>; call.roles: the agent's
    # roles. platform.need_role(call, "editor") for a part that needs more.
    return NotesOut(notes=[note[0] for note in recent_notes()[: data.limit]])


# --- the agent's face (plan 049) ---------------------------------------------------
# What an agent bound to the app learns from the tool `state` (app.toml [agent]
# state = true; GET /_app/state): one line, what needs a person, and counts.
# agent.md is the agent's guide, and the view `state` draws this in the chat.
# No personal data (D350): numbers and titles of work, never what people wrote
# or who wrote it.


def note_count() -> int:
    """How many notes there are; 0 when the app runs without a database."""
    if not platform.has_database():
        return 0
    with platform.connect() as conn:
        return conn.execute("SELECT count(*) FROM notes").fetchone()[0]


@platform.state
def app_state() -> dict:
    count = note_count()
    summary = say.state_notes.format(n=count) if count else say.state_no_notes
    return {"summary": summary, "attention": [], "counts": {"notes": count}}


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    """A page from ``app/templates``; every page knows the app's name, title and the user."""
    context.setdefault("app_title", CONFIG.title)
    return pages.render(templates, request, template, status_code, **context)


def clean_note(text: str) -> str | None:
    """The note to keep, or None: trimmed, 1 to 500 characters."""
    text = " ".join(text.split())
    return text if 0 < len(text) <= 500 else None


def recent_notes() -> list:
    """The newest notes, or none when the app runs without a database."""
    if not platform.has_database():
        return []
    with platform.connect() as conn:
        return conn.execute(
            "SELECT body, created_by, created_at FROM notes ORDER BY id DESC LIMIT 50"
        ).fetchall()


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return render(request, "index.html", items=recent_notes())


@app.post("/notes")
async def add_note(request: Request, user: Editor):
    form = await platform.read_form(request)
    typed = form.get("body", "")
    body = clean_note(typed)
    if body is None:
        # The same page again: the list, the message at the field, the input kept.
        notes = await run_in_threadpool(recent_notes)
        errors = [("body", say.note_error)]
        return render(request, "index.html", 400, items=notes, body=typed, errors=errors)

    def insert() -> None:
        with platform.connect() as conn:
            conn.execute(
                "INSERT INTO notes (body, created_by) VALUES (%s, %s)", (body, user.display)
            )

    await run_in_threadpool(insert)
    return RedirectResponse("/", status_code=303)
