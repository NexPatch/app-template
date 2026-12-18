"""The agent's face of a briefing app (NexPatch/infra plan 049): the guide
only, no state and no views yet."""

from app.main import CONFIG


def test_the_face_is_the_guide(client):
    assert (CONFIG.agent.state, CONFIG.agent.guide) == (False, "agent.md")
    assert CONFIG.views == () and CONFIG.provides == ()
    face = client.get("/_app/agent").json()
    assert (face["state"], face["guide"], face["views"]) == (False, False, [])
    assert "briefing" in face["instructions"]
    assert client.get("/_app/state").status_code == 404
