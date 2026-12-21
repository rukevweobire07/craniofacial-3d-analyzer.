"""
The Landmark Studio builds one checkbox per group the server defines.
Each checkbox starts from the page's group options, so those options must
contain every group, or the box shows unticked while its points are drawn.

This runs the real overlay.js in Node. It is skipped when Node is not
installed, because the app itself does not need Node.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from backend.app import definitions

OVERLAY = Path(__file__).resolve().parents[2] / "frontend" / "js" / "overlay.js"

SCRIPT = """
const mod = await import(process.argv[1]);
const defs = JSON.parse(process.argv[2]);
console.log(JSON.stringify(mod.defaultGroups(defs)));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node is not installed")
def test_every_server_group_starts_ticked():
    payload = json.dumps({"groups": definitions.GROUPS})
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, OVERLAY.as_uri(), payload],
        capture_output=True, text=True, timeout=30,
    )
    assert run.returncode == 0, run.stderr

    groups = json.loads(run.stdout)
    assert set(groups) == set(definitions.GROUPS)
    assert all(value is True for value in groups.values())
