"""
The Analyzer shows a short, plain-language summary: each measurement once,
under a plain heading, with its warning chip. The full list with technical
names sits behind "Show all measurements". Runs the real page in Node.
Display text only: ids, API paths and exports are not touched.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("httpx")

from backend.app import definitions
from backend.tests.test_api import StubExtractor, make_client, png_bytes, post

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "js"
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const input = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.Image = class { set src(value) { this._src = value; } };
globalThis.fetch = async () => ({ ok: true, json: async () => input.definitions });

const store = await import(`${jsRoot}/store.js`);
const analyzer = (await import(`${jsRoot}/pages/analyzer.js`)).default;
store.set({ analysis: input.analysis, photoUrl: 'blob:photo', definitions: null });
const root = document.createElement('div');
await analyzer(root);

const details = dom.findAll(root, (e) => e.tag === 'details')[0];
const inside = (node) => new Set(dom.findAll(node, (e) => e.tag === 'tr'));
const allRows = inside(details);
const summaryRowsList = dom.findAll(root, (e) => e.tag === 'tr').filter((r) => !allRows.has(r));
const rowInfo = (tr) => ({
  name: dom.visibleText(tr.children[0]),
  value: dom.visibleText(tr.children[1]),
  chip: dom.visibleText(tr.children[2]),
});
const groups = dom.findAll(root, (e) => e.tag === 'section' && e.className.includes('mgroup'))
  .map((s) => ({ title: dom.visibleText(dom.findAll(s, (e) => e.tag === 'h3')[0]), rows: dom.findAll(s, (e) => e.tag === 'tr').map(rowInfo) }));

console.log(JSON.stringify({
  groups,
  summaryCount: summaryRowsList.length,
  fullNames: dom.findAll(details, (e) => e.tag === 'tr' && e.className !== 'table-title')
    .map((tr) => dom.visibleText(tr.children[0])),
  summaryLabel: dom.visibleText(dom.findAll(details, (e) => e.tag === 'summary')[0]),
}));
"""


@pytest.fixture(scope="module")
def page():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    client = make_client(StubExtractor())
    analysis = post(client, png_bytes()).json()
    proportions = analysis["measurements"]["proportions"]
    proportions["fifths"] = [29.36, 26.47, 17.23, 22.25, 25.77]
    proportions["fifths_pct"] = [93.2, 84.0, 54.7, 70.6, 81.8]
    defs = client.get("/api/definitions").json()
    payload = {"analysis": analysis, "definitions": defs}
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        input=json.dumps(payload), capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return {"out": json.loads(done.stdout), "defs": defs}


def _names(page):
    return [row["name"] for g in page["out"]["groups"] for row in g["rows"]]


def test_the_summary_uses_plain_headings(page):
    titles = [g["title"] for g in page["out"]["groups"]]
    assert titles and all(t for t in titles)
    assert not any(t.startswith("PSL") for t in titles)
    assert "Height of the face" in titles and "Eyes" in titles


def test_no_measurement_appears_twice_in_the_summary(page):
    names = _names(page)
    assert len(names) == len(set(names))
    assert not any("legacy alias" in n for n in names)
    assert sum("tilt difference" in n.lower() for n in names) == 1


def test_the_full_list_still_holds_every_measurement(page):
    full = page["out"]["fullNames"]
    assert sorted(full) == sorted(m["name"] for m in page["defs"]["measurements"])
    assert "legacy alias" in " ".join(full)


def test_jargon_names_are_replaced_in_the_summary_only(page):
    names = _names(page)
    assert "Cheekbone width" in names and "Bizygomatic width" not in names
    assert "Bizygomatic width" in page["out"]["fullNames"]


def test_warning_labels_are_never_hidden_from_the_summary(page):
    chips = {row["chip"] for g in page["out"]["groups"] for row in g["rows"]}
    labels = page["defs"]["status_labels"]
    assert labels["unreliable"]["label"] in chips
    assert labels["needs_verification"]["label"] in chips
    assert all(row["chip"] for g in page["out"]["groups"] for row in g["rows"])


def test_the_fifths_show_as_separate_numbers_in_the_summary(page):
    row = next(r for g in page["out"]["groups"] for r in g["rows"] if r["name"] == "Face width in five parts")
    assert row["value"] == "29.36\u00a0· 26.47\u00a0· 17.23\u00a0· 22.25\u00a0· 25.77 mm"


def test_measurements_without_a_value_are_left_out_of_the_summary_but_counted(page):
    names = _names(page)
    assert "Jaw width diff (symmetry placeholder)" not in names
    assert "Jaw width diff (symmetry placeholder)" in page["out"]["fullNames"]
    assert page["out"]["summaryLabel"].startswith("Show all")


def test_every_hidden_or_renamed_id_is_a_real_measurement():
    """Guards the frontend lists against drifting from definitions.py."""
    source = (FRONTEND / "plain.js").read_text(encoding="utf-8")
    ids = {m["id"] for m in definitions.MEASUREMENTS}
    import re

    block = source.split("PLAIN_NAMES = {")[1].split("};")[0]
    named = set(re.findall(r"^\s+(\w+):", block, re.M))
    assert named and named <= ids
    shown = source.split("SHOWN_UNDER = {")[1].split("}")[0]
    pairs = set(re.findall(r"(\w+):\s*'(\w+)'", shown))
    assert pairs and {x for p in pairs for x in p} <= ids


def test_every_category_has_a_summary_group():
    source = (FRONTEND / "plain.js").read_text(encoding="utf-8")
    for category in {m["category"] for m in definitions.MEASUREMENTS}:
        assert f"'{category}'" in source, category
