"""Every word the app shows, in German and English (NexPatch/app-kit
contract/UX.md, rule N4). Pages read them as ``say.<key>``; the language is
the installation's (``NEXPATCH_LANGUAGE``, set by apphost). A word the app
does not have comes from the kit (states, errors, busy words). German says
"Sie"; buttons say verb and noun. Both languages have the same keys: a test
checks it (``testing.assert_words_complete``).
"""

WORDS = {
    "en": {
        # --frontend: the React page's link and title (app.toml [[pages]] "/ui").
        "frontend": "Front end",
        "hello": "Hello",
        "hello_name": "Hello, {name}",
        "signed_out": "Nobody is signed in: this is a public path, or the app runs on your"
        " machine.",
        # Instead of the form, for somebody without the role (plan 059).
        "needs_editor": "To write a note you need the role {role}. An admin can give it to you.",
        "note": "A note",
        "note_hint": "Up to 500 characters.",
        "note_error": "Write a note of 1 to 500 characters.",
        "save_note": "Save note",
        "saving": "Saving …",
        "notes": "Notes",
        "notes_intro": "Everyone who opens the app sees them, the newest first.",
        "no_notes": "No notes yet. The first one you save shows here.",
        "note_by": "{who}, {when}",
        # The agent's face (plan 049): the state's one line.
        "state_notes": "Notes: {n}",
        "state_no_notes": "No notes yet",
    },
    "de": {
        # --frontend: the React page's link and title (app.toml [[pages]] "/ui").
        "frontend": "Oberfläche",
        "hello": "Hallo",
        "hello_name": "Hallo, {name}",
        "signed_out": "Niemand ist angemeldet: ein öffentlicher Pfad, oder die App läuft auf"
        " Ihrem Rechner.",
        # Instead of the form, for somebody without the role (plan 059).
        "needs_editor": "Zum Schreiben brauchen Sie die Rolle {role}. Ein Admin kann sie Ihnen"
        " geben.",
        "note": "Eine Notiz",
        "note_hint": "Bis zu 500 Zeichen.",
        "note_error": "Schreiben Sie eine Notiz mit 1 bis 500 Zeichen.",
        "save_note": "Notiz speichern",
        "saving": "Wird gespeichert …",
        "notes": "Notizen",
        "notes_intro": "Alle, die die App öffnen, sehen sie, die neuesten zuerst.",
        "no_notes": "Noch keine Notizen. Die erste, die Sie speichern, erscheint hier.",
        "note_by": "{who}, {when}",
        # The agent's face (plan 049): the state's one line.
        "state_notes": "Notizen: {n}",
        "state_no_notes": "Noch keine Notizen",
    },
}
