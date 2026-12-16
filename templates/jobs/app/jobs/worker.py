"""The worker: claims queued jobs and runs their steps, inside the app.

Started in the app's lifespan, next to the web server: one container, no
second process to deploy. ``JOBS_CONCURRENCY`` loops (default 1: the app has
1 CPU and 1 GiB) each take one job at a time; a step runs in a thread so the
web pages stay quick. The heartbeat proves the loops are alive (the ready
check ``jobs``), keeps the running jobs' ``beat_at`` fresh and updates
``app_jobs``.
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from uuid import UUID

from nexpatch_app import platform

from app.jobs import queue
from app.jobs.executors import Executor, LocalExecutor, RemoteExecutor
from app.jobs.kinds import KINDS

log = logging.getLogger("app.jobs")
METRICS = platform.metrics.jobs()
POLL_SECONDS = 2.0
HEARTBEAT_SECONDS = 10.0


def concurrency() -> int:
    """JOBS_CONCURRENCY, 1 to 4 (default 1)."""
    try:
        return min(max(int(os.environ.get("JOBS_CONCURRENCY") or 1), 1), 4)
    except ValueError:
        return 1


class Worker:
    def __init__(self, executors: dict[str, Executor] | None = None) -> None:
        self.executors = executors or {"local": LocalExecutor(), "remote": RemoteExecutor()}
        self.running: set[UUID] = set()
        self._beat: float | None = None
        self._loops: list[asyncio.Task] = []
        self._tasks: list[asyncio.Task] = []

    def last_beat(self) -> float | None:
        return self._beat

    def run_one(self) -> queue.Job | None:
        """Claim one job and run all its steps (blocking); None if none was queued."""
        job = queue.claim()
        if job is None:
            return None
        self.running.add(job.id)
        started = time.monotonic()
        state, error = "done", None
        current = None
        try:
            kind = KINDS.get(job.kind)
            if kind is None:
                raise ValueError(f"unknown kind of job {job.kind!r}")
            job.folder.mkdir(parents=True, exist_ok=True)
            for step in kind.steps:
                current = next(s for s in job.steps if s["name"] == step.name)
                current.update(state="running", started=queue.now())
                queue.progress(job.id, job.steps, f"{step.name}: started")
                result = self.executors[step.executor].run(job, step)
                current.update(state="done" if result.ok else "failed", finished=queue.now())
                queue.progress(job.id, job.steps, f"{step.name}: {result.log or 'done'}")
                if not result.ok:
                    state, error = "failed", f"{step.name}: {result.log or 'failed'}"
                    break
            else:
                state = "needs_review" if kind.review else "done"
        except Exception as e:  # a step's bug fails its job, never the worker
            log.exception("job %s failed", job.id)
            state, error = "failed", f"{type(e).__name__}: {e}"[: queue.LOG_LINE_MAX]
            if current is not None:
                current.update(state="failed", finished=queue.now())
                queue.progress(job.id, job.steps, error)
        finally:
            queue.finish(job.id, state, error)
            self.running.discard(job.id)
            METRICS.observe(job.kind, state, time.monotonic() - started)
            log.info("job %s (%s): %s", job.id, job.kind, state)
        return job

    async def _loop(self) -> None:
        while True:
            try:
                job = await asyncio.to_thread(self.run_one)
            except Exception as e:  # the database is away: try again later
                log.warning("worker: cannot claim a job (%s)", type(e).__name__)
                job = None
            if job is None:
                await asyncio.sleep(POLL_SECONDS)

    def _tick(self) -> None:
        queue.beat(list(self.running))
        METRICS.set_counts(queue.counts())

    async def _heartbeat(self) -> None:
        while True:
            try:
                await asyncio.to_thread(self._tick)
                if all(not loop.done() for loop in self._loops):
                    self._beat = time.time()
            except Exception as e:
                log.warning("worker heartbeat failed (%s)", type(e).__name__)
            await asyncio.sleep(HEARTBEAT_SECONDS)

    def start(self) -> None:
        """Start the loops and the heartbeat (in the app's lifespan)."""
        self._loops = [asyncio.create_task(self._loop()) for _ in range(concurrency())]
        self._tasks = [*self._loops, asyncio.create_task(self._heartbeat())]

    async def stop(self) -> None:
        """Stop taking jobs. A step already running finishes in its thread or,
        if the process ends first, its job fails as cut off (queue.beat)."""
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
