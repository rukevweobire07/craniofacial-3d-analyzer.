"""
While a photo is being analysed the results area shows grey placeholder
cards. The placeholders must be hidden from screen readers, because they
say nothing; the status line and aria-busy carry the message instead.
Runs the real ui.js in Node with a fake document. Skipped without Node.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
UI = (ROOT / "frontend" / "js" / "ui.js").as_uri()
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()
CSS = (ROOT / "frontend" / "css" / "app.css").read_text(encoding="utf-8")

SCRIPT = """
const [uiUrl, domUrl] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
const ui = await import(uiUrl);
const cards = ui.skeletonCards(3);
console.log(JSON.stringify({
  count: cards.length,
  hidden: cards.every((c) => c.getAttribute('aria-hidden') === 'true'),
  spoken: cards.map(dom.spokenText).join(''),
  bars: dom.findAll(cards[0], (e) => e.className.split(' ').includes('skeleton')).length,
  defaultCount: ui.skeletonCards().length,
}));
"""


@pytest.fixture(scope="module")
def cards():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, UI, FAKE_DOM],
        capture_output=True, text=True, timeout=30,
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_skeleton_makes_the_requested_number_of_cards(cards):
    assert cards["count"] == 3
    assert cards["defaultCount"] == 2


def test_skeleton_cards_are_hidden_from_screen_readers(cards):
    assert cards["hidden"] is True
    assert cards["spoken"] == ""


def test_each_card_has_placeholder_bars(cards):
    assert cards["bars"] == 4  # a title bar and three lines


def test_skeleton_uses_the_raised_panel_colour_and_respects_reduced_motion():
    rule = re.search(r"\.skeleton\s*\{(.*?)\}", CSS, re.S).group(1)
    assert "var(--panel-2)" in rule  # Panel Raised in the design notes
    # The existing reduced-motion block switches every animation off.
    assert re.search(r"prefers-reduced-motion: reduce\)\s*\{[^}]*animation: none !important", CSS)
