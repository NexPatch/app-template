"""A briefing app starts without roles (NexPatch/infra plan 059): each person sees
only their own Today page, so there is nothing to divide. Its site.toml entry
then has no [[apps.app.access]]."""

from app.main import CONFIG


def test_no_roles(client):
    assert CONFIG.roles == ()
    assert client.get("/_app/roles").status_code == 404
