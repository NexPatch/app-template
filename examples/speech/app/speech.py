"""Speech in and out: a recording becomes text, a text is read aloud.

Both run on our own hosts through the platform's relay (site.toml
``speech = true``), which chooses the models. Nothing is stored here: an app
that keeps recordings keeps personal data and says so in app.toml ([data]).
"""

from __future__ import annotations

import os
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from nexpatch_app import platform

MAX_AUDIO = 25 * 1024 * 1024  # the relay's limit
MAX_TEXT = 2000
TIMEOUT = httpx.Timeout(120, connect=5)
TYPES = {"audio/webm": "webm", "audio/mp4": "m4a", "audio/ogg": "ogg", "audio/wav": "wav"}

router = APIRouter(prefix="/speech", dependencies=[Depends(platform.require_user)])


class SpeechError(Exception):
    """The speech service did not do it; show the person a short message."""


async def _call(route: str, **request) -> httpx.Response:
    base = os.environ.get("SPEECH_BASE_URL")
    if not base:
        raise SpeechError("speech is not granted to this app (site.toml)")
    key = Path(os.environ["SPEECH_API_KEY_FILE"]).read_text().strip()
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            answer = await client.post(
                f"{base}/audio/{route}", headers={"Authorization": f"Bearer {key}"}, **request
            )
            answer.raise_for_status()
    except httpx.HTTPError as e:
        raise SpeechError(type(e).__name__) from e
    return answer


async def transcribe(audio: bytes, ending: str, language: str | None = None) -> str:
    """The text of a recording; ``language`` ("de", "en") helps short ones."""
    # The OpenAI API asks for a model; the relay puts its own in its place.
    fields = {"model": "relay"} | ({"language": language} if language else {})
    answer = await _call(
        "transcriptions", data=fields, files={"file": (f"recording.{ending}", audio)}
    )
    return answer.json()["text"].strip()


async def read_aloud(text: str) -> bytes:
    """``text`` as a WAV file, in the installation's voice."""
    body = {"model": "relay", "input": text, "response_format": "wav"}
    return (await _call("speech", json=body)).content


async def _limited(request: Request, limit: int) -> bytes:
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > limit:
            raise HTTPException(413)
    return bytes(body)


@router.post("/transcribe")
async def transcribe_route(request: Request) -> dict:
    kind = (request.headers.get("content-type") or "").partition(";")[0].strip().lower()
    if kind not in TYPES:
        raise HTTPException(415)
    audio = await _limited(request, MAX_AUDIO)
    try:
        return {"text": await transcribe(audio, TYPES[kind])}
    except SpeechError:
        raise HTTPException(503) from None


@router.post("/say")
async def say_route(request: Request) -> Response:
    text = (await _limited(request, MAX_TEXT * 4)).decode("utf-8", "replace").strip()
    if not 0 < len(text) <= MAX_TEXT:
        raise HTTPException(422)
    try:
        return Response(await read_aloud(text), media_type="audio/wav")
    except SpeechError:
        raise HTTPException(503) from None
