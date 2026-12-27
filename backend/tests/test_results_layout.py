"""
The Analyzer's results table must fit its card. Long values used to be unable
to wrap and pushed the whole page sideways (87 px at 1280 px wide, 185 px on a
phone). The facial fifths also appeared as one run-together string. Runs the
real page in Node with a fake document. Skipped when Node is not installed.
Checked once in headless Chrome as well: zero sideways overflow at 1280 and 390.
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
CSS = (ROOT / "frontend" / "css" / "app.css").read_text(encoding="utf-8")
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const input = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.Image = class { set src(value) { this._src = value; } };
globalThis.fetch = async () => ({ ok: true, json: async () => input.definitions });

const store = await import(`${jsRoot}/store.js`);
const ui = await import(`${jsRoot}/ui.js`);
const analyzer = (await import(`${jsRoot}/pages/analyzer.js`)).default;

store.set({ analysis: input.analysis, photoUrl: 'blob:photo', definitions: null });
const root = document.createElement('div');
await analyzer(root);

const rowFor = (name) => dom.findAll(root, (e) => e.tag === 'tr')
  .find((tr) => dom.visibleText(tr).startsWith(name));
const cell = (name) => {
  const td = rowFor(name).children.find((c) => c.tag === 'td' && c.className.includes('num'));
  return { text: dom.visibleText(td), className: td.className };
};
const table = dom.findAll(root, (e) => e.tag === 'table')[0];
const wrapper = dom.findAll(root, (e) => e.children.includes(table))[0];

console.log(JSON.stringify({
  fifths: cell('Facial fifths (absolute)'),
  fifthsPct: cell('Facial fifths (% of interpupillary)'),
  single: cell('Bizygomatic width'),
  wrapperClass: wrapper.className,
  texts: {
    mm: ui.valueText(5.28, 'mm'), none: ui.valueText(null, 'mm'),
    ratio: ui.valueText(0.438, ''), pct: ui.valueText(13.05, '%'),
  },
}));
"""


@pytest.fixture(scope="module")
def run():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    client = make_client(StubExtractor())
    analysis = post(client, png_bytes()).json()
    proportions = analysis["measurements"]["proportions"]
    proportions["fifths"] = [29.36, 26.47, 17.23, 22.25, 25.77]
    proportions["fifths_pct"] = [93.2, 84.0, 54.7, 70.6, 81.8]
    payload = {"analysis": analysis, "definitions": client.get("/api/definitions").json()}
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_five_fifths_are_separate_numbers_with_one_unit(run):
    assert run["fifths"]["text"] == "29.36\u00a0· 26.47\u00a0· 17.23\u00a0· 22.25\u00a0· 25.77 mm"


def test_the_percentage_fifths_carry_their_sign_each(run):
    assert run["fifthsPct"]["text"] == "93.2%\u00a0· 84%\u00a0· 54.7%\u00a0· 70.6%\u00a0· 81.8%"


def test_a_list_of_values_is_allowed_to_wrap_and_a_single_value_is_not(run):
    assert "multi" in run["fifths"]["className"]
    assert "multi" not in run["single"]["className"]


def test_single_values_read_as_before(run):
    assert run["texts"] == {"mm": "5.28 mm", "none": "n/a", "ratio": "0.438", "pct": "13.05%"}


def test_the_results_table_scrolls_inside_its_card(run):
    assert "scroll-x" in run["wrapperClass"]
    assert ".scroll-x { overflow-x: auto; }" in CSS


def test_the_wrapping_rule_for_lists_exists_in_the_stylesheet():
    assert "td.num.multi { white-space: normal; }" in CSS


def test_status_chips_may_wrap_inside_table_cells():
    import re
    rule = re.search(r"td \.chip\s*\{([^}]*)\}", CSS)
    assert rule and "white-space: normal" in rule.group(1)
