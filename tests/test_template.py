"""app-template is the output of the kit's `nexpatch-app new` (infra plan 030,
B2): every file the kit writes for this app.toml is here, byte for byte.
After a kit update, regenerate the files from the kit (NexPatch/app-kit
README, "Start an app") rather than editing them. Skipped in an app made
from the template, whose files are its own."""

from pathlib import Path

import pytest
from nexpatch_app import cli
from nexpatch_app import config as appconfig

ROOT = Path(__file__).resolve().parent.parent
CONFIG = appconfig.load(ROOT / "app.toml")


@pytest.mark.skipif(CONFIG.name != "template", reason="an app made from the template")
def test_the_template_is_the_kits_output():
    differ = [
        rel
        for rel, data in cli.skeleton_files(CONFIG).items()
        if not (ROOT / rel).is_file() or (ROOT / rel).read_bytes() != data
    ]
    assert not differ, f"differs from `nexpatch-app new`: {differ}"
