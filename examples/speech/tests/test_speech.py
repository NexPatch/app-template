"""The speech example against a stand-in for the relay."""

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import speech

WHO = {"X-Auth-Request-User": "ci", "X-Auth-Request-Email": "ci@example.com"}


@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(speech.router)
    return TestClient(app)


@pytest.fixture
def relay(monkeypatch, tmp_path):
    """The relay's two routes; what the app sent is in ``seen``."""
    (tmp_path / "key").write_text("app-token\n")
    monkeypatch.setenv("SPEECH_BASE_URL", "http://relay:8080/v1")
    monkeypatch.setenv("SPEECH_API_KEY_FILE", str(tmp_path / "key"))
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.path == "/v1/audio/transcriptions":
            return httpx.Response(200, json={"text": " Guten Tag "})
        return httpx.Response(200, content=b"RIFF")

    real = httpx.AsyncClient
    monkeypatch.setattr(
        speech.httpx,
        "AsyncClient",
        lambda **options: real(transport=httpx.MockTransport(answer), **options),
    )
    return seen


def test_a_recording_becomes_text(client, relay):
    headers = WHO | {"Content-Type": "audio/webm;codecs=opus"}
    answer = client.post("/speech/transcribe", content=b"sound", headers=headers)
    assert answer.json() == {"text": "Guten Tag"}
    assert relay[0].headers["authorization"] == "Bearer app-token"
    assert b'filename="recording.webm"' in relay[0].content


def test_a_text_is_read_aloud(client, relay):
    answer = client.post("/speech/say", content="Grüß Gott".encode(), headers=WHO)
    assert (answer.content, answer.headers["content-type"]) == (b"RIFF", "audio/wav")


def test_what_is_refused(client, relay, monkeypatch):
    assert client.post("/speech/say", content=b"Hallo").status_code == 401
    assert client.post("/speech/say", content=b" ", headers=WHO).status_code == 422
    text = WHO | {"Content-Type": "text/plain"}
    assert client.post("/speech/transcribe", content=b"x", headers=text).status_code == 415
    monkeypatch.setattr(speech, "MAX_AUDIO", 3)
    audio = WHO | {"Content-Type": "audio/webm"}
    assert client.post("/speech/transcribe", content=b"long", headers=audio).status_code == 413
    assert relay == []


def test_without_the_grant_the_person_gets_a_503(client, monkeypatch):
    monkeypatch.delenv("SPEECH_BASE_URL", raising=False)
    assert client.post("/speech/say", content=b"Hallo", headers=WHO).status_code == 503
