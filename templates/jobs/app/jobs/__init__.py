"""Jobs: work that takes longer than a page load (infra plan 036, D248).

A route starts a job with ``create``; the worker (``Worker``, started in the
app's lifespan) runs its steps one after another and writes the files into
``job.folder`` (``platform.data_dir() / "jobs" / <id>``). The kinds of job and
their steps are in ``kinds.py``: that is the file to change.
"""

from app.jobs import queue
from app.jobs.executors import Executor, LocalExecutor, RemoteExecutor, Step, StepResult
from app.jobs.kinds import KINDS, Kind
from app.jobs.queue import Job, approve, counts, files, get, recent
from app.jobs.worker import Worker

__all__ = [
    "KINDS",
    "Executor",
    "Job",
    "Kind",
    "LocalExecutor",
    "RemoteExecutor",
    "Step",
    "StepResult",
    "Worker",
    "approve",
    "counts",
    "create",
    "files",
    "get",
    "recent",
]


def create(kind: str, input: dict, created_by: str):
    """Queue a job of ``kind`` (a key of ``KINDS``); return its id."""
    if kind not in KINDS:
        raise ValueError(f"unknown kind of job {kind!r}")
    return queue.insert(kind, input, [s.name for s in KINDS[kind].steps], created_by)
