from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from nexpatch_app import config as appconfig
from nexpatch_app import platform
from nexpatch_app.testing import assert_words_complete

from app.main import CONFIG, app
from app.words import WORDS

ROOT = Path(__file__).resolve().parent.parent


def test_app_toml_follows_the_contract():
    assert appconfig.load(ROOT / "app.toml") == CONFIG
    assert CONFIG.kind == "container"
    assert CONFIG.template == "jobs"
    assert {"database", "volume"} <= set(CONFIG.needs)


def test_live(client):
    response = client.get("/_app/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_metrics_have_the_jobs(client):
    text = client.get("/_app/metrics").text
    assert 'app_jobs{state="queued"}' in text
    assert "app_info{" in text


def test_well_known(client):
    about = client.get("/.well-known/nexpatch-app").json()
    assert about["id"] == CONFIG.id
    assert about["contract"] == 3
    assert about["template"] == "jobs"


def test_home_without_sign_in(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Nobody is signed in" in response.text


def test_words_are_whole():
    """German and English have the same words, and German says "Sie" (UX rule N4)."""
    assert_words_complete(WORDS)


def test_the_page_speaks_the_installations_language(client, access, monkeypatch):
    monkeypatch.setenv("NEXPATCH_LANGUAGE", "de")
    page = client.get("/", headers=access.person("editor")).text
    assert 'lang="de"' in page
    assert "Auftrag starten" in page
    assert "Noch keine Aufträge" in page


def test_starting_a_job_needs_a_signed_in_person(client):
    assert client.post("/jobs", data={"text": "hi"}).status_code == 401


def test_security_headers(client):
    csp = client.get("/").headers["content-security-policy"]
    assert "default-src 'self'" in csp


def test_start_up_names_the_missing_needs():
    """Without its database and volume the app does not start."""
    with pytest.raises(platform.PlatformError, match="DATABASE_URL_FILE.*DATA_DIR"):
        with TestClient(app):
            pass


def test_lists_the_tools_app_toml_provides(client):
    """Contract 3: /_app/tools answers, and lists what app.toml's [[provides]] names
    and the kit's own tools for agents (reserved, plan 049: tests/test_agent.py)."""
    listing = client.get("/_app/tools").json()
    assert listing["contract"] == 3
    own = [t["name"] for t in listing["tools"] if not t.get("reserved")]
    assert own == list(CONFIG.tool_names)
