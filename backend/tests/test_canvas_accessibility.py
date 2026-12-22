"""
The photo canvases must be announced to screen readers as images with a
description, and the Analyzer's description must not claim an analysis that
has not happened. Runs the real pages in Node with a fake document.
Skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from backend.app import definitions

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "js"
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const defsJson = (await import('node:fs')).readFileSync(0, 'utf8');
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.Image = class { set src(value) { this._src = value; } };
globalThis.fetch = async () => ({ ok: true, json: async () => JSON.parse(defsJson) });

const store = await import(`${jsRoot}/store.js`);
const overlay = await import(`${jsRoot}/overlay.js`);
const canvasOf = (root) => dom.findAll(root, (e) => e.tag === 'canvas')[0];
const read = (root) => {
  const c = canvasOf(root);
  return { role: c.getAttribute('role'), label: c.getAttribute('aria-label') };
};

const out = { label: { none: overlay.canvasLabel(null), done: overlay.canvasLabel({}) } };

const analyzer = await import(`${jsRoot}/pages/analyzer.js`);
let root = document.createElement('div');
await analyzer.default(root);
out.analyzerBefore = read(root);

store.set({ analysis: { measurements: {}, points: [], all_landmarks: [], quality: [], notes: [], image_size: [1, 1] }, photoUrl: 'blob:x' });
root = document.createElement('div');
await analyzer.default(root);
out.analyzerAfter = read(root);

const studio = await import(`${jsRoot}/pages/studio.js`);
root = document.createElement('div');
await studio.default(root);
out.studio = read(root);
console.log(JSON.stringify(out));
"""

DEFS = {
    "measurements": definitions.MEASUREMENTS,
    "landmarks": definitions.landmark_table(),
    "groups": definitions.GROUPS,
    "status_labels": definitions.STATUS_LABELS,
}


@pytest.fixture(scope="module")
def result():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        # The definitions go in through stdin: on Windows a command line is
        # limited to about 32,000 characters and this JSON would not fit.
        input=json.dumps(DEFS), capture_output=True, text=True, timeout=60,
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_label_depends_on_whether_there_is_an_analysis(result):
    assert result["label"]["none"] == "Selected photo, not analyzed yet"
    assert result["label"]["done"] == "Analyzed photo with facial landmarks overlay"


def test_analyzer_canvas_is_an_image_that_does_not_claim_an_analysis_too_early(result):
    assert result["analyzerBefore"] == {"role": "img", "label": "Selected photo, not analyzed yet"}


def test_analyzer_canvas_says_analyzed_once_there_is_an_analysis(result):
    assert result["analyzerAfter"] == {"role": "img", "label": "Analyzed photo with facial landmarks overlay"}


def test_studio_canvas_is_an_image_with_a_description(result):
    assert result["studio"] == {"role": "img", "label": "Analyzed photo with facial landmarks overlay"}
