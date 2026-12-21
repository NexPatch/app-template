"""The agent's face (NexPatch/infra plan 049): an agent starts the same work
as the form with the tool `start_example`, and the chat follows the job with
the view `job`. The kit serves the job tools and the state from the jobs;
these tests keep app.toml, agent.md and app/main.py in step. Change them with
the app."""

import uuid

import pytest
from fastapi.testclient import TestClient
from nexpatch_app.testing import render_view

from app.main import CONFIG, app
from tests.test_jobs import wait_until_done


@pytest.fixture
def agent(access):
    """The headers of a call by an agent with the role editor, for Anna."""
    return {**access.agent("editor"), "X-Forwarded-Email": "anna@nexpatch.ai"}


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    return tmp_path


def test_the_face_in_app_toml():
    assert (CONFIG.agent.state, CONFIG.agent.guide) == (True, "agent.md")
    assert CONFIG.view_names == ("state", "job")
    tool = CONFIG.provided("start_example")
    assert (tool.effect, tool.job, tool.view) == ("change", "example", "job")


def test_agent_describes_the_face(client):
    face = client.get("/_app/agent").json()
    assert (face["app"], face["state"], face["guide"]) == (CONFIG.id, True, True)
    assert face["views"] == ["state", "job"]
    assert "start_example" in face["instructions"]
    assert len(face["instructions"]) <= 2000


def test_the_tools_agents_get(client, agent):
    tools = {t["name"]: t for t in client.get("/_app/tools").json()["tools"]}
    assert set(tools) == {"start_example", "state", "guide", "job_status", "job_cancel"}
    assert (tools["start_example"]["effect"], tools["start_example"]["view"]) == ("change", "job")
    # The job's card follows the job: the model does not call job_status.
    assert tools["job_status"]["view"] == "job"
    assert tools["job_status"]["visibility"] == ["app"]
    assert tools["job_cancel"]["effect"] == "change"
    wrong = client.post("/_app/tools/start_example", json={"text": ""}, headers=agent)
    assert wrong.status_code == 400


def test_the_views_draw(client):
    state = {"summary": "Nothing waits", "counts": {}}
    assert render_view("state", state, config=CONFIG).problems == []
    job = str(uuid.uuid4())
    started = {"job": job, "state": "queued", "href": f"/jobs/{job}"}
    view = render_view("job", started, config=CONFIG)
    assert view.problems == []
    for name in ("state", "job"):
        assert client.get(f"/_app/views/{name}").status_code == 200


def test_an_agent_starts_a_job_and_follows_it(database_url, data_dir, agent, monkeypatch):
    from nexpatch_app.jobs import worker

    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    with TestClient(app) as client:  # start-up: migrations and the worker
        started = client.post(
            "/_app/tools/start_example", json={"text": "hello"}, headers=agent
        ).json()
        assert started["state"] == "queued"
        assert started["href"] == f"/jobs/{started['job']}"
        job = wait_until_done(uuid.UUID(started["job"]))
        assert job.state == "done", job.log
        assert job.created_by == "anna@nexpatch.ai"
        status = client.post(
            "/_app/tools/job_status", json={"job": started["job"]}, headers=agent
        ).json()
        assert status["state"] == "done"
        assert status["result"]["text"] == "HELLO\n"
        assert "result.txt" in status["result"]["files"]
        state = client.get("/_app/state").json()
        assert state["attention"] == []


# --- the agent inside the app (NexPatch/infra plan 051) -------------------------


def test_the_agent_inside_in_app_toml():
    """The panel needs the state; a job's page is a workspace (D366, D368, D370)."""
    assert CONFIG.agent.panel is True
    assert CONFIG.agent.state is True
    layouts = {p.path: p.layout for p in CONFIG.pages}
    assert (layouts["/"], layouts["/jobs/{job_id}"]) == ("list", "workspace")
    assert CONFIG.look.density == "comfortable"


def test_about_an_unknown_job_is_nothing():
    from app.main import about_job

    assert about_job("not-a-job") is None


def test_the_agent_hears_about_a_job_and_the_page_offers_ask(
    database_url, data_dir, access, agent, monkeypatch
):
    """The button "Ask for changes" hands the job to the agent: its kind, state
    and result in plain text, never who started it (everyone in the app sees the
    thread, D350). Without agents granted, the page still draws (the panel stays
    empty)."""
    from nexpatch_app.jobs import worker

    from app.main import about_job

    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    editor = access.person("editor")
    with TestClient(app) as client:  # start-up: migrations and the worker
        started = client.post(
            "/_app/tools/start_example", json={"text": "hello"}, headers=agent
        ).json()
        job = wait_until_done(uuid.UUID(started["job"]))
        assert job.state == "done", job.log
        about = about_job(started["job"])
        assert about.title == "Example job"
        assert "HELLO" in about.context
        assert about.href == started["href"]
        assert "anna" not in about.context
        assert about_job(str(uuid.uuid4())) is None
        # The installation puts an agent into the app (NEXPATCH_AGENTS, apphost
        # 0.23.0); without one the ask button and the panel stay away.
        assert "Ask for changes" not in client.get(started["href"], headers=editor).text
        monkeypatch.setenv(
            "NEXPATCH_AGENTS",
            '[{"slug": "lead", "name": "Lead", "role": "Agent", "portrait": null, "lead": true}]',
        )
        page = client.get(started["href"], headers=editor).text
        assert "Ask for changes" in page
        assert f"job:{started['job']}" in page
        # Only [agent] role may ask it (plan 059).
        page = client.get(started["href"], headers=access.person("viewer")).text
        assert "Ask for changes" not in page
