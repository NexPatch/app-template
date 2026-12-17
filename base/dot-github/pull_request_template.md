## What

## Why

## How it was verified

<!-- uv run ruff check . && uv run pytest; what you tried in the browser (locally, or on
<app>.apps.nexpatch.ai after the deploy). Built by an agent? Say which one and from which request. -->

## Apps people love (review)

<!-- What nexpatch-app check cannot see, from NexPatch/app-kit contract/UX.md. Tick what
holds for the pages this change touches; write "n/a" after a line that does not apply. -->

- [ ] **N1, N2** The change serves the app's one job; each page has one purpose, one `<h1>` and a title that matches the link to it.
- [ ] **N5, N6** Back and reload are safe (a POST answers 303; doing it again changes nothing); nothing the platform or an earlier step knows is asked again.
- [ ] **N7** Everything works by keyboard; nothing only on hover.
- [ ] **F2, F5** Work over about 10 s has its own page with named steps; every finished action ends on a page that says what happened and what comes next.
- [ ] **F4, F6** A wrong form keeps the input and says at the field what to fix; every list says why it is empty and offers the first action.
- [ ] **L2, L3, L4, L5** No welcome text or hint that repeats a label; rare things behind `<details>`; no dialog for routine work; no navigation besides the shell and the side bar from `[[pages]]`.
- [ ] **A1–A5** With an agent: one sentence before the start on what it does and how long it takes; next to the result, what to check; a failure offers a way on; what leaves our systems waits for a person's approval naming action, target and effect; uncertainty in words, never a percentage.

### The frame (plan 045)
- [ ] Every page is declared in `app.toml` `[[pages]]` (path, words, layout); new pages via `nexpatch-app page add`
- [ ] Every page extends its kit layout (`nexpatch/layouts/<layout>.html`); a front end is served by `platform.front_end`
- [ ] No top bar, footer, side bar or `app_nav` of its own; `nexpatch-app check` shows no `UX S` warning
