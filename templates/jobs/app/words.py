"""Every word the app shows, in German and English (NexPatch/app-kit
contract/UX.md, rule N4). Pages read them as ``say.<key>``; the language is
the installation's (``NEXPATCH_LANGUAGE``, set by apphost). A word the app
does not have comes from the kit (job states, the job page, errors, busy
words). German says "Sie"; buttons say verb and noun. Both languages have the
same keys: a test checks it (``testing.assert_words_complete``).
"""

WORDS = {
    "en": {
        # --frontend: the React page's link and title (app.toml [[pages]] "/ui").
        "frontend": "Front end",
        "signed_out": "Nobody is signed in: this is a public path, or the app runs on your"
        " machine.",
        # Instead of the form, for somebody without the role (plan 059).
        "needs_editor": "To start a job you need the role {role}. An admin can give it to you.",
        "text": "Text for an example job",
        "text_hint": "The job writes it in capitals. Up to 2000 characters.",
        "text_error": "Write 1 to 2000 characters.",
        "start_job": "Start job",
        "jobs": "Jobs",
        "no_jobs": "No jobs yet. Start the first one with the form above.",
        "job_example": "Example job",
        "step_draft": "Write the draft",
        "step_result": "Write the result",
        "result_ready": "The result is ready: {name}.",
        "approve_job": "Approve result",
        "approve_effect": "The job is marked done. Nothing leaves the app.",
        "approving": "Approving …",
        "started": "Started",
        "by": "By",
        "state": "State",
        # The look and the agent inside the app (plan 051).
        "jobs_intro": "What waits for you comes first.",
        "ask_changes": "Ask for changes",
    },
    "de": {
        # --frontend: the React page's link and title (app.toml [[pages]] "/ui").
        "frontend": "Oberfläche",
        "signed_out": "Niemand ist angemeldet: ein öffentlicher Pfad, oder die App läuft auf"
        " Ihrem Rechner.",
        # Instead of the form, for somebody without the role (plan 059).
        "needs_editor": "Zum Starten brauchen Sie die Rolle {role}. Ein Admin kann sie Ihnen"
        " geben.",
        "text": "Text für einen Beispielauftrag",
        "text_hint": "Der Auftrag schreibt ihn in Großbuchstaben. Bis zu 2000 Zeichen.",
        "text_error": "Schreiben Sie 1 bis 2000 Zeichen.",
        "start_job": "Auftrag starten",
        "jobs": "Aufträge",
        "no_jobs": "Noch keine Aufträge. Starten Sie den ersten mit dem Formular oben.",
        "job_example": "Beispielauftrag",
        "step_draft": "Entwurf schreiben",
        "step_result": "Ergebnis schreiben",
        "result_ready": "Das Ergebnis ist fertig: {name}.",
        "approve_job": "Ergebnis freigeben",
        "approve_effect": "Der Auftrag gilt als erledigt. Nichts verlässt die App.",
        "approving": "Wird freigegeben …",
        "started": "Gestartet",
        "by": "Von",
        "state": "Status",
        # The look and the agent inside the app (plan 051).
        "jobs_intro": "Was auf Sie wartet, steht oben.",
        "ask_changes": "Änderungen anfragen",
    },
}
