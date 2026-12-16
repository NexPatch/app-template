"""The kinds of job this app runs: change this file for the app's own work.

A kind is a title and steps, run in order; each step writes into the job's
folder. ``review=True`` stops the job at ``needs_review`` until a person
approves it. A step with ``executor="remote"`` fails until infra#972 is done.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.jobs.executors import Step
from app.jobs.queue import Job


@dataclass(frozen=True)
class Kind:
    title: str
    steps: tuple[Step, ...]
    review: bool = False


def _draft(job: Job, folder: Path) -> str:
    (folder / "draft.txt").write_text(job.input.get("text", ""), encoding="utf-8")
    return "wrote draft.txt"


def _result(job: Job, folder: Path) -> str:
    text = (folder / "draft.txt").read_text(encoding="utf-8")
    (folder / "result.txt").write_text(text.upper() + "\n", encoding="utf-8")
    return "wrote result.txt"


KINDS: dict[str, Kind] = {
    # The example: two small steps, so the tests need no FFmpeg. A program
    # would be a step like:
    #   Step("video", command=lambda job, folder: ["ffmpeg", "-i", "in.mp4", "out.webm"])
    "example": Kind("Example", (Step("draft", run=_draft), Step("result", run=_result))),
}
