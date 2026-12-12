# app-template

The template every NexPatch **hosted app** starts from: a small web app at
`https://<name>.apps.nexpatch.ai`, behind the Keycloak sign-in, without
internet, with its own Postgres database and the company model if it needs
them. apphost runs it; why and how is
[NexPatch/infra plan 023](https://github.com/NexPatch/infra/blob/develop/planning/023-hosted-apps.md)
(D155–D164).

The stack is fixed: Python 3.12, FastAPI, uvicorn, Jinja2 pages with a little
vanilla JavaScript, psycopg 3 for Postgres, httpx for the model, pytest. It is
the same stack an AgenticOS agent has in its sandbox, where nothing else can
be installed. [AGENTS.md](AGENTS.md) is what an agent reads before building
an app from here.

## Start an app from it

- **An agent** (D164) works on a copy in its sandbox and hands the folder to
  the app bridge (`propose_app`), which creates `NexPatch/app-<name>` from
  this template and opens a pull request into `main` (AGENTS.md, "Hand it in").
- **A person** clicks "Use this template" on GitHub (owner NexPatch, name
  `app-<name>`, private), or:

  ```bash
  gh repo create NexPatch/app-<name> --private --template NexPatch/app-template --clone
  ```

  Then set `name` (and `needs`) in [app.toml](app.toml), replace the home
  page, and open a pull request into `main`.

**`main` is the integration branch** of every app repository: work branches
start from it, pull requests (the bridge's too) go into it, and release-please
releases from it. (This template repository has a `develop` next to it
because every NexPatch repository does; repositories made from it have only
`main`.)

## app.toml

```toml
name = "template"    # the address <name>.apps.nexpatch.ai and the repository app-<name>
port = 8000          # inside the container, 1024 or higher
health = "/healthz"  # answers 200 when ready
needs = []           # any of "database", "volume", "model"
```

Each need must also be granted by a person in the installation's `site.toml`
(`[[apps.app]]` in NexPatch/site-nexpatch), else apphost refuses the deploy.
Who may open the app (`group`) and which paths are public (`public`, e.g.
`["/i/"]`) are set there too, not here.

## Run it locally

```bash
git config core.hooksPath .githooks
uv sync
uv run uvicorn app.main:app --reload       # http://127.0.0.1:8000
```

Locally nobody is signed in: the gate's headers are missing. To see a page as
a signed-in person: `curl -H 'X-Auth-Request-Email: you@nexpatch.ai' http://127.0.0.1:8000/`.
An app with `needs` starts only with their variables set
([.env.example](.env.example)): for a database, a file holding the address of
a local Postgres in `DATABASE_URL_FILE`.

## Test

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

The database tests run only with `TEST_DATABASE_URL` (a throwaway Postgres,
[CONTRIBUTING.md](CONTRIBUTING.md)); the model tests use a fake model.

## Image

`.github/workflows/image.yml` builds `ghcr.io/nexpatch/<repository name>` on
our build runner: `:sha-<short commit>` on every push to `main`, and
`:<version>` (no `v`) when release-please makes a release. Never `latest`. The
name comes from the repository, so a copy of the template needs no change.

**The labels apphost reads come from app.toml.** `python3 -m app.appconfig`
checks app.toml against the apps contract and prints its values; the workflow
passes them to the build as `APP_NAME`, `APP_PORT`, `APP_HEALTH`,
`APP_NEEDS`, and the Dockerfile turns them into the labels
`ai.nexpatch.app.name`, `.port`, `.health`, `.needs`. A build step compares
the arguments with app.toml again and fails on any difference, so a hand-made
build cannot carry other labels either:

```bash
docker build $(python3 -m app.appconfig --docker-args) -t app:local .
```

The image runs as uid 10001 with a read-only root (it writes only to `/tmp`
and `DATA_DIR`), listens on `$PORT`, and has a `HEALTHCHECK` on the health
path. Base images are pinned by digest; Renovate keeps them current.

## Deploy

1. A person reviews and merges the pull request into `main`; CI pushes
   `:sha-<short>`. Merging release-please's pull request pushes `:<version>`.
2. A new app is added once to the installation's `site.toml`
   (`[[apps.app]]`, in a reviewed pull request): group `staff`, no public
   paths, only the needs it was granted. **An app's first deploy is staff only.**
3. A person asks the ops agent to deploy: `deploy_app("<name>", "0.1.0")`. Every
   deploy and rollback (`rollback_app`) needs a person's approval in the chat.
   The result is posted to `#bot-ci`.

## Layout

| Path | What |
|---|---|
| `app.toml` | name, port, health path, needs |
| `app/main.py` | routes and start-up |
| `app/platform.py` | what the platform gives: signed-in person, database, volume, model, forms |
| `app/db.py` | migrations: `migrations/NNNN_what.sql`, applied in order at start |
| `app/appconfig.py` | reads and checks app.toml; prints the image's labels |
| `app/templates/`, `app/static/` | the pages, the CSS (and JavaScript), all served by the app |
| `migrations/` | the SQL migrations (none in the template) |
| `tests/` | pytest |
| `Dockerfile` | the image; labels from app.toml |
| `.github/workflows/` | checks, Conventional Commit titles, release-please, image |
| `.githooks/pre-push` | refuses pushes to `main` and `develop` |
