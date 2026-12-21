# Contributing

The process (branches, pull requests, commits, releases, secrets) is the one
every NexPatch repository follows:
[NexPatch/infra docs/way-of-working](https://github.com/NexPatch/infra/tree/develop/docs/way-of-working).
Work branches start from `develop`; pull requests go into `develop`;
`develop` is merged into `main` to release, and release-please releases from
`main`. Pull request titles are Conventional Commits; a change to what apps
get from `nexpatch-app new` is a `feat` or `fix`.

```bash
git config core.hooksPath .githooks   # refuses pushes to main and develop
```

Claude Code offers NexPatch's skills for coding agents when you open this
repository and in every app made from it (`.claude/settings.json`, NexPatch/infra plan 041): the plugins
`nexpatch-development` and `nexpatch-ui` from the private marketplace
`NexPatch/skills`, for example `refactoring-ui` for pages and `release-it`
for health checks and jobs. Without access to it, ignore the prompt.

## Try a variant as CI does

With the released kit and Docker:

```bash
uv tool install "nexpatch-app @ https://github.com/NexPatch/app-kit/releases/download/v1.27.0/nexpatch_app-1.27.0-py3-none-any.whl"
nexpatch-app new demo --owner ci --template jobs --frontend --source . --into /tmp/app-demo
cd /tmp/app-demo
uv sync --locked                     # fails if base/uv.lock is stale
nexpatch-app check
uv run ruff check . && uv run ruff format --check .
docker run -d --rm --name app-pg -e POSTGRES_HOST_AUTH_METHOD=trust -p 127.0.0.1:5432:5432 postgres:17-alpine
TEST_DATABASE_URL=postgresql://postgres@127.0.0.1:5432/postgres uv run pytest
docker build $(uv run nexpatch-app labels --docker-args) -t app:local .
```

The workflow [templates.yml](.github/workflows/templates.yml) then runs the
image read-only, as apphost does, and `nexpatch-app check --live` against it.

## A newer kit or a new Python package

All container templates share `base/pyproject.toml` and `base/uv.lock`.
Change the kit's version in the wheel URL (or a package), then lock in a
copy of `base/` and commit both files. The same version and its SHA-256 are in
`.github/workflows/templates.yml` and `release-please.yml` (`KIT_WHEEL`,
`KIT_SHA256`); CI refuses a difference:

```bash
d=$(mktemp -d) && cp base/pyproject.toml "$d" && (cd "$d" && uv lock) && cp "$d/uv.lock" base/
```

The front end's packages are pinned in
`overlays/frontend/frontend/package-lock.json` (`npm install --package-lock-only`).

## What a review looks at here

- every variant still builds and passes CI;
- no placeholder in a lock file or `pyproject.toml`;
- no new package without a reason a reviewer accepts: apps use a fixed stack;
- no outside address in the templates (no CDN, no fonts);
- the docs an app carries (`base/AGENTS.md`, `base/README.md`) still match the code.
