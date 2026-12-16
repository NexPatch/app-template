import time
import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app import jobs
from app.jobs import worker
from app.main import app


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return tmp_path


def a_job(**input) -> jobs.Job:
    now = datetime.now(UTC)
    return jobs.Job(
        uuid.uuid4(), "example", "running", input, [], "", "anna", now, now, None, now, None
    )


def test_the_example_writes_its_files(data_dir):
    job = a_job(text="hello")
    job.folder.mkdir(parents=True)
    for step in jobs.KINDS["example"].steps:
        assert jobs.LocalExecutor().run(job, step).ok
    assert (job.folder / "result.txt").read_text() == "HELLO\n"
    assert job.folder == data_dir / "jobs" / str(job.id)


def test_a_missing_program_fails_the_step(data_dir):
    step = jobs.Step("video", command=lambda job, folder: ["no-such-program-here", "-v"])
    result = jobs.LocalExecutor().run(a_job(), step)
    assert not result.ok
    assert "not in the image" in result.log


def test_the_remote_executor_is_not_configured():
    with pytest.raises(RuntimeError, match="not configured"):
        jobs.RemoteExecutor().run(a_job(), jobs.Step("render", executor="remote"))


def test_concurrency(monkeypatch):
    assert worker.concurrency() == 1
    monkeypatch.setenv("JOBS_CONCURRENCY", "3")
    assert worker.concurrency() == 3
    monkeypatch.setenv("JOBS_CONCURRENCY", "99")
    assert worker.concurrency() == 4


def test_a_job_runs_and_its_files_download(database_url, data_dir, signed_in, monkeypatch):
    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    with TestClient(app) as client:  # start-up: migrations and the worker
        response = client.post(
            "/jobs", data={"text": "hello"}, headers=signed_in, follow_redirects=False
        )
        assert response.status_code == 303
        page = response.headers["location"]
        for _ in range(100):
            if "example: done" in client.get(page).text:
                break
            time.sleep(0.1)
        text = client.get(page).text
        assert "example: done" in text, text
        assert "result.txt" in text
        download = client.get(f"{page}/files/result.txt", headers=signed_in)
        assert download.text == "HELLO\n"
        assert client.get(f"{page}/files/result.txt").status_code == 401
        assert client.get(f"{page}/files/..%2Fx", headers=signed_in).status_code == 404
        metrics = client.get("/_app/metrics").text
        assert 'app_job_duration_seconds_count{kind="example",result="done"}' in metrics


def test_two_workers_never_take_the_same_job(database_url, data_dir):
    with TestClient(app):  # migrations; its worker runs too, which is the point
        ids = {jobs.create("example", {"text": str(n)}, "anna") for n in range(6)}
        claimed = []
        while job := jobs.queue.claim():
            claimed.append(job.id)
        assert len(claimed) == len(set(claimed))
        for job_id in ids & set(claimed):
            jobs.queue.finish(job_id, "done", None)
