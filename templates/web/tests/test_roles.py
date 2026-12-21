"""Who may do what (NexPatch/infra plan 059). The fixture `access` gives each
role a group of its own and refuses (`enforce`), as in production after the
first week: `access.person("viewer")` is somebody with that role,
`access.person()` somebody signed in without one, `access.agent("viewer")` an
agent's tool call. Test every route and tool that needs a role with and
without it."""

import pytest
from fastapi.testclient import TestClient

from app.main import CONFIG, app


def test_the_roles_in_app_toml():
    assert CONFIG.role_ids == ("viewer", "editor")
    assert CONFIG.role("editor").includes == ("viewer",)


def test_only_an_editor_sees_the_form(client, access, monkeypatch):
    page = client.get("/", headers=access.person("editor")).text
    assert 'action="/notes"' in page
    page = client.get("/", headers=access.person("viewer")).text
    assert 'action="/notes"' not in page
    assert "you need the role Editor" in page
    monkeypatch.setenv("NEXPATCH_LANGUAGE", "de")
    assert "die Rolle Bearbeiten" in client.get("/", headers=access.person("viewer")).text
    assert "Notiz speichern" in client.get("/", headers=access.person("editor")).text


@pytest.mark.parametrize("roles", [(), ("viewer",)])
def test_without_the_role_the_request_is_refused_too(client, access, roles):
    """The button is only hidden; the route refuses."""
    response = client.post("/notes", data={"body": "hi"}, headers=access.person(*roles))
    assert response.status_code == 403


def test_an_editor_writes_and_a_viewer_agent_reads(database_url, access):
    with TestClient(app) as client:  # start-up: the migrations
        saved = client.post(
            "/notes",
            data={"body": "from an editor"},
            headers=access.person("editor"),
            follow_redirects=False,
        )
        assert saved.status_code == 303
        answer = client.post(
            "/_app/tools/latest_notes", json={"limit": 1}, headers=access.agent("viewer")
        )
    assert answer.json() == {"notes": ["from an editor"]}


def test_an_agent_without_a_role_is_refused(client, access):
    for tool in ("latest_notes", "state"):
        response = client.post(f"/_app/tools/{tool}", json={}, headers=access.agent())
        assert response.status_code == 403, tool


def test_log_mode_lets_through(client, access):
    """A new rule's first week (site.toml access_mode = "log"): only the log says no."""
    access.set(people="log", agents="log")
    assert 'action="/notes"' in client.get("/", headers=access.person()).text
    response = client.post("/_app/tools/latest_notes", json={}, headers=access.agent())
    assert response.status_code == 200
