"""The kinds of job this app runs: change this file for the app's own work.

A kind is a title and steps, run in order by the kit's worker
(``nexpatch_app.jobs``); each step writes into the job's folder.
``review=True`` stops a finished job at ``needs_review`` until a person
approves it. A step that knows why it failed raises ``jobs.Failure(word)``:
the person reads that word (a key of ``app/words.py``) on the job's page, and
the technical detail goes to the log. Name each step in the words as
``step_<name>``, so the page lists the steps in the person's language.
"""

from __future__ import annotations

from pathlib import Path

from nexpatch_app import jobs


def _draft(job: jobs.Job, folder: Path) -> str:
    (folder / "draft.txt").write_text(job.input.get("text", ""), encoding="utf-8")
    return "wrote draft.txt"


def _result(job: jobs.Job, folder: Path) -> str:
    text = (folder / "draft.txt").read_text(encoding="utf-8")
    (folder / "result.txt").write_text(text.upper() + "\n", encoding="utf-8")
    return "wrote result.txt"


KINDS: dict[str, jobs.Kind] = {
    # The example: two small steps, so the tests need no FFmpeg. A program
    # would be a step like:
    #   jobs.Step("video", command=lambda job, folder: ["ffmpeg", "-i", "in.mp4", "out.webm"])
    "example": jobs.Kind(
        "Example", (jobs.Step("draft", run=_draft), jobs.Step("result", run=_result))
    ),
}
