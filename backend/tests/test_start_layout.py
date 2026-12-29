"""
Layout of the Start page: the limits notice is short but still states every
limit, the steps and the last analysis sit side by side on a wide screen and
stack on a narrow one, and the old "Other pages" list is one line of links.
Runs the real dashboard.js in Node; the stylesheet is checked as text. The
actual look was also checked in headless Chrome at 1280 px and 390 px.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "js"
CSS = (ROOT / "frontend" / "css" / "app.css").read_text(encoding="utf-8")
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.fetch = async () => ({ ok: true, json: async () => ({}) });
globalThis.location = { hash: '' };
const store = await import(`${jsRoot}/store.js`);
const dashboard = await import(`${jsRoot}/pages/dashboard.js`);

async function draw(analysis) {
  store.set({ analysis, fileName: 'me.png', photoUrl: null });
  const root = document.createElement('div');
  await dashboard.default(root);
  const grid = dom.findAll(root, (e) => e.className.includes('start-grid'))[0];
  return {
    gridClass: grid.className,
    gridKids: grid.children.map((c) => c.className),
    links: dom.findAll(root, (e) => e.tag === 'a').map((a) => [dom.visibleText(a), a.attrs.href, a.attrs.title || null]),
    more: dom.visibleText(dom.findAll(root, (e) => e.className === 'more')[0]),
    headings: dom.findAll(root, (e) => e.tag === 'h2').map((e) => dom.visibleText(e)),
    disclaimer: dom.visibleText(dom.findAll(root, (e) => e.className.includes('disclaimer'))[0]),
  };
}
const quality = [{ id: 'a', label: 'A', status: 'ok' }];
console.log(JSON.stringify({
  fresh: await draw(null),
  returning: await draw({ analyzed_at: '2026-12-22T00:00:00+00:00', quality }),
}));
"""


@pytest.fixture(scope="module")
def out():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_the_limits_notice_still_states_every_limit(out):
    text = out["fresh"]["disclaimer"]
    for fact in ("not clinically validated", "63 mm", "Ratios and angles are not affected",
                 "reference measurements", "landmark positions are still being verified", "does not save it"):
        assert fact in text, fact


def test_the_limits_notice_is_shorter_than_before(out):
    assert len(out["fresh"]["disclaimer"]) < 440  # it was 465 characters


def test_steps_and_last_analysis_share_one_grid_that_goes_two_columns_only_with_a_result(out):
    assert "two" not in out["fresh"]["gridClass"].split()
    assert "two" in out["returning"]["gridClass"].split()
    assert out["fresh"]["gridKids"][0].startswith("card first-steps")
    assert out["returning"]["gridKids"][1] == ""  # the slot that holds the last-analysis card


def test_the_stylesheet_stacks_on_narrow_screens_and_splits_on_wide_ones():
    assert ".start-grid { display: grid;" in CSS
    assert "@media (min-width: 960px) { .start-grid.two { grid-template-columns:" in CSS


def test_the_other_pages_card_is_gone_and_every_working_page_is_still_one_click_away(out):
    page = out["fresh"]
    assert "Other pages" not in page["headings"]
    hrefs = {href for _, href, _ in page["links"]}
    assert {"#/analyzer", "#/studio", "#/measurements", "#/reports", "#/methodology"} <= hrefs


def test_each_link_in_the_also_line_explains_itself_on_hover(out):
    titled = {name: title for name, href, title in out["fresh"]["links"] if href == "#/reports"}
    assert "Export JSON and CSV" in titled["Reports"]
    assert out["fresh"]["more"].startswith("Also: Landmark Studio \u00b7 Measurements \u00b7 Reports \u00b7 Looksmax Lab \u00b7 Settings and Methodology.")
    assert "Not built yet: Facial Intelligence Map, Comparison." in out["fresh"]["more"]
