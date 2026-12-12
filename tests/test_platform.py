import json

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app import platform

# --- current_user ------------------------------------------------------------


def _request(headers: dict[str, str]) -> Request:
    raw = [(k.lower().encode(), v.encode()) for k, v in headers.items()]
    return Request({"type": "http", "headers": raw})


def test_current_user_from_the_gate_headers(signed_in):
    user = platform.current_user(_request(signed_in))
    assert user == platform.User(
        name="anna", email="anna@nexpatch.ai", groups=("staff", "founders")
    )
    assert user.display == "anna@nexpatch.ai"


def test_no_user_on_a_public_path():
    assert platform.current_user(_request({})) is None


def test_require_user_refuses_without_sign_in():
    with pytest.raises(Exception) as e:
        platform.require_user(_request({}))
    assert e.value.status_code == 401


# --- environment -------------------------------------------------------------


def test_database_url_reads_the_file(tmp_path, monkeypatch):
    secret = tmp_path / "database_url"
    secret.write_text("postgresql://app_x:pw@postgres:5432/app_x\n")
    monkeypatch.setenv("DATABASE_URL_FILE", str(secret))
    assert platform.database_url() == "postgresql://app_x:pw@postgres:5432/app_x"
    assert platform.has_database()


def test_database_url_without_database():
    assert not platform.has_database()
    with pytest.raises(platform.PlatformError, match="DATABASE_URL_FILE"):
        platform.database_url()


def test_database_url_file_missing(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL_FILE", str(tmp_path / "nope"))
    with pytest.raises(platform.PlatformError, match="cannot read"):
        platform.database_url()


def test_data_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    assert platform.data_dir() == tmp_path


def test_data_dir_without_volume():
    with pytest.raises(platform.PlatformError, match="DATA_DIR"):
        platform.data_dir()


def test_check_environment_names_what_is_missing(monkeypatch):
    platform.check_environment(())
    with pytest.raises(platform.PlatformError, match="LLM_BASE_URL, LLM_API_KEY_FILE, LLM_MODEL"):
        platform.check_environment(("model",))
    monkeypatch.setenv("DATA_DIR", "/data")
    platform.check_environment(("volume",))


def test_check_environment_reads_the_secret_files(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL_FILE", str(tmp_path / "missing"))
    with pytest.raises(platform.PlatformError, match="cannot read"):
        platform.check_environment(("database",))


def test_app_name(monkeypatch):
    assert platform.app_name() == "template"
    monkeypatch.setenv("APP_NAME", "hello")
    assert platform.app_name() == "hello"


# --- llm_chat ----------------------------------------------------------------


@pytest.fixture
def model_env(tmp_path, monkeypatch):
    key = tmp_path / "llm_key"
    key.write_text("relay-token\n")
    monkeypatch.setenv("LLM_BASE_URL", "http://relay:8080/v1/")
    monkeypatch.setenv("LLM_API_KEY_FILE", str(key))
    monkeypatch.setenv("LLM_MODEL", "nexpatch-chat")


def _fake_model(seen: list, status: int = 200, answer: object = None):
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if answer is not None:
            return httpx.Response(status, json=answer)
        return httpx.Response(
            status, json={"choices": [{"message": {"role": "assistant", "content": " Hi! "}}]}
        )

    return httpx.MockTransport(handler)


@pytest.mark.anyio
async def test_llm_chat_asks_the_relay(model_env):
    seen: list[httpx.Request] = []
    messages = [{"role": "user", "content": "Say hi"}]
    answer = await platform.llm_chat(messages, max_tokens=20, transport=_fake_model(seen))
    assert answer == "Hi!"
    (request,) = seen
    assert str(request.url) == "http://relay:8080/v1/chat/completions"
    assert request.headers["authorization"] == "Bearer relay-token"
    assert json.loads(request.content) == {
        "model": "nexpatch-chat",
        "messages": messages,
        "max_tokens": 20,
    }


@pytest.mark.anyio
async def test_llm_chat_error_status(model_env):
    with pytest.raises(platform.ModelError, match="502"):
        await platform.llm_chat([], transport=_fake_model([], status=502))


@pytest.mark.anyio
async def test_llm_chat_unexpected_answer(model_env):
    with pytest.raises(platform.ModelError, match="shape"):
        await platform.llm_chat([], transport=_fake_model([], answer={"nope": 1}))


@pytest.mark.anyio
async def test_llm_chat_without_model():
    with pytest.raises(platform.PlatformError, match="LLM_BASE_URL"):
        await platform.llm_chat([])


# --- read_form ---------------------------------------------------------------

form_app = FastAPI()


@form_app.post("/form")
async def _form(request: Request) -> dict[str, str]:
    return await platform.read_form(request)


def test_read_form():
    client = TestClient(form_app)
    response = client.post("/form", data={"text": "ä & b", "empty": ""})
    assert response.json() == {"text": "ä & b", "empty": ""}


def test_read_form_refuses_another_site():
    client = TestClient(form_app)
    response = client.post("/form", data={"text": "x"}, headers={"Origin": "https://evil.example"})
    assert response.status_code == 403


def test_read_form_same_origin():
    client = TestClient(form_app)
    response = client.post("/form", data={"text": "x"}, headers={"Origin": "http://testserver"})
    assert response.status_code == 200


def test_read_form_refuses_other_content():
    client = TestClient(form_app)
    assert client.post("/form", json={"text": "x"}).status_code == 415
