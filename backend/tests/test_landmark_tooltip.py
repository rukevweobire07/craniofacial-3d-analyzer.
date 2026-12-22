"""
The Studio tooltip names the landmark under the pointer and says how far its
position can be trusted. Runs the real overlay.js in Node (no browser needed).
Skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from backend.app import definitions

OVERLAY = (Path(__file__).resolve().parents[2] / "frontend" / "js" / "overlay.js").as_uri()

SCRIPT = """
const mod = await import(process.argv[1]);
const defs = JSON.parse(process.argv[2]);
const cases = JSON.parse(process.argv[3]);
console.log(JSON.stringify(cases.map((c) => mod.landmarkTipText(c, defs))));
"""

DEFS = {
    "landmarks": definitions.landmark_table(),
    "status_labels": definitions.STATUS_LABELS,
}


def tips(cases, defs=DEFS):
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, OVERLAY, json.dumps(defs), json.dumps(cases)],
        capture_output=True, text=True, timeout=30,
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_every_named_landmark_shows_its_status():
    table = definitions.landmark_table()
    cases = [{"index": l["index"], "label": l["label"]} for l in table]

    for landmark, text in zip(table, tips(cases)):
        status = definitions.STATUS_LABELS[landmark["status"]]["label"]
        assert text == f"Landmark {landmark['index']}: {landmark['label']} ({status})"


def test_the_unreliable_hairline_point_says_so():
    (text,) = tips([{"index": 10, "label": "Top of face mesh (trichion, approx.)"}])

    assert text.endswith("(Unreliable)")


def test_a_plain_mesh_point_has_no_status():
    assert tips([{"index": 7, "label": None}]) == ["Mesh point 7"]


def test_a_landmark_with_an_unknown_status_is_shown_without_brackets():
    defs = {"landmarks": [{"index": 1, "status": "mystery"}], "status_labels": {}}

    assert tips([{"index": 1, "label": "Nose tip"}], defs) == ["Landmark 1: Nose tip"]
