"""Shared fixtures. No test reaches a real host, model or database, except the
database tests when TEST_DATABASE_URL names a throwaway Postgres (CONTRIBUTING.md)."""

import os

import pytest
from fastapi.testclient import TestClient

from app import platform
from app.main import app

PLATFORM_VARIABLES = [var for names in platform.NEED_VARIABLES.values() for var in names]


@pytest.fixture
def anyio_backend():
    """Async tests (``@pytest.mark.anyio``) run on asyncio; anyio's pytest plugin
    comes with FastAPI, so no other test package is needed."""
    return "asyncio"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    """Tests start without any of apphost's variables."""
    for var in [*PLATFORM_VARIABLES, "APP_NAME", "APP_BASE_URL", "PORT"]:
        monkeypatch.delenv(var, raising=False)


@pytest.fixture
def client():
    """The app without start-up (no migrations): for routes that need no database."""
    return TestClient(app)


@pytest.fixture
def signed_in():
    """The headers the gate adds for a signed-in person."""
    return {
        "X-Auth-Request-User": "anna",
        "X-Auth-Request-Email": "anna@nexpatch.ai",
        "X-Auth-Request-Groups": "staff,founders",
    }


@pytest.fixture
def database_url(tmp_path, monkeypatch):
    """TEST_DATABASE_URL as the app's database, or skip."""
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set")
    secret = tmp_path / "database_url"
    secret.write_text(url + "\n")
    monkeypatch.setenv("DATABASE_URL_FILE", str(secret))
    return url
