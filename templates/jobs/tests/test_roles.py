"""Who may do what (NexPatch/infra plan 059). The fixture `access` gives each
role a group of its own and refuses (`enforce`), as in production after the
first week: `access.person("viewer")` is somebody with that role,
`access.person()` somebody signed in without one, `access.agent("viewer")` an
agent's tool call. Test every route and tool that needs a role with and
without it."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import CONFIG, app
from tests.test_jobs import wait_until_done


def test_the_roles_in_app_toml():
    assert CONFIG.role_ids == ("viewer", "editor")
    assert CONFIG.role("editor").includes == ("viewer",)


def test_only_an_editor_sees_the_form(client, access, monkeypatch):
    page = client.get("/", headers=access.person("editor")).text
    assert 'action="/jobs"' in page
    page = client.get("/", headers=access.person("viewer")).text
    assert 'action="/jobs"' not in page
    assert "you need the role Editor" in page
    monkeypatch.setenv("NEXPATCH_LANGUAGE", "de")
    assert "die Rolle Bearbeiten" in client.get("/", headers=access.person("viewer")).text


@pytest.mark.parametrize("roles", [(), ("viewer",)])
def test_without_the_role_every_change_is_refused(client, access, roles):
    """The buttons are only hidden; the routes refuse."""
    job = f"/jobs/{uuid.uuid4()}"
    for path in ("/jobs", f"{job}/approve", f"{job}/retry", f"{job}/cancel"):
        response = client.post(path, data={"text": "hi"}, headers=access.person(*roles))
        assert response.status_code == 403, path


def test_an_agent_needs_the_tools_role(client, access):
    """The kit's guide is for every role; starting and cancelling is the editor's."""
    viewer = access.agent("viewer")
    assert client.post("/_app/tools/guide", json={}, headers=viewer).status_code == 200
    for tool in ("start_example", "job_cancel"):
        response = client.post(f"/_app/tools/{tool}", json={"text": "hi"}, headers=viewer)
        assert response.status_code == 403, tool
    assert client.post("/_app/tools/guide", json={}, headers=access.agent()).status_code == 403


def test_a_viewer_downloads_and_cannot_cancel(database_url, tmp_path, access, monkeypatch):
    from nexpatch_app.jobs import worker

    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setattr(worker, "POLL_SECONDS", 0.1)
    with TestClient(app) as client:  # start-up: migrations and the worker
        started = client.post(
            "/_app/tools/start_example", json={"text": "hello"}, headers=access.agent("editor")
        ).json()
        wait_until_done(uuid.UUID(started["job"]))
        viewer, nobody = access.person("viewer"), access.person()
        file = f"{started['href']}/files/result.txt"
        assert client.get(file, headers=viewer).text == "HELLO\n"
        assert client.get(file, headers=nobody).status_code == 403
        assert file in client.get(started["href"], headers=viewer).text
        assert file not in client.get(started["href"], headers=nobody).text
