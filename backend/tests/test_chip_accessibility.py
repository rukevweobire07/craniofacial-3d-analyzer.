"""
Status chips must not depend on colour, and must make sense when read aloud.
Runs the real ui.js in Node with a tiny fake document (tests/js/fake_dom.mjs).
Skipped when Node is not installed, because the app itself does not need Node.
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
const labels = { needs_verification: { label: 'Needs verification' } };
const describe = (el) => ({
  cls: el.className, visible: dom.visibleText(el), spoken: dom.spokenText(el),
});
console.log(JSON.stringify({
  status: describe(ui.statusChip('needs_verification', labels)),
  ok: describe(ui.qualityChip('ok')),
  warn: describe(ui.qualityChip('warn')),
  info: describe(ui.qualityChip('info')),
}));
"""


@pytest.fixture(scope="module")
def chips():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    run = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, UI, FAKE_DOM],
        capture_output=True, text=True, timeout=30,
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


def test_status_chip_keeps_its_class_and_visible_label(chips):
    assert chips["status"]["cls"] == "chip needs_verification"
    assert chips["status"]["visible"] == "Needs verification"


def test_status_chip_is_announced_as_a_status(chips):
    assert chips["status"]["spoken"] == "Status: Needs verification"


def test_quality_chips_keep_their_short_visible_words(chips):
    assert chips["ok"]["visible"] == "OK"
    assert chips["warn"]["visible"] == "Check"
    assert chips["info"]["visible"] == "Info"


def test_quality_chips_are_announced_with_their_meaning(chips):
    assert chips["ok"]["spoken"] == "Check passed"
    assert chips["warn"]["spoken"] == "Check flagged"
    assert chips["info"]["spoken"] == "For information only"


def test_sr_only_class_hides_text_visually_without_removing_it():
    rule = re.search(r"\.sr-only\s*\{(.*?)\}", CSS, re.S).group(1)

    assert "clip: rect(0, 0, 0, 0)" in rule
    assert "width: 1px" in rule and "height: 1px" in rule
    assert "display: none" not in rule  # display:none would hide it from screen readers too
