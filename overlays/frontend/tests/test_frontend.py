from pathlib import Path

import pytest
from fastapi.testclient import TestClient

UI = Path(__file__).resolve().parent.parent / "app" / "ui"


@pytest.mark.skipif(
    not (UI / "index.html").is_file(), reason="not built (cd frontend && npm run build)"
)
def test_the_front_end_is_served():
    from app.main import app

    response = TestClient(app).get("/ui/")
    assert response.status_code == 200
    # Inside the platform's frame (plan 045, D313): the shell from the server.
    assert '<header class="np-bar">' in response.text
    assert '<div id="root"></div>' in response.text
    assert "default-src 'self'" in response.headers["content-security-policy"]
    # A route of the front end's own is the same page.
    assert '<div id="root"></div>' in TestClient(app).get("/ui/some/route").text
