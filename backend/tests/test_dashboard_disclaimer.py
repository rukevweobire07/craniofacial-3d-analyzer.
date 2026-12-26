"""
The dashboard must show its limits before it shows anything else.
Runs the real dashboard.js in Node with a tiny fake document and a stubbed
server reply. Skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DASHBOARD = (ROOT / "frontend" / "js" / "pages" / "dashboard.js").as_uri()
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [pageUrl, domUrl] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.fetch = async () => ({
  ok: true,
  json: async () => ({
    model: { file: 'm.task', sha256: 'a'.repeat(64) },
    software: { mediapipe: '1', python: '3' },
  }),
});
const page = await import(pageUrl);
const root = document.createElement('div');
await page.default(root);

const text = (el) => dom.visibleText(el);
const order = root.children.map((child) => ({
  tag: child.tag,
  cls: child.className,
  text: text(child).slice(0, 60),
}));
const card = root.children.find((c) => c.className.includes('disclaimer'));
console.log(JSON.stringify({ order, disclaimer: card ? text(card) : null }));
"""


@pytest.fixture(scope="module")
def page():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, DASHBOARD, FAKE_DOM],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_disclaimer_comes_before_everything_but_the_title_and_intro(page):
    classes = [item["cls"] for item in page["order"]]
    disclaimer = next(i for i, c in enumerate(classes) if "disclaimer" in c)
    steps = next(i for i, c in enumerate(classes) if "start-grid" in c)

    assert disclaimer < steps
    # title and intro, plus the (empty) slot where a server warning can appear
    assert [item["tag"] for item in page["order"][:disclaimer] if item["tag"] != "div"] == ["h1", "p"]


def test_disclaimer_states_the_limits_that_matter(page):
    text = page["disclaimer"]

    assert "not clinically validated" in text
    assert "63 mm" in text
    assert "reference measurements" in text
    assert "does not save it" in text
