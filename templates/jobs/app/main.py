"""The app: routes and start-up, with a job queue (template ``jobs``).

``platform.setup`` gives it what every NexPatch app has (``/_app/health/...``,
``/_app/metrics``, ``/.well-known/nexpatch-app``, ``/_kit/``, the security
headers). Start-up checks the needs' environment, applies the kit's queue
table and the app's migrations and starts the kit's worker
(``nexpatch_app.jobs``); the ready check ``jobs`` fails when the worker stops
beating.

The example: a form queues a job of kind ``example`` (``app/kinds.py``); its
page is the kit's job page (``nexpatch/job.html``: the state in words, the
step that runs now, how long it usually takes, *Cancel job* while it works,
a failure in words with *Start again*, the files, the log), which people
download behind the sign-in. Pages follow NexPatch/app-kit
``contract/UX.md``: every word from ``say`` (``app/words.py``).
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from nexpatch_app import config as appconfig
from nexpatch_app import db, design, jobs, pages, platform
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.kinds import KINDS
from app.words import WORDS

HERE = Path(__file__).resolve().parent
CONFIG = appconfig.load(HERE.parent / "app.toml")
log = logging.getLogger("app")

# say (the words), |when and |day, and the kit's parts and job page in every page.
templates = design.templates(HERE / "templates", app_words=WORDS)
# The same words in Python (for messages a route puts on a page).
say = pages.Words(WORDS)
# Who may do what (app.toml [[role]], NexPatch/infra plan 059): 401 without
# sign-in, 403 without the role. Every route that changes something takes the
# role it needs; a hidden button protects nothing. The two pages take none:
# everyone site.toml's `group` lets into the app sees the jobs. If only some
# people may approve, add a role "approver" with people_only = true.
Viewer = Annotated[platform.User, Depends(platform.require_role("viewer"))]
Editor = Annotated[platform.User, Depends(platform.require_role("editor"))]
jobs.register(KINDS)


def _migrate() -> None:
    with platform.connect() as conn:
        done = jobs.migrate(conn)
        done += db.migrate(conn, HERE.parent / "migrations")
    if done:
        log.info("applied migrations: %s", ", ".join(done))


@asynccontextmanager
async def lifespan(_: FastAPI):
    platform.check_environment(CONFIG.needs)
    await run_in_threadpool(_migrate)
    worker = jobs.Worker()
    worker.start()
    platform.add_check("jobs", platform.heartbeat_check(worker.last_beat, max_age=60))
    yield
    platform.remove_check("jobs")
    await worker.stop()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
# words: a browser gets an error page in the person's language, never JSON.
platform.setup(app, config=CONFIG, words=WORDS)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
# --frontend: the Vite app, built into app/ui/ with the image, served at /ui/
# inside the platform's frame (the shell is drawn on the server, plan 045 D313).
if (HERE / "ui").is_dir():
    platform.front_end(app, "/ui", HERE / "ui", templates=templates)


# --- the agent's face (plan 049) ---------------------------------------------------
# An agent bound to the app starts the same work as the form: the tool
# `start_example` (app.toml [[provides]] with job = "example") checks the input,
# queues the job and answers at once with the job and its page; the chat draws
# the view `job`, which follows it with the kit's tool `job_status` until it
# ends, then shows its result. The kit also serves `job_cancel` and, from the
# jobs, `state` (what waits for review, what runs, what failed): no code here.
# agent.md is the agent's guide. Both tools are the role editor's (app.toml
# [[role]]): the kit refuses an agent without it. Who started a job is the person the call is
# for, else the calling agent.
#
# effect (app.toml) says what a call does: "read" (nothing changes), "change"
# (the app's own data, which the app can undo) or "outside" (something leaves
# our systems: a mail, a post, a file in Drive). An agent's call to an
# "outside" tool, or to one that does not say, waits for a person. A job that
# makes something to publish stops at needs_review (review=True in
# app/kinds.py) and a person approves it in the app.


class ExampleIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000, description="The text to write in capitals")


platform.job_tool("start_example", "Start an example job; answers at once with the job", ExampleIn)


@platform.job_result
def example_result(job: jobs.Job) -> dict:
    """What job_status adds to a finished job's result: the text, for the view."""
    text = result_text(job)
    return {"text": text} if text else {}


def result_text(job: jobs.Job) -> str:
    """The text the example job wrote, or "" before it has written it."""
    result = job.folder / "result.txt"
    return result.read_text(encoding="utf-8")[:2000] if result.is_file() else ""


# --- the agent inside the app (plan 051) -------------------------------------------
# app.toml [agent] panel = true: on the overview and on a job's page (layout
# "workspace") the kit draws the agent the installation put in the app
# (site.toml [[apps.app]] agents, the lead first; platform.agents()), what it
# does now, what waits for a person, and Ask. Without "agents" in needs and
# that grant the panel stays empty. Never name an agent here: the
# installation chooses them (D367).
#
# "Ask for changes" on a job's page (ask_button in app/templates/job.html)
# hands the job to the agent. This hook tells the agent what "job:<id>" is:
# plain text that everyone who opens the app may read, since the thread is the
# app's (D350). The job's kind, state and result, never who started it. What
# the agent then changes goes through the app's own tools (start_example), and
# a person approves the result here.


@platform.agent_about("job")
def about_job(item_id: str) -> platform.About | None:
    """What the agent is told about a job, or None for one that does not exist."""
    try:
        job = jobs.get(UUID(item_id))
    except ValueError:
        return None
    if job is None:
        return None
    title = say.get(f"job_{job.kind}") or say.job
    text = result_text(job)
    context = f"{title} ({job.state}). " + (f"Its result:\n{text}" if text else "No result yet.")
    return platform.About(title=title, context=context, href=f"/jobs/{job.id}")


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    """A page from ``app/templates``; every page knows the app's name, title and the user."""
    context.setdefault("app_title", CONFIG.title)
    return pages.render(templates, request, template, status_code, **context)


def _job_or_404(job_id: UUID) -> jobs.Job:
    job = jobs.get(job_id)
    if job is None:
        raise platform.PageError(404)
    return job


def _recent() -> list[jobs.Job]:
    """The newest jobs, the ones that need a person first; none without a database."""
    return jobs.recent() if platform.has_database() else []


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    return render(request, "index.html", items=_recent())


@app.post("/jobs")
async def start_job(request: Request, user: Editor):
    typed = (await platform.read_form(request)).get("text", "")
    text = typed.strip()
    if not 0 < len(text) <= 2000:
        # The same page again: the list, the message at the field, the input kept.
        recent = await run_in_threadpool(_recent)
        errors = [("text", say.text_error)]
        return render(request, "index.html", 400, items=recent, text=typed, errors=errors)
    job_id = await run_in_threadpool(jobs.create, "example", {"text": text}, user.display)
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_page(request: Request, job_id: UUID) -> HTMLResponse:
    job = _job_or_404(job_id)
    # The heading names the kind in words ("job_<kind>"); without one, the kit's "Job".
    title = say.get(f"job_{job.kind}")
    # The files, for those who may download them.
    may_see = platform.may(platform.current_user(request), "viewer")
    return render(
        request,
        "job.html",
        job=job,
        files=jobs.files(job) if may_see else [],
        job_title=title,
        # UX rule F2: how long such a job usually takes, and Cancel while it works.
        typical=jobs.typical(job.kind),
        cancel_url=f"/jobs/{job.id}/cancel",
    )


@app.get("/jobs/{job_id}/files/{name}")
def download(job_id: UUID, name: str, _: Viewer) -> FileResponse:
    job = _job_or_404(job_id)
    # Only a name the folder lists: no paths, so nothing outside the job's folder.
    if name not in jobs.files(job):
        raise platform.PageError(404)
    return FileResponse(job.folder / name, filename=name)


@app.post("/jobs/{job_id}/approve")
async def approve(request: Request, job_id: UUID, _: Editor) -> RedirectResponse:
    await platform.read_form(request)  # refuses a post from another site
    if not await run_in_threadpool(jobs.approve, job_id):
        raise platform.PageError(409)
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)


@app.post("/jobs/{job_id}/retry")
async def retry(request: Request, job_id: UUID, user: Editor) -> RedirectResponse:
    """UX rule A3: a failed job is never a dead end. The same work again, as a new job."""
    await platform.read_form(request)  # refuses a post from another site
    new_id = await run_in_threadpool(jobs.retry, job_id, user.display)
    if new_id is None:
        raise platform.PageError(409)
    return RedirectResponse(f"/jobs/{new_id}", status_code=303)


@app.post("/jobs/{job_id}/cancel")
async def cancel(request: Request, job_id: UUID, _: Editor) -> RedirectResponse:
    """UX rule F2: a person stops a job. Queued: at once; running: before its next step."""
    await platform.read_form(request)  # refuses a post from another site
    if await run_in_threadpool(jobs.cancel, job_id) is None:
        raise platform.PageError(409)
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)
