"""The app's own words, in German and English (app-kit contract/UX.md, rule
N4). The Today page's words are the briefing engine's
(``nexpatch_app.briefing.words``) and the kit's, in the installation's
language (``NEXPATCH_LANGUAGE``). A key here replaces one of theirs: give it
in both languages, German with "Sie". This file replaces the web template's
example words.
"""

WORDS: dict[str, dict[str, str]] = {"de": {}, "en": {}}
