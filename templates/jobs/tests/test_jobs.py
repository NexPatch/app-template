"""The app's kinds of job and the whole way of one job. The queue, the worker
and the executors are the kit's (``nexpatch_app.jobs``) and tested there."""

import time
import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from nexpatch_app import jobs

from app.kinds import KINDS
from app.main import app
from app.words import WORDS


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture
def editor(access):
    """The headers of a person with the role editor (app.toml [[role]])."""
    return access.person("editor")


def a_job(**input) -> jobs.Job:
    now = datetime.now(UTC)
    return jobs.Job(
        uuid.uuid4(), "example", "running", input, [], "", "anna", now, now, None, now, None
    )


def test_the_example_writes_its_files(data_dir):
    job = a_job(text="hello")
    job.folder.mkdir(parents=True)
    for step in KINDS["example"].steps:
        assert jobs.LocalExecutor().run(job, step).ok
    assert (job.folder / "result.txt").read_text() == "HELLO\n"
    assert job.folder == data_dir / "jobs" / str(job.id)


def test_every_kind_and_step_has_words():
    """The job page names the kind and its steps in the person's language."""
    for language in ("de", "en"):
        for name, kind in KINDS.items():
            assert f"job_{name}" in WORDS[language]
            for step in kind.steps:
                assert f"step_{step.name}" in WORDS[language]


def wait_until_done(job_id, seconds=10):
    for _ in range(seconds * 10):
        job = jobs.get(job_id)
        if job.state in ("done", "failed"):
            return job
        time.sleep(0.1)
    raise AssertionError(f"the job is still {job.state}")


def test_a_job_runs_and_its_files_download(database_url, data_dir, editor, monkeypatch):
    from nexpatch_app.jobs import worker

    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    with TestClient(app) as client:  # start-up: migrations and the worker
        response = client.post(
            "/jobs", data={"text": "hello"}, headers=editor, follow_redirects=False
        )
        assert response.status_code == 303
        page = response.headers["location"]
        job = wait_until_done(uuid.UUID(page.rsplit("/", 1)[1]))
        assert job.state == "done", job.log
        text = client.get(page, headers=editor).text
        assert "<h1>Example job</h1>" in text
        assert 'data-state="done"' in text
        assert 'id="result"' in text
        assert "Write the result" in text  # the steps in words
        assert 'http-equiv="refresh"' not in text  # no reload once it is done
        download = client.get(f"{page}/files/result.txt", headers=editor)
        assert download.text == "HELLO\n"
        assert client.get(f"{page}/files/result.txt").status_code == 401
        assert client.get(f"{page}/files/..%2Fx", headers=editor).status_code == 404
        metrics = client.get("/_app/metrics").text
        assert 'app_job_duration_seconds_count{kind="example",result="done"}' in metrics


def test_a_wrong_text_keeps_the_input(database_url, data_dir, editor):
    """UX rule F4: the message at the field and at the top, the input kept."""
    with TestClient(app) as client:
        response = client.post("/jobs", data={"text": "x" * 2001}, headers=editor)
        assert response.status_code == 400
        assert "Write 1 to 2000 characters." in response.text
        assert 'href="#f-text"' in response.text
        assert "x" * 2001 in response.text


def test_a_job_that_does_not_exist_is_a_page(database_url, data_dir):
    with TestClient(app) as client:
        response = client.get(f"/jobs/{uuid.uuid4()}", headers={"Accept": "text/html"})
        assert response.status_code == 404
        assert "Not found" in response.text


def test_only_a_failed_job_starts_again(database_url, data_dir, editor, monkeypatch):
    """UX rule A3: Start again makes a new job of a failed one; a finished one stays."""
    from nexpatch_app.jobs import worker

    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    with TestClient(app) as client:
        response = client.post(
            "/jobs", data={"text": "again"}, headers=editor, follow_redirects=False
        )
        page = response.headers["location"]
        wait_until_done(uuid.UUID(page.rsplit("/", 1)[1]))
        form = {"retry": "1"}
        assert client.post(f"{page}/retry", data=form, headers=editor).status_code == 409
        assert client.post(f"{page}/retry", data=form).status_code == 401


def test_a_job_can_be_cancelled_while_queued(database_url, data_dir, editor, monkeypatch):
    """UX rule F2: Cancel job on the page; a queued job stops at once."""
    monkeypatch.setattr(jobs.queue, "claim", lambda: None)  # the worker takes nothing here
    with TestClient(app) as client:
        job_id = jobs.create("example", {"text": "later"}, "anna")
        page = client.get(f"/jobs/{job_id}", headers=editor).text
        assert f'action="/jobs/{job_id}/cancel"' in page and "Cancel job" in page
        form = {"cancel": "1"}
        response = client.post(
            f"/jobs/{job_id}/cancel", data=form, headers=editor, follow_redirects=False
        )
        assert response.status_code == 303
        assert jobs.get(job_id).state == "cancelled"
        again = client.post(
            f"/jobs/{job_id}/cancel", data=form, headers={**editor, "Accept": "text/html"}
        )
        assert again.status_code == 409
        assert client.post(f"/jobs/{job_id}/cancel", data=form).status_code == 401
