# app-@@NAME@@

**@@TITLE@@**: @@DESCRIPTION@@

A NexPatch **hosted app** at `https://@@NAME@@.apps.nexpatch.ai`, behind the
Keycloak sign-in, without internet. apphost runs it
([NexPatch/infra plan 023](https://github.com/NexPatch/infra/blob/develop/planning/023-hosted-apps.md));
it follows the app contract v3 (template `@@TEMPLATE@@`) and uses the kit
[NexPatch/app-kit](https://github.com/NexPatch/app-kit) (plan 030).
[AGENTS.md](AGENTS.md) is what a coding agent reads before changing it.

| | |
|---|---|
| Id | `@@ID@@` |
| Owner | `@@OWNER@@` |
| Kind | container, template `@@TEMPLATE@@` |

## app.toml

What the app **declares**: its id, name, owner, tier, review date, title,
description, design, port, needs, the tools it provides and its data rules
([app.toml](app.toml); the whole contract is the kit's
[contract/CONTRACT.md](https://github.com/NexPatch/app-kit/blob/main/contract/CONTRACT.md)). What a person **grants** (who may open it, public
paths, the needs, limits) is in the installation's `site.toml`
(`[[apps.app]]` in NexPatch/site-nexpatch), else apphost refuses the deploy.

```bash
uv run nexpatch-app check     # app.toml and the files the contract asks for
```

`review_by` is the day the owner confirms the app is still needed (at most
183 days ahead): after it passes, #ops hears of it, and 30 days later
apphost stops the app (its data stays) until a version with a new date is
deployed. `[data] personal = true` means the app answers
`/_app/data/export` and `/_app/data/delete` (`platform.data_export`,
`platform.data_delete`). Tools other apps may call are `[[provides]]` entries
with a `@platform.tool` function each (the `web` template's example:
`latest_notes` in `app/main.py`).

`needs` are any of `database`, `volume`, `model` and `agents`. With
`agents`, the app asks AgenticOS agents through the platform's relay, with
their knowledge and tools and without a key of its own. The installation
names them in the app's `[[apps.app]] agents = [...]` in site.toml, the lead
first; the app never names one in its code (NexPatch/infra plan 051, D367):

```python
lead = platform.agents()[0]  # the agents the installation put in the app, lead first
answer = await platform.run_agent(lead.name, question, user=user.display)
return answer.output  # answer.conversation continues the chat
```

## Its agent's face

Agents use the app through the platform's relay (NexPatch/infra plan 049):
`[agent]` in `app.toml` gives them its **state** (`GET /_app/state`, the
tool `state`: what waits, what needs a person, no personal data) and its
**guide** (`agent.md`: the short part goes with the tools, the long part is
the tool `guide`); every `[[provides]]` tool says its `effect` (`read`,
`change` or `outside`, which waits for a person); long work is a job; and
`[[views]]` are what the chat draws with an answer. Which agents use the app
is set in site.toml: `[[apps.app]] used_by = [...]`. See
[AGENTS.md](AGENTS.md), "The agent's face".

## Roles

If `app.toml` has `[[role]]` entries (NexPatch/infra plan 059), not everybody
may do everything in the app. The app says which roles exist and what each may
do; **site.toml says who has them**, in the app's `[[apps.app]]` entry. The
template's two example roles, to copy and adapt:

```toml
[[apps.app]]
name = "@@NAME@@"
group = "staff"              # who may open the app at all
# ... the entry's other keys ...
access_mode = "log"          # people: the first week only logs what a role would refuse
agent_access_mode = "log"    # agents: the same

[[apps.app.access]]
role = "viewer"
groups = ["staff"]           # Keycloak groups

[[apps.app.access]]
role = "editor"
groups = ["dev"]
agents = []                  # agents by name, once they use the app (used_by)
```

One table per role, after every other key of the entry. Without `access`
apphost refuses to deploy an app with roles; with `access` it refuses one
without. After the first week, take `access_mode` out: the rules then refuse.
`agent_access_mode` stays until each agent has a token of its own
(NexPatch/infra#1429); before, a rule for agents that refuses, refuses all of them.
An app without `[[role]]` (a briefing app, for example) needs none of this.

## Its look and its agent inside

The kit draws the app in the company's look (NexPatch/infra plan 051,
D364–D370): the whole window up to a wide limit, each page on the layout of
its purpose (`gallery` for templates and media, `workspace` where a person
and the agent work on one thing), the style guide's section header, icon
tiles and the installation's artwork. `app.toml` says only `[look]`
(`artwork`, `density`) and each page's `layout` and `icon`. Once the
installation grants the app an agent, the kit shows the agent's window on
every page: what it does now, what waits for a person, and each person's own
conversations. See [AGENTS.md](AGENTS.md), "Room, the look and the agent inside".

## Run it locally

```bash
git config core.hooksPath .githooks
uv sync
uv run uvicorn app.main:app --reload       # http://127.0.0.1:8000
```

Locally nobody is signed in: the gate's headers are missing. To see a page as
a signed-in person: `curl -H 'X-Auth-Request-Email: you@nexpatch.ai' http://127.0.0.1:8000/`.
In an app with roles nobody has one until `NEXPATCH_ACCESS` is set
([.env.example](.env.example)); then a group gives the role: `-H 'X-Auth-Request-Groups: dev'`.
An app with `needs` starts only with their variables set
([.env.example](.env.example)).

## Test

```bash
uv run ruff check . && uv run ruff format --check .
uv run pytest
```

The database tests run only with `TEST_DATABASE_URL` (a throwaway Postgres,
[CONTRIBUTING.md](CONTRIBUTING.md)); the model tests use a fake model.

## CI and the image

One workflow, [.github/workflows/app.yml](.github/workflows/app.yml), calls
the kit's `app.yml@v1`:

| When | Check | What |
|---|---|---|
| pull request, push to main | `app / checks` | `nexpatch-app check`, ruff, shellcheck, pytest with a throwaway Postgres, the PR title, an image build without push |
| push to main | `app / image` | pushes `ghcr.io/nexpatch/app-@@NAME@@:sha-<full commit>` (never overwritten, never `latest`) and posts the check run `image` with the digest |
| release | `app / image` | adds `:<version>` on the same digest ([release-please.yml](.github/workflows/release-please.yml)) |

The image's labels `ai.nexpatch.app.*` come from app.toml
(`uv run nexpatch-app labels`); the Dockerfile refuses build arguments that
differ from it:

```bash
docker build $(uv run nexpatch-app labels --docker-args) -t app:local .
```

## Deploy

1. A person reviews and merges the pull request into `main`; CI pushes
   `:sha-<commit>` and records its digest in the check run `image`.
2. A new app is added once to the installation's `site.toml`
   (`[[apps.app]]`, in a reviewed pull request): group `staff`, no public
   paths, only the needs it was granted. **An app's first deploy is staff only.**
3. A person asks the ops agent to deploy; every deploy and rollback needs
   their approval in the chat.

## Layout

| Path | What |
|---|---|
| `app.toml` | the contract: id, name, owner, tier, review_by, title, template, port, needs, provides, roles, data |
| `app/main.py` | routes and start-up; `platform.setup(app)` adds `/_app/health/live`, `/_app/health/ready`, `/_app/metrics`, `/_app/tools`, `/.well-known/nexpatch-app`, `/_kit/` |
| `app/words.py` | every word the pages show, in German and English (`say` in the pages) |
| `app/templates/` | the pages; each extends the kit's `nexpatch/base.html` (or its job page) |
| `app/static/` | the app's own CSS and JavaScript, after the kit's |
| `migrations/` | the SQL migrations, `NNNN_what.sql` |
| `tests/` | pytest, with the kit's fixtures |
| `app/kinds.py` | template `jobs`: the kinds of job and their steps; the queue and the worker are the kit's (`nexpatch_app.jobs`) |
| `frontend/` | option `--frontend`: Vite + React, built into `app/ui/` with the image, served at `/ui/` |
| `week.toml` | option `--briefing`: the department's week |
| `Dockerfile` | the image; labels from app.toml |
| `.github/workflows/` | `app.yml` (the kit's CI) and `release-please.yml` |
| `.githooks/pre-push` | refuses pushes to `main` and `develop`, and a broken contract |
