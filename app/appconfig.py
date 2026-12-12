"""Read and check ``app.toml``; print the image's labels from it.

Standard library only: the image workflow and the Dockerfile run this module
with a bare Python, before the app's dependencies exist.

    python3 -m app.appconfig                # the labels, one per line
    python3 -m app.appconfig --docker-args  # --build-arg flags for docker build
    python3 -m app.appconfig --build-args   # KEY=value lines (build-push-action)
    python3 -m app.appconfig --check        # the Dockerfile: APP_* build args = app.toml

The rules are the apps contract's (NexPatch/infra plan 023): apphost refuses
an image whose labels break them.
"""

from __future__ import annotations

import os
import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

APP_TOML = Path(__file__).resolve().parent.parent / "app.toml"

NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,29}$")
RESERVED_NAMES = frozenset({"www", "api", "mcp", "oauth2", "admin", "apps", "bridge"})
HEALTH_RE = re.compile(r"^/[A-Za-z0-9._~/-]*$")
NEEDS = ("database", "volume", "model")
KEYS = frozenset({"name", "port", "health", "needs"})


class AppTomlError(ValueError):
    """app.toml breaks a rule of the apps contract."""


@dataclass(frozen=True)
class AppConfig:
    name: str
    port: int
    health: str
    needs: tuple[str, ...]

    def labels(self) -> dict[str, str]:
        """The labels apphost reads from the image."""
        return {
            "ai.nexpatch.app.name": self.name,
            "ai.nexpatch.app.port": str(self.port),
            "ai.nexpatch.app.health": self.health,
            "ai.nexpatch.app.needs": ",".join(self.needs),
        }

    def build_args(self) -> dict[str, str]:
        """The Dockerfile's build arguments that become the labels."""
        return {
            "APP_NAME": self.name,
            "APP_PORT": str(self.port),
            "APP_HEALTH": self.health,
            "APP_NEEDS": ",".join(self.needs),
        }


def parse(data: dict) -> AppConfig:
    """Check a parsed app.toml and return it as an AppConfig."""
    unknown = sorted(set(data) - KEYS)
    if unknown:
        raise AppTomlError(f"unknown keys {unknown}; app.toml has only {sorted(KEYS)}")

    name = data.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise AppTomlError(
            f"name {name!r}: lowercase letters, digits and '-', 2 to 30 characters, "
            "starting with a letter"
        )
    if name in RESERVED_NAMES:
        raise AppTomlError(f"name {name!r} is reserved: {sorted(RESERVED_NAMES)}")

    port = data.get("port", 8000)
    if isinstance(port, bool) or not isinstance(port, int) or not 1024 <= port <= 65535:
        raise AppTomlError(f"port {port!r}: a number from 1024 to 65535 (the app is not root)")

    health = data.get("health", "/healthz")
    if not isinstance(health, str) or not HEALTH_RE.match(health):
        raise AppTomlError(f"health {health!r}: a path such as '/healthz'")

    needs = data.get("needs", [])
    if not isinstance(needs, list) or not all(isinstance(n, str) for n in needs):
        raise AppTomlError(f"needs {needs!r}: a list such as ['database', 'model']")
    wrong = [n for n in needs if n not in NEEDS]
    if wrong:
        raise AppTomlError(f"needs {wrong}: only {list(NEEDS)} exist")
    if len(set(needs)) != len(needs):
        raise AppTomlError(f"needs {needs}: each one once")

    # A fixed order, so the label does not change when the list is reordered.
    return AppConfig(
        name=name, port=port, health=health, needs=tuple(n for n in NEEDS if n in needs)
    )


def load(path: Path = APP_TOML) -> AppConfig:
    """Read and check app.toml."""
    try:
        with path.open("rb") as f:
            data = tomllib.load(f)
    except FileNotFoundError:
        raise AppTomlError(f"{path} is missing") from None
    except tomllib.TOMLDecodeError as e:
        raise AppTomlError(f"{path} is not valid TOML: {e}") from None
    return parse(data)


def check_build_args(config: AppConfig, env: dict[str, str]) -> list[str]:
    """Differences between the APP_* build args in ``env`` and app.toml."""
    problems = []
    for key, want in config.build_args().items():
        got = env.get(key, "")
        if got != want:
            problems.append(f"{key}={got!r}, app.toml says {want!r}")
    return problems


def main(argv: list[str]) -> int:
    mode = argv[0] if argv else "--labels"
    try:
        config = load()
    except AppTomlError as e:
        print(f"app.toml: {e}", file=sys.stderr)
        return 1

    if mode == "--labels":
        for key, value in config.labels().items():
            print(f"{key}={value}")
    elif mode == "--build-args":
        for key, value in config.build_args().items():
            print(f"{key}={value}")
    elif mode == "--docker-args":
        print(" ".join(f"--build-arg {k}={v}" for k, v in config.build_args().items()))
    elif mode == "--check":
        problems = check_build_args(config, dict(os.environ))
        if problems:
            print("The image's labels would not match app.toml:", file=sys.stderr)
            for p in problems:
                print(f"  {p}", file=sys.stderr)
            print(
                "Build with the arguments from app.toml:\n"
                "  docker build $(python3 -m app.appconfig --docker-args) -t app:local .",
                file=sys.stderr,
            )
            return 1
        print(f"app.toml and build args agree: {config.name}")
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
