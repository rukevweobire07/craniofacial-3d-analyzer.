"""
The first page tells a new user what to do, ahead of developer details, and the
side menu separates what works from what is not built yet. Display only: every
route still exists. Runs the real dashboard.js in Node; the menu and stylesheet
are checked as text. Skipped (Node part) when Node is not installed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
INDEX = (FRONTEND / "index.html").read_text(encoding="utf-8")
MAIN_JS = (FRONTEND / "js" / "main.js").read_text(encoding="utf-8")
CSS = (FRONTEND / "css" / "app.css").read_text(encoding="utf-8")
DASHBOARD = (FRONTEND / "js" / "pages" / "dashboard.js").as_uri()
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [pageUrl, domUrl, mode] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.fetch = async () => {
  if (mode === 'hang') return new Promise(() => {});
  if (mode === 'down') throw new TypeError('network down');
  return { ok: true, json: async () => ({ model: { file: 'm.task', sha256: 'a'.repeat(64) },
                                          software: { mediapipe: '1', python: '3' } }) };
};
const page = await import(pageUrl);
const root = document.createElement('div');
await page.default(root);
await new Promise((r) => setTimeout(r, 20));
const links = dom.findAll(root, (e) => e.tag === 'a').map((a) => ({
  text: dom.visibleText(a), href: a.attrs ? a.attrs.href : a.href }));
const steps = dom.findAll(root, (e) => e.tag === 'ol').flatMap((ol) => ol.children.map((li) => dom.visibleText(li)));
console.log(JSON.stringify({
  all: dom.visibleText(root),
  h1: dom.visibleText(dom.findAll(root, (e) => e.tag === 'h1')[0]),
  steps,
  links,
  classes: root.children.map((c) => c.className),
  inputs: dom.findAll(root, (e) => e.tag === 'input').map((i) => ({ type: i.attrs.type, accept: i.attrs.accept })),
  locked: dom.findAll(root, (e) => e.tag === 'input').map((i) => 'disabled' in i.attrs),
  zoneClass: dom.findAll(root, (e) => e.className.includes('dropzone'))[0].className,
  statusText: dom.findAll(root, (e) => e.attrs && e.attrs.role === 'status')[0].textContent,
  alerts: dom.findAll(root, (e) => e.className.includes('notice')).map((n) => dom.visibleText(n)),
}));
"""


def _run(mode):
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, DASHBOARD, FAKE_DOM, mode],
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.fixture(scope="module")
def up():
    return _run("up")


def test_the_page_is_called_start_here_and_gives_three_steps_in_order(up):
    assert up["h1"] == "Start here"
    assert len(up["steps"]) == 3
    assert up["steps"][0].startswith("Choose a front-facing photo")
    assert up["steps"][1].startswith("Check the dots")
    assert up["steps"][2].startswith("Read the results")


def test_the_first_step_is_a_photo_chooser_that_starts_the_analysis(up):
    assert up["inputs"] == [{"type": "file", "accept": "image/jpeg,image/png"}]
    assert "Choose a photo" in up["all"]


def test_developer_details_are_no_longer_on_the_first_page(up):
    for text in ("System status", "Model fingerprint", "MediaPipe", "Python", "sha256"):
        assert text not in up["all"], text


def test_every_built_page_is_still_linked_from_the_first_page(up):
    hrefs = {link["href"] for link in up["links"]}
    assert {"#/analyzer", "#/studio", "#/measurements", "#/reports", "#/methodology"} <= hrefs


def test_unbuilt_pages_are_named_in_a_sentence_not_offered_as_cards(up):
    assert "Not built yet: Facial Intelligence Map, Comparison, Looksmax Lab" in up["all"]
    assert not {"#/map", "#/comparison", "#/lab"} & {link["href"] for link in up["links"]}


def test_a_server_that_cannot_be_reached_is_reported_and_switches_the_upload_off():
    down = _run("down")
    assert any("Could not reach the server" in note for note in down["alerts"])
    assert any("Start the server, then reload this page" in note for note in down["alerts"])
    assert down["locked"] == [True] and "disabled" in down["zoneClass"]
    assert "server cannot be reached" in down["statusText"]


def test_a_working_server_leaves_the_upload_on_and_shows_no_warning(up):
    assert up["alerts"] == [] and up["locked"] == [False]
    assert "disabled" not in up["zoneClass"]


def test_the_page_is_drawn_even_when_the_server_check_never_answers():
    hung = _run("hang")  # the script still returns, so the page did not wait for the check
    assert hung["h1"] == "Start here" and len(hung["steps"]) == 3
    assert hung["alerts"] == [] and hung["locked"] == [False]


def _nav():
    html = re.search(r'<nav class="nav" id="nav">(.*?)</nav>', INDEX, re.S).group(1)
    groups, current = {}, None
    for kind, value in re.findall(r'<div class="nav-label">([^<]+)</div>|data-route="(\w+)"', html):
        if kind:
            current = kind
            groups[current] = []
        else:
            groups[current].append(value)
    return groups


def test_the_menu_puts_unbuilt_pages_last_under_their_own_heading():
    groups = _nav()
    assert list(groups) == ["Analysis", "Output", "Reference", "Not built yet"]
    assert groups["Not built yet"] == ["map", "comparison", "lab"]
    assert "Planned" not in INDEX


def test_no_route_was_lost_from_the_menu():
    routes = set(re.findall(r"^\s+(\w+): \{ title:", MAIN_JS, re.M))
    in_menu = [r for group in _nav().values() for r in group]
    assert set(in_menu) == routes
    assert len(in_menu) == len(routes)  # each exactly once


def test_the_looks_that_read_as_template_defaults_are_gone():
    assert "radial-gradient" not in CSS
    assert "linear-gradient" not in CSS
    assert "box-shadow: 0 4px 14px" not in CSS
    assert "@keyframes rise" not in CSS
    assert "translateY" not in CSS
