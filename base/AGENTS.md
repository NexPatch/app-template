# Agents

You are building a **NexPatch hosted app**: a small web app at
`https://<name>.apps.nexpatch.ai` that people open in the browser after
signing in. Read this file to the end before you write code. What the app is:
[README.md](README.md). Why it works this way: NexPatch/infra plan 023
(D155–D164), plan 030 (the app contract and the kit, D203–D206), plan 036
(the templates, D248–D252) and plan 037 (contract v3: owner, tier, tools
between apps, data rules, D253–D258). The whole contract is the kit's
`contract/CONTRACT.md`. This app was made from the template `@@TEMPLATE@@`
of NexPatch/app-template.

## Where work belongs

The skill knows how, the sandbox does the heavy work, a tool is the action,
the connection decides who may use it, and the app keeps the result and gets
the person's yes (NexPatch/infra plan 054, D381). For this app:

- A result that must last, wait for a person's yes or be shown to people
  belongs in the app (its database or volume, its review page).
- Work longer than a few minutes is a job (`jobs` template), never a
  long request or a background process in the sandbox.
- Files come and go by reference, never through the model: the kit's
  handoff comes with plan 054 step 4 (D382).

More: [Where work belongs](https://github.com/NexPatch/infra/blob/develop/docs/where-work-belongs.md).

## The stack is fixed

Python 3.12 with exactly the packages in `pyproject.toml` and `uv.lock`:

| Package | For |
|---|---|
| nexpatch-app (the kit, NexPatch/app-kit) | the contract check, the platform's helpers, the design, test fixtures |
| FastAPI, uvicorn | routes and the server |
| Jinja2 | HTML pages, rendered on the server (`app/templates/`) |
| psycopg 3 | Postgres (`needs = ["database"]`) |
| httpx | the model (`needs = ["model"]`), and the tests |
| pytest, ruff | tests and lint (not in the image) |

**You cannot install anything else**, and you must not add a package to
`pyproject.toml`: the sandbox has no internet, and a reviewer refuses new
packages. The Python standard library is fine. Some things that follow:

- Forms: use `await platform.read_form(request)`. FastAPI's `Form(...)` needs
  python-multipart, which is not in the stack.
- **The app agrees to the style kit** (`design = "nexpatch/1"`; the kit's
  CONTRACT.md, "The style kit"). No CDN, no web fonts, no JavaScript
  framework. Plain HTML and CSS: every page extends the kit's
  `nexpatch/base.html`, which brings the company style (the style guide at
  `/_brand/guide.md`: dark first, Space Grotesk headings with H2 in
  capitals, Inter text, mono labels, 2 px corners, glass `.card`s) and the
  platform's header and footer, the same as home's. Use the kit's classes
  (headings, `.card`, `.muted`, `.error`, `.small`, `.label`, `.badge`,
  forms, buttons with one accent action and `.secondary`, `ul.list`,
  tables, `.state-working`/`-needs`/`-done`). Put only layout the app adds in
  `app/static/style.css`, with the brand's tokens (`var(--np-accent)`,
  `var(--np-radius)`, `var(--np-font-mono)`, ...): `nexpatch-app check`
  refuses a colour value, a font by name, `@font-face`, an outside import,
  a corner of the app's own and a `<header>` of its own. A little vanilla
  JavaScript in `app/static/` where it really helps.
- **One frame, declared pages** (NexPatch/infra plan 045). The top bar, the
  Apps menu, the person's menu, the side bar and the footer are the
  platform's, drawn by the kit (`nexpatch/base.html`); never a `<header>`,
  `<footer>`, side bar or `app_nav` of the app's own. **Declare every page in
  `app.toml`** (`[[pages]]`: `path`, `words`, `layout`, optional `group`,
  `groups`, `nav = false`; `[nav] groups` for the side bar's headings): the
  kit builds the side bar, marks the current page and writes each page's
  `<title>` from them. **Add a page with `nexpatch-app page add /posts
  --layout list --words posts --group work`**: it writes the entry, the
  route, the page on its layout, the words and a test. Each page extends
  one of the kit's layouts, `nexpatch/layouts/page.html`, `list.html`,
  `form.html`, `detail.html`, `job.html`, `gallery.html` or `workspace.html`
  (see "Pages and layouts" below).
  The page's Content-Security-Policy allows only the app's own files: inline
  `<script>` and `style="..."` attributes do not work. Put them in
  `app/static/`.
- Async tests: `@pytest.mark.anyio` (the kit sets `anyio_backend`).

## Start

1. **Describe the app** in `app.toml` (contract v3):
   - `name = "offers"`: lowercase letters, digits and `-`, 2 to 30
     characters, starting with a letter; not `www`, `api`, `mcp`, `oauth2`,
     `admin`, `apps`, `bridge` or `preview`. The app will be at
     `offers.apps.nexpatch.ai` and its repository `NexPatch/app-offers`. The
     name must be the one you pass to `propose_app`.
   - `id`: `nexpatch-app new` gave the app its own. Never change it.
   - `owner`: the Keycloak username of the **person who asked** for the app
     (a person, not a group). They are accountable for it.
   - `title` and `description`: one line each, for people (home tile, page title).
   - `tier`: leave `"internal"`. Only a person makes an app `"showcase"`
     (shown to customers).
   - `review_by`: the day the owner confirms the app is still needed, at most
     183 days ahead; `nexpatch-app new` set it 180 days out. Leave it.
   - `[data]`: `personal = true` if the app stores anything about a person
     (names, addresses, what someone wrote); then also write the two data
     handlers (below). `owns`: what this app is the source of truth for, in a
     few words. `reads_from`: shared data it reads instead of copying
     (`"nexana:customers"`, `"keycloak:people"`, `"drive"`, `"app:<app>"`).
     Never copy customers, people or documents into the app's own tables.
2. **Say what it needs** in `app.toml`, and only that:

   | `needs` | The app gets | Read it with |
   |---|---|---|
   | `"database"` | a Postgres database of its own | `platform.connect()` |
   | `"volume"` | a persistent folder `/data` | `platform.data_dir()` |
   | `"model"` | the company model through the platform's relay | `await platform.llm_chat(messages)` |
   | `"agents"` | AgenticOS agents a person named in site.toml (`agents = [...]`), through the relay | `await platform.run_agent(name, prompt)` |

   **A person must grant each need** in the installation's `site.toml`
   before the app can be deployed. An app an agent built starts narrow:
   signed-in staff only, no public paths and no model. If the app needs the
   model or a public page, say so in the summary of your proposal; a person
   decides.
3. Leave `contract`, `kind`, `template`, `design`, `port` and `tier` as they are.

## What the platform gives the app

Use the kit's helpers (`from nexpatch_app import platform`); don't read
headers, files or variables yourself. `platform.setup(app)` in `app/main.py`
already gives the app `/_app/health/live`, `/_app/health/ready`, `/_app/metrics`, `/.well-known/nexpatch-app` and `/_kit/`.

- **Who is signed in:** `platform.current_user(request)` returns a `User`
  (`name`, `email`, `groups`) or `None`. It comes from the headers
  `X-Auth-Request-User`, `X-Auth-Request-Email` and `X-Auth-Request-Groups`,
  which the platform's gate sets after Traefik has removed any the browser
  sent. Trust them and nothing else: never take a person's identity from a
  form field, a query parameter or a cookie. On public paths (only those
  `site.toml` lists, such as `/i/`) the headers are absent and the user is
  `None`. `platform.require_user` is a dependency that answers 401 instead.
- **The database:** `with platform.connect() as conn:`. Leaving the block
  commits. Write routes that use the database as `def`, not `async def`
  (FastAPI runs them in a thread). Always pass values as parameters:
  `conn.execute("SELECT * FROM notes WHERE id = %s", (note_id,))`, never an
  f-string.
- **Tables:** add `migrations/0001_<what>.sql`, `0002_...` and so on. They run
  in order when the app starts and each runs once (the kit's `nexpatch_app.db`). Never change
  a migration that was released: add a new one.
- **The model:** `await platform.llm_chat([{"role": "user", "content": "..."}])`
  returns the answer as text, or raises `platform.ModelError`; show a short
  message to the person then. Keep prompts short; the model is shared.
- **Agents:** `platform.agents()` lists the agents the installation put in
  the app (site.toml `[[apps.app]] agents`), the lead first: `name`,
  `slug`, `role`, `portrait`. **Never name one in code, words or tests**
  (NexPatch/infra plan 051, D367): the installation chooses them.
  `await platform.run_agent(lead.name, question, user=user.display)` asks
  one and waits for its answer (`answer.output`), with the agent's own
  knowledge and tools; it raises `platform.AgentError` (`.status` 403: that
  agent is not granted to this app). Pass `user` from
  `platform.current_user`, and `conversation=answer.conversation` to go on
  in the same chat. Use an agent when the app needs what the agent knows or
  can do; use the model for plain text work.
- **Files:** the root file system is read-only. Write only to `/tmp`
  (lost on restart) and, with `volume`, to `platform.data_dir()`.
- **Tools for other apps** (only if the person asked for one): an exact,
  repeated exchange with another app goes through a **tool**, not an agent.
  `@platform.tool("name", "one line")` on a function typed with a Pydantic
  input and output model, the same name in `[[provides]]` in app.toml, and
  in a role's `tools` (the `web` template's `latest_notes` is an example). To call another app's tool:
  `await platform.call_tool("<app>", "<tool>", {...}, user=user)`; a person
  grants it in site.toml (`uses = ["<app>:<tool>"]`).
- **Personal data:** with `[data] personal = true`, register
  `platform.data_export(fn)` (`fn(email)` returns every record about that
  person as a list of dicts) and `platform.data_delete(fn)` (deletes them and
  returns how many). `nexpatch-app check` fails without them.
- **Your own health checks and metrics:** `platform.add_check("name", fn)`
  adds a check to `/_app/health/ready` (`fn` returns None when fine, else a
  short reason without secrets); `platform.metrics.counter("app_offers_sent_total", "...")`
  (also `.gauge`, `.histogram`) adds a metric. Labels hold fixed words, never
  names, addresses or what people typed.

## The agent's face: what agents get from the app

An app is work an agent can hand off (NexPatch/infra plan 049, D345–D351):
its data and logic stay in the app, an agent in the chat brings judgement,
and the person sees the result in the chat. The template starts every app
with one; keep it true as the app grows. All of it is in `app.toml` and the
kit serves it (the kit's CONTRACT.md, "The agent's face"):

- **State** (`[agent] state = true`): `GET /_app/state` and the tool `state`
  answer what waits in the app: `summary` (one line), `attention` (what needs
  a person: `title`, `why`, `href` a path of the app, `since`) and `counts`
  (at most 10 numbers). Write it in `app_state()` with `@platform.state` in
  `app/main.py`; a `jobs` app gets it from its jobs without code. **No
  personal data**: titles of work and numbers, never names or what people
  wrote (D350).
- **Guide** (`[agent] guide = "agent.md"`): `agent.md` in the app's folder.
  The short part, before the first line that is exactly `---`, at most 2,000
  characters, goes to every agent bound to the app with its tools: what the
  app is for, when to use which tool, its rules. The long part (procedures,
  an example per tool) is the tool `guide`. Change it with every tool you add.
- **Effect** on every `[[provides]]` tool: `effect = "read"` (nothing
  changes), `"change"` (the app's own data, which it can undo) or
  `"outside"` (something leaves our systems: a mail, a post, a payment, a
  file in Drive). An agent's call to an `outside` tool, or one that does not
  say, waits for a person. Be honest: the review checks it.
- **Jobs for long work**: a tool that takes longer than a few seconds starts
  a job: `job = "<kind>"` and `view = "job"` in its `[[provides]]` entry,
  and `platform.job_tool(name, description, InputModel)` in the code. It
  answers at once; the kit adds `job_status` and `job_cancel`, and
  `@platform.job_result` adds what the chat shows of a finished job
  (`text`, `media`). Something to publish stops at `needs_review`
  (`review=True`) and **a person approves it in the app**, never the agent.
- **Views** (`[[views]]`): what the chat draws with a tool's answer. Use the
  kit's layouts (`card`, `table`, `state`, `job`, `media`); the view with
  layout `job` is named `job`. An own view (`template = "app/views/x.html"`)
  only if the person asked for one.

Test it in `tests/test_agent.py` (the kit's `testing.render_view` draws a
view as the chat does). Which agents use the app is a person's decision in
site.toml (`used_by`), not the app's.

## Roles: who may do what

An app says which roles it has and what each may do; the installation's
`site.toml` says who has them (NexPatch/infra plan 059, D425–D433; the kit's
CONTRACT.md, "Roles"). The template starts with two examples, `viewer` and
`editor`: replace them with what this app needs.

- **Decide the roles before you write code**, with the person who asked: who
  only looks, who changes, who approves? Most apps need two or three, at most
  six are allowed. Everyone may do everything? Then take out every `[[role]]`,
  `[agent] role`, the checks in the code and `tests/test_roles.py`.
- **`[[role]]` in `app.toml`:** `id`, `title` and `description` (German and
  English, in words a person understands), `includes`, `tools`, and
  `people_only = true` for what only a person may do, such as approving. Every
  `[[provides]]` tool is named by at least one role, or the check fails.
- **Every route that changes something** takes the role:
  `Depends(platform.require_role("editor"))`. **Every button** for it is drawn
  only with `{% if may(user, "editor") %}`; that hides, it protects nothing.
  Say instead who may do it: `role_info("editor").title`.
- **A tool** is refused by the kit to an agent without a role that names it.
  For a part that needs more: `platform.need_role(call, "editor")`.
- **`[agent] role`** says who may ask the agent in the app's window; without it
  nobody gets the window. On a job's page, Cancel, Start again and Dismiss are
  for a role that names the tool `job_cancel`.
- **Test with and without the role** (`tests/test_roles.py`, the kit's fixture
  `access`).
- **Never decide by a person's name or group in code.** Say in the proposal
  which groups and agents should have which role: a person writes it into
  site.toml (README.md, "Roles"), and without it the app does not deploy.

## Room, the look and the agent inside

The agent's face brings the app into the chat; this brings the agent and the
company's look into the app (NexPatch/infra plan 051, D364–D370). The kit
draws all of it; `app.toml` only declares:

- **Room** (D364, D366). The frame is the whole window up to the kit's cap,
  the same in every app; never size it (S7). Each page's layout follows its
  purpose (see "Pages and layouts"): records on `list`, a form on `form`,
  templates, pictures or videos on `gallery`, the work a person shares with
  the agent on `workspace`. Parts side by side go in `<div
  class="np-grid">`; a section starts with `section_head(title, text)`.
- **The look** (D365). `[look] density = "comfortable"` (or `"compact"`
  for tables of many rows) and, once the app knows its picture, `artwork =
  "<key>"`: one of the installation's `[[brand.artwork]]`, shown under
  glass at the top of the overview with its credit. `icon = "<name>"` on a
  `[[pages]]` entry puts the page's line icon in a tile. No picture, colour
  or font of the app's own, and nothing decorative moves (L6).
- **The agent panel** (D368). `[agent] panel = true` (it needs `state =
  true`) shows, on the overview and on `workspace` pages, the lead agent's
  face, name and role, what it does now (from the app's jobs), what waits
  for a person, and an Ask box. The app needs `"agents"` in `needs` and the
  installation's grant; without them the panel stays empty.
- **Ask on the work.** `ask_button("<kind>:<id>", say.ask_changes)` from
  `nexpatch/ui.html` on an item hands it to the agent. A hook tells the
  agent what the item is: `@platform.agent_about("<kind>")` on a function
  that takes the id and returns `platform.About(title, context, href)`, or
  `None` when there is no such item (the `jobs` template's `about_job`).
  The context is plain text that everyone in the app may read: the thread
  is the app's (D350), so no personal data and no secrets. What the agent
  changes goes through the app's own tools, and its answer is a draft a
  person accepts.

`nexpatch-app check` warns (D370; errors from 2027-02-01) when a `gallery`
or `workspace` page does not fill its blocks, `panel` comes without
`state`, or (`check --live`) `artwork` names a picture the installation
does not have.

## Template `jobs`: slow work, files, several steps

If the app has `app/kinds.py`, work that takes longer than a page load runs
as a **job** of the kit's queue (`from nexpatch_app import jobs`): a row in
the table `jobs` (state `queued`, `running`, `needs_review`, `done` or
`failed`), run by the kit's worker inside the app. The queue is the kit's;
don't copy or change it.

- A kind of job is a list of steps in `app/kinds.py`. A step is a Python
  function (`run=`) or a program (`command=`, for example FFmpeg if the image
  has it), and writes its files into the job's folder
  (`platform.data_dir() / "jobs" / <id>`). People download them through the
  app, behind the sign-in. Name each kind and step in `app/words.py`
  (`job_<kind>`, `step_<name>`). A step that knows why it failed raises
  `jobs.Failure("<word>")`: the person reads that word, the detail goes to the
  log.
- Start a job with `jobs.create(kind, input, created_by)`; never run slow work
  in a route. The job's page is the kit's (`nexpatch/job.html`: the state in
  words, the step that runs now, *Start again* after a failure, the files,
  the log); the app fills its blocks `result` (what the job made) and
  `decision` (the approval, with `decision()` from `nexpatch/ui.html`), and
  passes `typical=jobs.typical(job.kind)` ("This usually takes 2–4 minutes")
  and `cancel_url` (*Cancel job*, a route calling `jobs.cancel`).
- One job at a time by default (`JOBS_CONCURRENCY`). The app has 1 GiB and 1
  CPU: rendering, GPU work and anything heavy goes to `executor="remote"`,
  which is not configured yet (infra#972) and fails such a step with that
  reason.

## Pages and layouts

The kit's layouts give every app the same anatomy (the kit's README, "The
frame"). Fill their blocks; don't draw the parts yourself:

| Layout | For | Blocks | Context |
|---|---|---|---|
| `page` | an overview, a text | `heading`, `action` (the one primary action), `body` | |
| `list` | records, projects, jobs | `heading`, `action`, `filters`, `list`, `empty` | `items` (empty: the empty state), `empty_text`, `empty_href`, `empty_label` |
| `form` | create and change | `heading`, `intro`, `fields`, `submit` | `errors`, `form_action`, `submit_label`, `submit_busy`, `cancel_url` |
| `detail` | one record | `heading`, `state`, `facts` (`<dt>`/`<dd>`), `actions`, `history` | `state` |
| `job` | work over 10 s | the kit's job page (`nexpatch/job.html`) | see the jobs template |
| `gallery` | templates, a library, pictures, videos | `heading`, `action`, `cards` (posters in a grid), `empty` | `items` |
| `workspace` | where a person and the agent work on one thing | `heading`, `work`, `panel` (`agent_panel()` from `nexpatch/ui.html`); a job's page extends the kit's `nexpatch/job.html`, which sits on it (`result`, `decision`, `panel`) | see the jobs template's `job.html` |

`heading` defaults to the page's words from `[[pages]]`. A side bar entry
that lists things known only at run time (a project's sub pages) comes from
a function: `@platform.nav_children("/projects")` returning `(label, href)`
pairs. `groups = ["admins"]` on a page only hides its link; the route still
checks access (`platform.require_role`, or `require_user` in an app without roles). `nexpatch-app
check` warns (`UX S1`–`S5`) when a page route is not declared, a declared
path has no route, a page's words lack German or English, a page does not
extend its layout, or the app draws a frame of its own; from 2027-02-01
these are errors.

## Option `--frontend`: a React front end

If the app has `frontend/` (Vite and React), it is built into static files
when the image is built and served at `/ui/` by `platform.front_end`, inside
the platform's frame: the top bar, side bar and footer are drawn on the
server and the front end mounts in `<div id="root">` (declared in `app.toml`
as the page `/ui`). Never a header, footer or menu of the front end's own;
there is no Node at run time.
Use it only for screens that need it (previews, timelines, drag and drop);
everything else stays a Jinja page. The front end talks to the app's own
JSON routes (`fetch("/api/...")`); the same rules apply: no CDN, no outside
address, no inline scripts.

## Apps people love

Every page follows the kit's UX standard, `contract/UX.md` of
NexPatch/app-kit (rules N1–N8, F1–F7, L1–L7, A1–A5): the app **feels
natural**, **gives feedback** and is **simple and lean**. `nexpatch-app check`
warns (`warning: UX <rule>`) about what it can see; a person checks the rest
with the pull request checklist. The kit's building blocks do most of it,
and this template already uses them:

- **Words** (N4): every word on a page is `{{ say.<key> }}` from
  `app/words.py`, in German and English with the same keys; the
  installation's language (`NEXPATCH_LANGUAGE`) picks one. German says "Sie".
  Buttons say verb and noun ("Notiz speichern", "Save note"), never OK,
  Submit or Absenden. The kit has the words for states, errors and busy
  buttons; use the same key in `app/words.py` to say it differently.
- **Times** (N8): `{{ moment | when }}` or `| day`, in the company's time
  zone and the language's format; never `strftime` in a page.
- **Feedback** (F1–F4): a form that posts has `data-np-busy`, and its button a
  `data-np-busy-label` (`/_kit/forms.js`: the button says it is working and
  takes no second click). Work over about 10 seconds is a job with its own
  page. States are `state_badge(state)` from `nexpatch/ui.html`, never the raw
  word. A wrong form comes back with status 400: `error_summary(errors)` at
  the top, the message at the field (`field(..., error=...)`), the input
  kept. A person never sees JSON: `platform.setup(..., words=WORDS)` gives
  error pages, and a route raises `platform.PageError(404)`.
- **Lean** (L1–L7): one accent button per view, the rest `.secondary` or
  links; every list has an `empty(...)` state that says why and what to do
  first; no welcome text, no hint that repeats its label; rare things go
  behind `<details>`; at most five fields per form step.
- **Agents** (A1–A5): before the start, one sentence on what the agent does
  and how long it takes; next to its result, what to check; anything that
  leaves our systems waits for a person's `decision(...)`, which names the
  action, the target and the effect.

## Rules

- **No network at run time** except the model and the agents through the
  platform's relay (`LLM_BASE_URL`, `AGENTS_URL`). The app
  has no internet: no outside APIs, no downloads, no links to scripts,
  styles or fonts elsewhere.
- **No secrets in code**, tests, templates or log lines. The database
  password and the model key arrive as files; never print them.
- **Escape what people type.** Jinja escapes by default: never use `|safe` or
  `Markup` on it.
- **Forms post to the app itself** with `method="post"`, and the handler uses
  `platform.read_form`, which refuses posts from other sites. After a
  successful post, redirect (303) to a page.
- **Write tests** for every route and every rule you add (`tests/`). Use the
  `client` fixture in `tests/conftest.py` and the kit's `signed_in`; fake the
  model with `httpx.MockTransport` and the kit's `model_env` fixture (pass
  `transport=` to `platform.llm_chat`), and the agents with the kit's
  `agents_env` fixture and `FakeAgents` (pass its `transport` to
  `platform.run_agent`); database tests take the kit's
  `database_url` fixture (they are skipped where no test database
  exists, as in your sandbox, so keep the logic you can test without one in
  plain functions).
- **Keep it small.** A few routes, a few templates, one stylesheet. A person
  reviews every line; a small app is reviewed and merged sooner.
- **Don't change** the Dockerfile, `.github/`, `.githooks/` or
  `pyproject.toml` unless the person asked you to, and never the kit's files.
  Change `app.toml`, `agent.md`, `app/main.py`, `app/words.py`,
  `app/templates/`, `app/static/`, `migrations/`, `tests/`, the README's
  first lines (what this app is) and, where they exist, `app/kinds.py` and
  `frontend/src/`.

Before you hand it in, all of these pass:

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
uv run nexpatch-app check
```

## Hand it in

In the sandbox, the app's folder is `/workspace/<name>`. Stage it with the
app bridge (it is the only address the sandbox reaches), leaving out what is
built locally and `.github/` (CI is not the agent's to change):

```bash
tar czf - -C /workspace/<name> \
    --exclude=./.github --exclude=.git --exclude=.venv --exclude=__pycache__ \
    --exclude=.pytest_cache --exclude=.ruff_cache . \
  | curl -sS --data-binary @- -H 'Content-Type: application/gzip' http://bridge:8090/stage
```

It answers `{"stage_id": "...", "files": n}`. The bridge refuses more than
20 MiB or 2000 files, a file over 2 MiB, links, `.git/` and `.github/`. It
lays what you stage on top of the repository's `main`: a file you leave out
stays, a file you stage replaces it. Then call the
tool **`propose_app(app, stage_id, title, summary)`**: `app` is the name in
`app.toml`, `title` a Conventional Commit (`feat: track our offers`),
`summary` what the app does, for whom, which needs it asks for and why. The
bridge creates `NexPatch/app-<name>` if it does not exist (with only the CI
and hooks of app-template's base, so stage the whole app, `uv.lock`
included) and opens a pull request into `main`; give the person its address.

What happens next is up to people:

1. A person reviews the pull request and merges it, or asks for changes
   (you then propose again: a new pull request on the same repository).
2. CI builds the image; a release gives it a version.
3. A person adds the app to `site.toml`. **The first deploy is staff only**,
   without public paths or the model.
4. A person asks the ops agent to deploy it; every deploy needs their
   approval.

## People and coding agents working in this repository

The process is NexPatch's
[way of working](https://github.com/NexPatch/infra/tree/develop/docs/way-of-working),
in particular its Coding agents rules, with `main` as the integration
branch here: branch from `main`, open a pull request into `main`, never push
to `main` ([CONTRIBUTING.md](CONTRIBUTING.md)).
