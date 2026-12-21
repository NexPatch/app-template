"""The agent's face (NexPatch/infra plan 049): what an agent bound to the app
gets besides its tools. The kit serves it from app.toml ([agent], [[views]]),
agent.md and app/main.py; these tests keep the three in step. In an app with
roles (plan 059) an agent's calls carry them: `access.agent("viewer")`. Change them with the app."""

from fastapi.testclient import TestClient
from nexpatch_app.testing import render_view

from app.main import CONFIG, app


def test_the_face_in_app_toml():
    assert CONFIG.agent.state is True
    assert CONFIG.agent.guide == "agent.md"
    assert CONFIG.view_names == ("state",)


def test_the_look_in_app_toml():
    """The kit draws the look (NexPatch/infra plan 051, D365, D367): the app names
    only how dense it is and, once it knows one, its picture; the template names
    none, so the glow stays."""
    assert CONFIG.look.density == "comfortable"
    assert not CONFIG.look.artwork  # none named: the band shows the glow
    assert CONFIG.pages[0].icon == "notebook-pen"


def test_agent_describes_the_face(client):
    face = client.get("/_app/agent").json()
    assert (face["app"], face["state"], face["guide"]) == (CONFIG.id, True, True)
    assert face["views"] == ["state"]
    assert 0 < len(face["instructions"]) <= 2000
    assert "---" not in face["instructions"]


def test_the_state_without_a_database(client):
    state = client.get("/_app/state").json()
    assert state["summary"] == "No notes yet"
    assert state["counts"] == {"notes": 0}
    assert state["attention"] == []


def test_the_kits_tools_for_agents(client, access):
    viewer = access.agent("viewer")
    tools = {t["name"]: t for t in client.get("/_app/tools").json()["tools"]}
    assert tools["state"]["reserved"] is True
    assert (tools["state"]["effect"], tools["state"]["view"]) == ("read", "state")
    assert tools["guide"]["effect"] == "read"
    state = client.post("/_app/tools/state", json={}, headers=viewer).json()
    assert state["counts"] == {"notes": 0}
    guide = client.post("/_app/tools/guide", json={}, headers=viewer).json()["guide"]
    assert guide.startswith("# How to use")


def test_the_state_view_draws_the_state(client):
    view = render_view("state", client.get("/_app/state").json(), config=CONFIG)
    assert view.problems == []
    if view.drawn:  # with Node on PATH
        assert view.errors == []
        assert "p.np-summary: No notes yet" in view.text
    page = client.get("/_app/views/state")
    assert page.status_code == 200
    assert page.headers["content-type"].startswith("text/html;profile=mcp-app")


def test_the_state_counts_the_notes(database_url, access):
    with TestClient(app) as client:  # start-up: the migrations
        editor = access.person("editor")
        client.post("/notes", data={"body": "one"}, headers=editor, follow_redirects=False)
        state = client.get("/_app/state").json()
    assert state["counts"] == {"notes": 1}
    assert state["summary"] == "Notes: 1"
    assert "one" not in str(state), "the state holds no notes' text (D350)"
