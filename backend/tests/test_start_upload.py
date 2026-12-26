"""
Choosing a photo on the Start page: the shared rules in frontend/js/session.js
(file type, size, what is remembered, what happens when the server fails) and the
drop zone that uses them. Runs the real modules in Node with a fake document,
fake network and fake image. Skipped when Node is not installed.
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

let calls = 0, revoked = [], urlCount = 0;
let mode = 'ok', imageSize = [30, 20], imageFails = false;
globalThis.URL.createObjectURL = () => `blob:${++urlCount}`;
globalThis.URL.revokeObjectURL = (u) => revoked.push(u);
globalThis.FormData = class { append() {} };
globalThis.location = { hash: '' };
globalThis.Image = class {
  set src(v) {
    queueMicrotask(() => {
      if (imageFails) return this.onerror();
      this.naturalWidth = imageSize[0]; this.naturalHeight = imageSize[1]; this.onload();
    });
  }
};
globalThis.fetch = async (url, options) => {
  if (options && options.method === 'POST') {
    calls += 1;
    if (mode === 'down') throw new TypeError('network down');
    if (mode === 'error') return { ok: false, status: 500, json: async () => ({ detail: 'boom' }) };
    return { ok: true, json: async () => ({ image_size: [30, 20], quality: [], measurements: {} }) };
  }
  return { ok: true, json: async () => ({ model: { file: 'm', sha256: 'a'.repeat(64) }, software: {} }) };
};

const store = await import(`${jsRoot}/store.js`);
const session = await import(`${jsRoot}/session.js`);
const dashboard = await import(`${jsRoot}/pages/dashboard.js`);
const file = (over = {}) => ({ name: 'me.png', type: 'image/png', size: 1000, ...over });
const snap = () => { const s = store.get(); return { photoUrl: s.photoUrl, fileName: s.fileName, hasAnalysis: !!s.analysis }; };
const out = {};

out.gif = [await session.startFromFile(file({ type: 'image/gif' })), snap(), calls];
out.big = [await session.startFromFile(file({ size: 10 * 1024 * 1024 + 1 })), snap(), calls];
out.ok = [await session.startFromFile(file()), snap(), calls, store.get().analysis.browserSize, store.get().analysis.sizeMismatch];
imageSize = [3000, 4000];
out.mismatch = [await session.startFromFile(file({ name: 'big.png' })), store.get().analysis.sizeMismatch, revoked.slice()];
imageSize = [30, 20];
mode = 'error';
out.server = [await session.startFromFile(file()), snap()];
mode = 'down';
out.down = await session.startFromFile(file());
mode = 'ok'; imageFails = true;
out.badimage = await session.startFromFile(file());
imageFails = false;

// the drop zone on the Start page
const tick = () => new Promise((r) => setTimeout(r, 20));
const root = document.createElement('div');
await dashboard.default(root);
const input = dom.findAll(root, (e) => e.tag === 'input')[0];
const zone = dom.findAll(root, (e) => e.className.includes('dropzone'))[0];
const status = () => dom.findAll(root, (e) => e.attrs && e.attrs.role === 'status')[0].textContent;
out.inputAccept = input.attrs.accept;
out.inputLabel = input.attrs['aria-label'];
out.zoneIsLabel = zone.tag;

location.hash = '';
input.files = [file({ type: 'image/gif' })];
input.listeners.change(); await tick();
out.pickBad = [location.hash, status()];

input.files = [file()];
input.listeners.change(); await tick();
out.pickOk = [location.hash, status()];

location.hash = ''; mode = 'error';
zone.listeners.drop({ preventDefault() {}, dataTransfer: { files: [file()] } }); await tick();
out.dropServerError = [location.hash, status()];

location.hash = ''; mode = 'ok';
zone.listeners.drop({ preventDefault() {}, dataTransfer: { files: [file()] } }); await tick();
out.dropOk = location.hash;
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


def test_a_wrong_file_type_is_refused_before_anything_is_sent_or_remembered(out):
    result, state, calls = out["gif"]
    assert result == {"ok": False, "message": "Please choose a JPEG or PNG photo."}
    assert state["photoUrl"] is None and calls == 0


def test_a_photo_over_ten_megabytes_is_refused(out):
    result, state, calls = out["big"]
    assert result == {"ok": False, "message": "That photo is larger than 10 MB."}
    assert state["photoUrl"] is None and calls == 0


def test_a_good_photo_is_remembered_analysed_and_keeps_the_browser_size(out):
    result, state, calls, browser_size, mismatch = out["ok"]
    assert result == {"ok": True}
    assert state == {"photoUrl": "blob:1", "fileName": "me.png", "hasAnalysis": True}
    assert calls == 1 and browser_size == [30, 20] and mismatch is False


def test_a_size_mismatch_is_recorded_and_the_old_photo_address_is_released(out):
    result, mismatch, revoked = out["mismatch"]
    assert result["ok"] is True and mismatch is True
    assert revoked == ["blob:1"]


def test_a_server_error_gives_its_message_and_keeps_the_photo_without_an_analysis(out):
    result, state = out["server"]
    assert result == {"ok": False, "message": "boom"}
    assert state["hasAnalysis"] is False and state["fileName"] == "me.png"


def test_an_unreachable_server_and_an_unreadable_image_each_give_a_plain_message(out):
    assert out["down"] == {"ok": False, "message": "Could not reach the server. Is it still running?"}
    assert out["badimage"] == {"ok": False, "message": "That file could not be shown as an image."}


def test_the_drop_zone_is_a_labelled_file_chooser_for_jpeg_and_png(out):
    assert out["inputAccept"] == "image/jpeg,image/png"
    assert out["inputLabel"] == "Choose a face photo"
    assert out["zoneIsLabel"] == "label"  # clicking anywhere in the zone opens the chooser


def test_choosing_a_bad_file_shows_a_message_and_stays_on_the_page(out):
    assert out["pickBad"] == ["", "Please choose a JPEG or PNG photo."]


def test_choosing_or_dropping_a_good_photo_opens_the_analyzer(out):
    assert out["pickOk"][0] == "#/analyzer"
    assert out["dropOk"] == "#/analyzer"


def test_a_failed_drop_stays_on_the_page_and_says_why(out):
    assert out["dropServerError"] == ["", "boom"]
