# app-template

The templates every NexPatch app starts from
([NexPatch/infra plan 036](https://github.com/NexPatch/infra/blob/develop/planning/036-app-templates.md),
D248–D252). This repository is not an app: `nexpatch-app new` (the CLI of
[NexPatch/app-kit](https://github.com/NexPatch/app-kit)) builds an app from
a **release** of it, layer by layer.

## Which template

The templates differ by how much runtime an app needs, not by subject.

| Template | Pick it when | What you get | Runs on |
|---|---|---|---|
| `page` | **No state**: a form, a landing or info page, a campaign page | `index.html`, `fields.json` (what the send button delivers) | An AgenticOS page (D211). Never apphost (D250) |
| `web` (default) | **Records and screens**: lists, dashboards, internal tools, client portals | FastAPI, Jinja, Postgres; an example table with a list and a form | apphost, `needs = ["database"]` |
| `jobs` | **Slow work, files, several steps**: documents, transcripts, marketing assets | `web` plus a job queue in Postgres, a worker in the app, files on the volume, executors | apphost, `needs = ["database", "volume"]` |

Options:

| Option | For | Adds |
|---|---|---|
| `--frontend` (`web`, `jobs`) | Only **studio-like screens** a Jinja page does not do well: previews, timelines, drag and drop | `frontend/` (Vite + React), built into static files when the image is built and served at `/ui/`. No Node at run time |
| `--briefing` (`web`) | A department's briefing app (infra plan 031) | `week.toml` and the briefing engine's Today page |

When in doubt: `web`. A page that only collects input is a `page`; work that
takes longer than a page load, or produces files, is a `jobs` app. Model and
agents (`needs` `model`, `agents`) can be added to `web` and `jobs` apps;
a person grants every need in the installation's `site.toml`.

## Make an app

```bash
nexpatch-app new offers --owner anna --template web          # app-offers/
nexpatch-app new render --owner anna --template jobs --frontend
nexpatch-app new kontakt --owner anna --template page        # kontakt/
nexpatch-app new dev-briefing --owner anna --briefing
```

The CLI takes the templates from, first found: `--source DIR_OR_TARBALL`,
`$NEXPATCH_APP_TEMPLATES`, `/opt/nexpatch/app-template` (Ada's sandbox), else
the release `--ref vX.Y.Z` (default: the newest) downloaded from this
repository with its sha256. It writes `app.toml` itself, of the contract
`template.toml` names (`contract = 3`: `tier = "internal"`, `review_by` 180
days from the day it runs, an empty `[data]`, the layers' pages, tools and
roles; app-kit 1.5.0 or newer). A container app comes out ready: `pyproject.toml` and `uv.lock` are part of the
templates, so `uv sync --locked` works without the internet's help for the lock.

## Layout

| Path | What |
|---|---|
| `template.toml` | the manifest: version, each template's layers, the overlays and where they apply |
| `base/` | shared by `web` and `jobs`: Dockerfile, `pyproject.toml` + `uv.lock` (the kit pinned), CI (the kit's `app.yml@v1`), AGENTS.md, README, hooks, Claude Code settings (NexPatch's skills) |
| `templates/page/` | the static page |
| `templates/web/` | `app/`, `migrations/`, `tests/`: the web app with its example table |
| `templates/jobs/` | laid over `web`: `app/kinds.py` on the kit's job queue (`nexpatch_app.jobs`), its words, pages, migration and tests |
| `overlays/frontend/` | `frontend/` and a Dockerfile with a node build stage |
| `overlays/briefing/` | `week.toml`, `app/main.py` with the briefing engine, its tests |
| `examples/speech/` | in no template: recording, transcription and reading aloud, to copy into an app ([README](examples/speech/README.md)) |

Layer order: `page` = `templates/page`; `web` = `base` → `templates/web`;
`jobs` = `base` → `templates/web` → `templates/jobs`; overlays after. A later
layer's file replaces an earlier one with the same path; nothing is patched.
A file `dot-x` becomes `.x`; `@@NAME@@`, `@@ID@@`, `@@OWNER@@`, `@@TITLE@@`,
`@@DESCRIPTION@@`, `@@KIT_VERSION@@` and `@@TEMPLATE@@` are filled in
(never in `pyproject.toml`, `uv.lock` or `package-lock.json`: the locks must
stay valid as they are).

## The agent's face

Every `web` and `jobs` app starts with an agent's face (NexPatch/infra plan
049, D345–D351): what agents bound to the app get besides its tools. A
layer's `pages.toml` declares it next to the pages (`[agent]`, `[[views]]`,
`[[provides]]`), and `nexpatch-app new` (app-kit 1.18.0 or newer) writes it
into the app's `app.toml`, each taken whole from the last layer that names
it:

| Template | `[agent]` | Views | Tools | In the code |
|---|---|---|---|---|
| `web` | state, guide | `state` | `latest_notes` (`effect = "read"`) | `@platform.state` counts the notes, `@platform.tool` reads them |
| `jobs` | state, guide | `state`, `job` | `start_example` (`effect = "change"`, a job) | `platform.job_tool`, `@platform.job_result`; the state comes from the jobs |
| `web --briefing` | guide | none | none | none yet |

`agent.md` is the guide (short part for every agent, long part as the tool
`guide`); `tests/test_agent.py` keeps the three in step, and `check --live`
in CI checks the running app's `/_app/agent`, state, tools and views.

## Two example roles

`web` and `jobs` apps start with two roles (NexPatch/infra plan 059,
D425–D433; app-kit 1.27.0 or newer), declared in the
layer's `pages.toml` and written into `app.toml` by `nexpatch-app new`:

| Role | `web` | `jobs` |
|---|---|---|
| `viewer` | the tool `latest_notes` | downloads a job's files |
| `editor` (includes `viewer`) | writes notes (the form and `POST /notes`); asks the agent in the app's window | starts, cancels, restarts and approves jobs; the tools `start_example` and `job_cancel`; asks the agent |

`tests/test_roles.py` tries each with and without the role while the rules
refuse. Who has a role is the installation's decision: the app's README has
the `[[apps.app.access]]` entries to copy into site.toml, and **apphost
refuses to deploy an app with roles without them**. An app replaces the two
with its own roles, or takes them out when everyone may do everything
(`base/AGENTS.md`, "Roles"). `page` and `--briefing` have none.

## Room, the look and the agent inside

The templates also declare how the kit draws them (NexPatch/infra plan 051,
D364–D370; the kit release that brings these parts or newer). `nexpatch-app
new` writes it into `app.toml` with the pages:

| Template | Pages (layout, icon) | `[look]` | The agent inside |
|---|---|---|---|
| `web` | `/` notes (`list`, `notebook-pen`) | `density = "comfortable"`, no artwork | none |
| `jobs` | `/` jobs (`list`, `list-checks`); `/jobs/{job_id}` (`workspace`) | web's | the agent window (the kit's, no key needed); "Ask for changes" on a finished job (`ask_button`), and `about_job` (`@platform.agent_about("job")`) tells the agent what the job is |
| `--frontend` | adds `/ui` (`page`, `app-window`) | as the template | as the template |
| `--briefing` | `/` today (`page`, `sun`) | web's | none (no state yet) |

No template names an artwork: an installation's pictures are its own, so
the glow stays until the app names one of its `[[brand.artwork]]`. No
template names an agent either (D367): the installation puts agents in the
app (`[[apps.app]] agents`, the lead first), and `platform.agents()` gives
them. The `jobs` template keeps `needs = ["database", "volume"]`: it
shows no agent until the app adds `"agents"` and gets the grant.

## The `jobs` template

A route queues a job (`jobs.create(kind, input, created_by)`); the worker,
started in the app's lifespan, claims it with `SELECT … FOR UPDATE SKIP
LOCKED`, runs its steps in order and writes the files into
`/data/jobs/<id>/`, which people download through the app behind the
sign-in. States: `queued`, `running`, `needs_review`, `done`, `failed`. One
job at a time by default (`JOBS_CONCURRENCY`, up to 4). A step runs on an
executor: `local` (Python, or a program such as FFmpeg if the image has it)
or `remote` (rendering and GPU work outside the app: not configured until
infra#972 decides it). The worker's heartbeat is the ready check `jobs`;
`app_jobs{state}` and `app_job_duration_seconds{kind,result}` are in
`/_app/metrics`.

## Releases and CI

CI ([templates.yml](.github/workflows/templates.yml)) generates every
variant (`page`, `web`, `jobs`, `web` + `frontend`, `jobs` + `frontend`,
`web` + `briefing`) with the released kit, runs `nexpatch-app check`, and for
containers `uv sync --locked`, ruff, the tests with a throwaway Postgres, the
image build, the image running read-only like apphost runs it, and
`nexpatch-app check --live` against it. Runners are GitHub-hosted only: this
repository is public.

release-please collects the Conventional Commits on `main`; merging its pull
request is the release. The release job then uploads
`app-template-<version>.tar.gz` (top folder `app-template-<version>/` with
`template.toml`, `base/`, `templates/`, `overlays/`) and its `.sha256`: what
`nexpatch-app new` downloads, and what infra unpacks at
`/opt/nexpatch/app-template` for Ada's offline sandbox.

How to change the templates: [CONTRIBUTING.md](CONTRIBUTING.md).

## New app repositories and NexPatch/app-ci

The app bridge (apphost) creates each new `NexPatch/app-<name>` repository
from [NexPatch/app-ci](https://github.com/NexPatch/app-ci), a GitHub template
that holds only a copy of `base/dot-github/` and `base/dot-githooks/` (the
agent that builds an app may not stage CI files itself). A change to either
folder here must be copied to app-ci in the same change: CI's lint job fails
while the two differ.
