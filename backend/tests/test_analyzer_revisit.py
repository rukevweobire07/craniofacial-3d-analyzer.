"""
Coming back to the Face Analyzer after an analysis must show the page, even
when the analysis carries the "server and browser read the photo at different
sizes" warning. The page used to read the photo's size from an image that had
not loaded yet and fail with "This page could not be shown". Runs the real
page in Node with a fake document. Skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("httpx")

from backend.tests.test_api import StubExtractor, make_client, png_bytes, post

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "js"
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const input = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
const dom = await import(domUrl);
dom.installFakeDom();
// A photo that never finishes loading, as on the first moments of a revisit.
globalThis.Image = class { set src(value) { this._src = value; } };
globalThis.fetch = async () => ({ ok: true, json: async () => input.definitions });

const store = await import(`${jsRoot}/store.js`);
const analyzer = (await import(`${jsRoot}/pages/analyzer.js`)).default;

async function open(analysis) {
  store.set({ analysis, photoUrl: 'blob:photo', definitions: null });
  const root = document.createElement('div');
  try {
    await analyzer(root);
    return { ok: true, text: dom.visibleText(root) };
  } catch (error) {
    return { ok: false, error: String(error) };
  }
}

console.log(JSON.stringify({
  mismatch: await open({ ...input.analysis, sizeMismatch: true, browserSize: [3000, 4000] }),
  mismatchOldShape: await open({ ...input.analysis, sizeMismatch: true }),
  normal: await open({ ...input.analysis, sizeMismatch: false, browserSize: [30, 20] }),
}));
"""


@pytest.fixture(scope="module")
def run():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    client = make_client(StubExtractor())
    payload = {
        "analysis": post(client, png_bytes()).json(),
        "definitions": client.get("/api/definitions").json(),
    }
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout), payload["analysis"]


def test_the_page_opens_when_the_sizes_differ_and_the_photo_has_not_loaded(run):
    result, _ = run
    assert result["mismatch"]["ok"], result["mismatch"].get("error")


def test_the_warning_states_both_sizes(run):
    result, analysis = run
    text = result["mismatch"]["text"]
    w, h = analysis["image_size"]
    assert f"{w} x {h} px" in text
    assert "3000 x 4000 px" in text
    assert "do not trust the numbers" in text


def test_an_analysis_without_a_recorded_browser_size_still_opens(run):
    result, _ = run
    assert result["mismatchOldShape"]["ok"], result["mismatchOldShape"].get("error")
    assert "a different size" in result["mismatchOldShape"]["text"]


def test_no_warning_when_the_sizes_match(run):
    result, _ = run
    assert result["normal"]["ok"]
    assert "rotation flag" not in result["normal"]["text"]
