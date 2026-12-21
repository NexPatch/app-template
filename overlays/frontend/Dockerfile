# syntax=docker/dockerfile:1
#
# The app's image, with its front end (--frontend: Vite + React, built in
# the node stage below into static files; no Node in the image). apphost
# (NexPatch/infra plan 023) runs it as uid 10001 with a read-only root file
# system, a tmpfs at /tmp and, if granted, /data.
#
# The labels apphost reads (ai.nexpatch.app.*, NexPatch app contract v3) come
# from app.toml: the build arguments APP_* are app.toml's values, and the build
# fails if they differ from it. CI fills them (NexPatch/app-kit's app.yml); by
# hand:
#
#   docker build $(uv run nexpatch-app labels --docker-args) -t app:local .
#
# Change app.toml, never this file, to rename the app or change what it needs.

FROM ghcr.io/astral-sh/uv:0.13.4@sha256:9f130421e930bfbdc563c00740466603f8723158e90297d07957c2294640262b AS uv

# python:3.12.16-slim (Debian), by digest.
FROM docker.io/library/python:3.12.16-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS base

# node:24.24.0-slim (Debian), by digest: only to build the front end.
FROM docker.io/library/node:24.24.0-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS frontend
WORKDIR /srv/app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend ./
# vite.config.js writes the static files to /srv/app/app/ui.
RUN npm run build

# --- the virtual environment and the checked app -----------------------------
FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1
WORKDIR /srv/app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

# week.toml only in briefing apps (infra plan 031), agent.md only in apps with
# an agent's guide (plan 049): the [l] and [d] make them optional.
COPY app.toml week.tom[l] agent.m[d] ./
COPY app ./app
COPY --from=frontend /srv/app/app/ui ./app/ui
COPY migrations ./migrations
ARG APP_NAME APP_PORT APP_HEALTH APP_NEEDS APP_CONTRACT APP_ID APP_OWNER APP_KIND APP_DESIGN APP_TEMPLATE \
    APP_TIER APP_REVIEW_BY APP_PERSONAL APP_PROVIDES APP_AGENT APP_VIEWS APP_LOOK APP_ROLES
# Build arguments are in RUN's environment: the kit compares them to app.toml.
RUN /opt/venv/bin/python -m nexpatch_app.config --check \
 && /opt/venv/bin/python -m compileall -q app \
 && rm pyproject.toml uv.lock

# --- the image ---------------------------------------------------------------
FROM base
ARG APP_NAME APP_PORT APP_HEALTH APP_NEEDS APP_CONTRACT APP_ID APP_OWNER APP_KIND APP_DESIGN APP_TEMPLATE \
    APP_TIER APP_REVIEW_BY APP_PERSONAL APP_PROVIDES APP_AGENT APP_VIEWS APP_LOOK APP_ROLES
ARG VERSION=0.0.0
ARG REVISION=unknown
ARG SOURCE=

COPY --from=build /opt/venv /opt/venv
COPY --from=build /srv/app /srv/app
WORKDIR /srv/app

# The read-only root: nothing writes here at run time (bytecode is compiled
# above); HOME and temporary files go to the /tmp tmpfs.
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    PORT=$APP_PORT \
    APP_VERSION=$VERSION \
    APP_REVISION=$REVISION

LABEL ai.nexpatch.app.name="$APP_NAME" \
      ai.nexpatch.app.port="$APP_PORT" \
      ai.nexpatch.app.health="$APP_HEALTH" \
      ai.nexpatch.app.needs="$APP_NEEDS" \
      ai.nexpatch.app.contract="$APP_CONTRACT" \
      ai.nexpatch.app.id="$APP_ID" \
      ai.nexpatch.app.owner="$APP_OWNER" \
      ai.nexpatch.app.kind="$APP_KIND" \
      ai.nexpatch.app.design="$APP_DESIGN" \
      ai.nexpatch.app.template="$APP_TEMPLATE" \
      ai.nexpatch.app.tier="$APP_TIER" \
      ai.nexpatch.app.review_by="$APP_REVIEW_BY" \
      ai.nexpatch.app.personal="$APP_PERSONAL" \
      ai.nexpatch.app.provides="$APP_PROVIDES" \
      ai.nexpatch.app.agent="$APP_AGENT" \
      ai.nexpatch.app.look="$APP_LOOK" \
      ai.nexpatch.app.views="$APP_VIEWS" \
      ai.nexpatch.app.roles="$APP_ROLES" \
      org.opencontainers.image.title="$APP_NAME" \
      org.opencontainers.image.source="$SOURCE" \
      org.opencontainers.image.version="$VERSION" \
      org.opencontainers.image.revision="$REVISION" \
      org.opencontainers.image.licenses="LicenseRef-NexPatch-Proprietary"

USER 10001:10001
EXPOSE $APP_PORT

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-I", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s%s' % (os.environ['PORT'], '/_app/health/live'), timeout=4)"]

CMD ["python", "-m", "app"]
