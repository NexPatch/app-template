"""Where a step runs: one interface, ``Executor.run(job, step) -> StepResult``.

``local`` runs it inside the app, within the app's limits (1 CPU, 1 GiB, no
internet): Python, or a program such as FFmpeg if the image has it. ``remote``
is for rendering and GPU work, which never runs inside an app; it fails until
the platform's render service is decided (infra#972), so a kind can already
name it.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from app.jobs.queue import Job

LOCAL_TIMEOUT = 15 * 60
OUTPUT_TAIL = 1000


@dataclass(frozen=True)
class Step:
    """One step of a kind of job. Give ``run`` (Python: ``run(job, folder)``,
    returns a line for the log) or ``command`` (``command(job, folder)``
    returns the program's arguments, run in the job's folder)."""

    name: str
    run: Callable[[Job, Path], str | None] | None = None
    command: Callable[[Job, Path], list[str]] | None = None
    executor: str = "local"


@dataclass(frozen=True)
class StepResult:
    ok: bool
    log: str = ""


class Executor(Protocol):
    def run(self, job: Job, step: Step) -> StepResult: ...


class LocalExecutor:
    """Runs a step in the app's own container (the worker's thread)."""

    def run(self, job: Job, step: Step) -> StepResult:
        folder = job.folder
        if step.run is not None:
            return StepResult(True, step.run(job, folder) or "")
        if step.command is None:
            return StepResult(False, f"step {step.name} has neither run nor command")
        argv = step.command(job, folder)
        if not argv or shutil.which(argv[0]) is None:
            return StepResult(False, f"{argv[0] if argv else 'the program'} is not in the image")
        try:
            # A list, never a shell: the arguments may hold what people typed.
            done = subprocess.run(  # noqa: S603
                argv, cwd=folder, capture_output=True, text=True, timeout=LOCAL_TIMEOUT
            )
        except subprocess.TimeoutExpired:
            return StepResult(False, f"{argv[0]} ran longer than {LOCAL_TIMEOUT} s")
        output = (done.stderr or done.stdout).strip()[-OUTPUT_TAIL:]
        return StepResult(done.returncode == 0, output or f"{argv[0]} exited {done.returncode}")


class RemoteExecutor:
    """Hands a step to the platform's render service: not configured yet."""

    def run(self, job: Job, step: Step) -> StepResult:
        raise RuntimeError(
            f"step {step.name}: the remote executor is not configured (infra#972 decides it)"
        )
