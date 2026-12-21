# Example: speech in an app

Record in the browser, get the text, have a text read aloud. Everything runs
on our own hosts, through the platform's relay (NexPatch/infra#909). No
template contains it; copy it into a `web` or `jobs` app that needs it.

1. Copy `app/` and `tests/` over the app's.
2. In `app/main.py`: `from app import speech` and
   `app.include_router(speech.router)`.
3. In a page: `{% include "_speech.html" %}`, inside `{% if user %}`.
4. Add the words to `app/words.py`, in German and English: `speech_text`,
   `speech_record`, `speech_stop`, `speech_say`, `speech_recording`,
   `speech_working`, `speech_failed`, `speech_no_microphone`.
5. A person grants it in the installation's `site.toml`:
   `[[apps.app]] speech = true`. It is a grant only, nothing to add to
   `needs` in app.toml. Without it both routes answer 503.

The relay chooses the models and takes at most 25 MiB per recording. Tell
people before they record what happens to it. The example keeps nothing; an app
that keeps recordings or their text stores personal data: `[data]` in app.toml.
