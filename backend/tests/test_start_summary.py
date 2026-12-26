"""
The "Your last analysis" card on the Start page: plain words for the photo
checks, a readable time, a thumbnail, next-step links, no developer fields, and
a card that disappears when a new upload fails (starting an upload clears the
old analysis). Runs the real dashboard.js in Node. Skipped without Node.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "js"
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
let mode = 'error';
globalThis.URL.createObjectURL = () => 'blob:new';
globalThis.URL.revokeObjectURL = () => {};
globalThis.FormData = class { append() {} };
globalThis.location = { hash: '' };
globalThis.Image = class { set src(v) { queueMicrotask(() => { this.naturalWidth = 30; this.naturalHeight = 20; this.onload(); }); } };
globalThis.fetch = async (url, options) => {
  if (options && options.method === 'POST') return { ok: false, status: 500, json: async () => ({ detail: 'No face found in the photo.' }) };
  return { ok: true, json: async () => ({}) };
};

const store = await import(`${jsRoot}/store.js`);
const dashboard = await import(`${jsRoot}/pages/dashboard.js`);
const q = (status, label) => ({ id: label, label, status, value: 1, unit: '', note: '' });
const analysis = {
  analysis_id: 'abcdef123456789', analyzed_at: '2026-12-22T14:05:09+00:00',
  quality: [q('ok', 'Photo resolution (short side)'), q('ok', 'Face width as a share of the photo'),
            q('warn', 'Landmarks outside the photo'), q('info', 'Head turn')],
};
const out = {
  time: [dashboard.friendlyTime('2026-12-22T14:05:09+00:00'), dashboard.friendlyTime('2026-01-03T00:00:00Z'),
         dashboard.friendlyTime('not a time')],
  sentences: [
    dashboard.qualitySentence([q('ok', 'A'), q('ok', 'B'), q('info', 'C')]),
    dashboard.qualitySentence(analysis.quality),
    dashboard.qualitySentence([q('warn', 'Face too small'), q('warn', 'Photo is blurry')]),
    dashboard.qualitySentence([]),
  ],
};

store.set({ analysis, fileName: 'me.png', photoUrl: 'blob:old' });
const root = document.createElement('div');
await dashboard.default(root);
const card = () => dom.findAll(root, (e) => e.className.includes('last-analysis'))[0];
const c = card();
out.cardText = dom.visibleText(c);
out.links = dom.findAll(c, (e) => e.tag === 'a').map((a) => [dom.visibleText(a), a.attrs.href]);
const img = dom.findAll(c, (e) => e.tag === 'img')[0];
out.img = img && [img.attrs.src, img.attrs.alt];
out.flaggedClass = dom.findAll(c, (e) => e.className.includes('quality-line'))[0].className;

// a failed upload clears the analysis, so the card must go
const input = dom.findAll(root, (e) => e.tag === 'input')[0];
input.files = [{ name: 'next.png', type: 'image/png', size: 100 }];
input.listeners.change();
await new Promise((r) => setTimeout(r, 30));
out.afterFail = [card() === undefined, store.get().analysis];

// no analysis at all: no card
store.set({ analysis: null });
const root2 = document.createElement('div');
await dashboard.default(root2);
out.noCardWithoutAnalysis = dom.findAll(root2, (e) => e.className.includes('last-analysis')).length;
console.log(JSON.stringify(out));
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


def test_the_time_is_readable_and_falls_back_to_the_original_text(out):
    assert out["time"] == ["22 Dec 2026, 14:05 UTC", "3 Jan 2026, 00:00 UTC", "not a time"]


def test_photo_checks_are_one_sentence_and_a_failed_check_is_named(out):
    clean, mixed, all_bad, empty = out["sentences"]
    assert clean == "All 2 photo checks passed."  # the "for information" check is not counted
    assert mixed == "2 of 3 photo checks passed. To look at: landmarks outside the photo."
    assert all_bad == "0 of 2 photo checks passed. To look at: face too small; photo is blurry."
    assert empty == "No photo checks were run."


def test_the_card_shows_name_time_and_checks_but_no_developer_fields(out):
    text = out["cardText"]
    assert "me.png" in text and "22 Dec 2026, 14:05 UTC" in text
    assert "2 of 3 photo checks passed" in text
    assert "abcdef" not in text and "Analysis ID" not in text and "+00:00" not in text


def test_the_card_has_a_thumbnail_and_the_three_next_steps(out):
    assert out["img"] == ["blob:old", "The photo you analysed: me.png"]
    assert out["links"] == [["Open results", "#/analyzer"], ["Landmark Studio", "#/studio"], ["Export", "#/reports"]]


def test_a_flagged_check_changes_the_look_of_the_line(out):
    assert "flagged" in out["flaggedClass"]


def test_a_failed_new_upload_removes_the_stale_card(out):
    assert out["afterFail"] == [True, None]


def test_there_is_no_card_before_the_first_analysis(out):
    assert out["noCardWithoutAnalysis"] == 0
