# Agents

This repository holds the **templates** NexPatch apps are made from
(NexPatch/infra plan 036, D248–D252); it is not an app. Read
[README.md](README.md) first.

- **Building an app?** Don't work here. Make the app with
  `nexpatch-app new <name> --owner <person> --template page|web|jobs`
  and follow the AGENTS.md *in the app*. Choose the template by what the app
  needs: no state → `page`; records and screens → `web`; slow work, files,
  several steps → `jobs`; `--frontend` only for studio-like screens.
- **Is it an app at all?** The skill knows how, the sandbox does the heavy
  work, a tool is the action, the connection decides who may use it, and the
  app keeps the result and gets the person's yes
  (NexPatch/infra plan 054, D381). An app is right when a result must last,
  be approved or be shown to people, or the work is longer than one command;
  know-how alone is a skill. See [Where work belongs](https://github.com/NexPatch/infra/blob/develop/docs/where-work-belongs.md).
- **Changing a template?** Each layer is a folder of files as they land in
  the app (`dot-x` → `.x`, `@@NAME@@` and the other placeholders filled in).
  A later layer replaces a whole file of an earlier one; there is no patching.
  So:
  - shared files go in `base/`; a file only one template needs goes in that
    template's folder; an overlay replaces as little as it can;
  - `base/pyproject.toml`, `base/uv.lock` and the front end's
    `package-lock.json` hold **no placeholders** (the locks must stay valid).
    After a dependency change, `uv lock` in a copy of `base/` and commit both;
  - everything every app needs belongs in app-kit, not here: contract,
    endpoints, brand, sign-in, database, model, agents;
  - example code stays short; comments say why;
  - an example that changes something needs a role (`[[role]]` in the layer's
    `pages.toml`) and a test that is refused without it (plan 059);
  - check each variant you touched as CI does ([CONTRIBUTING.md](CONTRIBUTING.md)).
- Never add self-hosted runners to `.github/workflows/`: the repository is
  public. `base/dot-github/` is the *apps'* CI, not this repository's.

The process is NexPatch's
[way of working](https://github.com/NexPatch/infra/tree/develop/docs/way-of-working),
in particular its Coding agents rules: branch from `develop`, open a pull
request into `develop`, never push to `develop` or `main`.
