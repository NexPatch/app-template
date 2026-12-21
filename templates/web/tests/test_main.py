from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from nexpatch_app import config as appconfig
from nexpatch_app import platform
from nexpatch_app.testing import assert_words_complete

from app.main import CONFIG, app, clean_note
from app.words import WORDS

ROOT = Path(__file__).resolve().parent.parent


def test_app_toml_follows_the_contract():
    assert appconfig.load(ROOT / "app.toml") == CONFIG
    assert CONFIG.kind == "container"
    assert "database" in CONFIG.needs


def test_live(client):
    response = client.get("/_app/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_without_needs(client):
    response = client.get("/_app/health/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["template"] == CONFIG.template


def test_metrics(client):
    client.get("/")
    text = client.get("/_app/metrics").text
    assert 'app_http_requests_total{method="GET",route="/",status="2xx"}' in text
    assert "app_info{" in text


def test_well_known(client):
    about = client.get("/.well-known/nexpatch-app").json()
    assert about["id"] == CONFIG.id
    assert about["owner"] == CONFIG.owner
    assert about["contract"] == 3
    assert about["template"] == "@@TEMPLATE@@"


def test_home_greets_the_signed_in_person(client, signed_in):
    response = client.get("/", headers=signed_in)
    assert response.status_code == 200
    assert "Hello, anna@nexpatch.ai" in response.text


def test_home_without_sign_in(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Nobody is signed in" in response.text
    assert "anna" not in response.text


def test_words_are_whole():
    """German and English have the same words, and German says "Sie" (UX rule N4)."""
    assert_words_complete(WORDS)


def test_the_page_speaks_the_installations_language(client, signed_in, monkeypatch):
    monkeypatch.setenv("NEXPATCH_LANGUAGE", "de")
    page = client.get("/", headers=signed_in).text
    assert 'lang="de"' in page
    assert "Hallo, anna@nexpatch.ai" in page


def test_an_empty_list_says_why(client):
    """UX rule F6: without notes the page says so instead of showing nothing."""
    assert "No notes yet" in client.get("/").text


def test_a_lost_page_is_a_page_not_json(client):
    """UX rule F4: a browser gets a page in words; a machine still gets JSON."""
    response = client.get("/no-such-page", headers={"Accept": "text/html"})
    assert response.status_code == 404
    assert "text/html" in response.headers["content-type"]
    assert "Not found" in response.text
    assert client.get("/no-such-page").headers["content-type"].startswith("application/json")


def test_names_are_escaped(client):
    response = client.get("/", headers={"X-Auth-Request-Email": "<script>x</script>"})
    assert "<script>x</script>" not in response.text
    assert "&lt;script&gt;" in response.text


def test_security_headers(client):
    response = client.get("/")
    csp = response.headers["content-security-policy"]
    assert "default-src 'self'" in csp
    assert response.headers["x-content-type-options"] == "nosniff"


def test_static_files_are_served(client):
    for path in ("/static/style.css", "/_kit/app.css", "/_brand/tokens.css"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "text/css" in response.headers["content-type"]


def test_start_up_names_the_missing_needs():
    """Without the environment of its needs the app does not start."""
    with pytest.raises(platform.PlatformError, match="DATABASE_URL_FILE"):
        with TestClient(app):
            pass


def test_clean_note():
    assert clean_note("  a   note ") == "a note"
    assert clean_note("   ") is None
    assert clean_note("x" * 501) is None


def test_a_note_needs_a_signed_in_person(client):
    response = client.post("/notes", data={"body": "hi"})
    assert response.status_code == 401


def test_a_wrong_note_keeps_the_input(database_url, access):
    """UX rule F4: the message at the field and at the top, the input kept, the list still there."""
    editor = access.person("editor")
    with TestClient(app) as client:
        client.post("/notes", data={"body": "kept"}, headers=editor)
        response = client.post("/notes", data={"body": "x" * 501}, headers=editor)
        assert response.status_code == 400
        page = response.text
        assert "Write a note of 1 to 500 characters." in page
        assert 'href="#f-body"' in page  # the summary links to the field
        assert 'aria-invalid="true"' in page
        assert "x" * 501 in page
        assert "kept" in page


def test_notes_are_saved_and_listed(database_url, access):
    editor = access.person("editor")
    with TestClient(app) as client:  # start-up: migrations
        response = client.post(
            "/notes", data={"body": "<b>first</b>"}, headers=editor, follow_redirects=False
        )
        assert response.status_code == 303
        page = client.get("/", headers=editor).text
        assert "&lt;b&gt;first&lt;/b&gt;" in page


def test_lists_the_tools_app_toml_provides(client):
    """Contract 3: /_app/tools answers, and lists what app.toml's [[provides]] names
    and the kit's own tools for agents (reserved, plan 049: tests/test_agent.py)."""
    listing = client.get("/_app/tools").json()
    assert listing["contract"] == 3
    own = [t["name"] for t in listing["tools"] if not t.get("reserved")]
    assert own == list(CONFIG.tool_names)
