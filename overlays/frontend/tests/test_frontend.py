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
    assert '<main id="root">' in response.text
    assert "default-src 'self'" in response.headers["content-security-policy"]
