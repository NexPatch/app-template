from fastapi.testclient import TestClient

from app.main import app


def test_healthz(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_home_greets_the_signed_in_person(client, signed_in):
    response = client.get("/", headers=signed_in)
    assert response.status_code == 200
    assert "Hello, anna@nexpatch.ai" in response.text


def test_home_without_sign_in(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Nobody is signed in" in response.text
    assert "anna" not in response.text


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
    response = client.get("/static/style.css")
    assert response.status_code == 200
    assert "text/css" in response.headers["content-type"]


def test_start_up_without_needs():
    with TestClient(app) as started:
        assert started.get("/healthz").status_code == 200
