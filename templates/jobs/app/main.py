"""The app: routes and start-up, with a job queue (template ``jobs``).

``platform.setup`` gives it what every NexPatch app has (``/_app/health/...``,
``/_app/metrics``, ``/.well-known/nexpatch-app``, ``/_kit/``, the security
headers). Start-up checks the needs' environment, applies the migrations and
starts the worker (``app/jobs/``); the ready check ``jobs`` fails when the
worker stops beating.

The example: a form queues a job of kind ``example``; its page shows the
steps, the log and the files, which people download behind the sign-in.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from nexpatch_app import config as appconfig
from nexpatch_app import db, design, platform
from starlette.concurrency import run_in_threadpool

from app import jobs

HERE = Path(__file__).resolve().parent
CONFIG = appconfig.load(HERE.parent / "app.toml")
log = logging.getLogger("app")

templates = design.templates(HERE / "templates")
SignedIn = Annotated[platform.User, Depends(platform.require_user)]


def _migrate() -> None:
    with platform.connect() as conn:
        done = db.migrate(conn, HERE.parent / "migrations")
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
#   name = "recent_jobs"
#   description = "The newest jobs and their state"
#
# from pydantic import BaseModel
#
#
# class JobsIn(BaseModel):
#     limit: int = 20
#
#
# class JobsOut(BaseModel):
#     jobs: list[str]
#
#
# @platform.tool("recent_jobs", "The newest jobs and their state")
# def recent_jobs(data: JobsIn, call: platform.ToolCall) -> JobsOut:
#     # call.caller: the calling app or agent:<name>; call.email: for whom
#     with platform.connect() as conn:
#         rows = conn.execute(
#             "SELECT kind || ': ' || state FROM jobs ORDER BY created_at DESC LIMIT %s",
#             (data.limit,),
#         ).fetchall()
#     return JobsOut(jobs=[row[0] for row in rows])


def render(request: Request, template: str, status_code: int = 200, **context) -> HTMLResponse:
    """A page from ``app/templates``; every page knows the app's name, title and the user."""
    context.setdefault("user", platform.current_user(request))
    context.setdefault("app_name", platform.app_name())
    context.setdefault("app_title", CONFIG.title)
    return templates.TemplateResponse(request, template, context, status_code=status_code)


def _job_or_404(job_id: UUID) -> jobs.Job:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="No such job")
    return job


@app.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    recent = jobs.recent() if platform.has_database() else []
    return render(request, "index.html", jobs=recent)


@app.post("/jobs")
async def start_job(request: Request, user: SignedIn):
    text = (await platform.read_form(request)).get("text", "").strip()
    if not 0 < len(text) <= 2000:
        return render(request, "index.html", 400, jobs=[], error="Write 1 to 2000 characters.")
    job_id = await run_in_threadpool(jobs.create, "example", {"text": text}, user.display)
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)


@app.get("/jobs/{job_id}", response_class=HTMLResponse)
def job_page(request: Request, job_id: UUID) -> HTMLResponse:
    job = _job_or_404(job_id)
    return render(request, "job.html", job=job, files=jobs.files(job))


@app.get("/jobs/{job_id}/files/{name}")
def download(job_id: UUID, name: str, _: SignedIn) -> FileResponse:
    job = _job_or_404(job_id)
    # Only a name the folder lists: no paths, so nothing outside the job's folder.
    if name not in jobs.files(job):
        raise HTTPException(status_code=404, detail="No such file")
    return FileResponse(job.folder / name, filename=name)


@app.post("/jobs/{job_id}/approve")
async def approve(request: Request, job_id: UUID, _: SignedIn) -> RedirectResponse:
    await platform.read_form(request)  # refuses a post from another site
    if not await run_in_threadpool(jobs.approve, job_id):
        raise HTTPException(status_code=409, detail="The job is not waiting for review")
    return RedirectResponse(f"/jobs/{job_id}", status_code=303)
