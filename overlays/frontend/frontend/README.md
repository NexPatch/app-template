# The front end of @@TITLE@@

Vite and React, for screens a Jinja page does not do well (previews,
timelines, drag and drop). The image's node stage builds it into `app/ui/`;
FastAPI serves it at `/ui/`. There is no Node at run time.

```bash
cd frontend
npm ci
npm run dev      # with the app on :8000 (uv run uvicorn app.main:app)
npm run build    # into ../app/ui, then http://127.0.0.1:8000/ui/
```

Packages are pinned in `package-lock.json`; a new one needs a person's
review, as a Python package does. No CDN, no outside address, no inline
scripts: the page's Content-Security-Policy allows only the app's own files.
