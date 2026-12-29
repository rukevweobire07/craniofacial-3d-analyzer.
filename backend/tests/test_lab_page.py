"""
The real Looksmax Lab page, run in Node on real /analyze responses.
Skipped without Node.
"""

import copy
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("httpx")

from backend.tests.test_api import StubExtractor, make_client, png_bytes, post
from backend.tests.test_api_psl import DegenerateLowerThird

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "js"
FAKE_DOM = Path(__file__).resolve().parent / "js" / "fake_dom.mjs"

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const dom = await import(domUrl);
dom.installFakeDom();
const { specs, profile } = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
let fetched = [];
const store = await import(`${jsRoot}/store.js`);
const page = (await import(`${jsRoot}/pages/lab.js`)).default;
let frames = 0;
globalThis.requestAnimationFrame = () => { frames++; return frames; };
globalThis.cancelAnimationFrame = () => {};

async function show(analysis, reduced, down) {
  fetched = [];
  globalThis.fetch = async (url) => {
    fetched.push(url);
    if (down) throw new Error('offline');
    return { ok: true, json: async () => profile };
  };
  store.set({ pslProfile: null });
  globalThis.matchMedia = () => ({ matches: Boolean(reduced) });
  store.set({ analysis });
  const root = document.createElement('main');
  frames = 0;
  await page(root);
  const all = (pred) => dom.findAll(root, pred);
  return {
    text: dom.visibleText(root),
    spoken: dom.spokenText(root),
    frames, fetched,
    links: all((n) => n.tag === 'a').map((n) => n.getAttribute('href')),
    rings: all((n) => n.getAttribute('role') === 'img').map((n) => n.getAttribute('aria-label')),
    details: all((n) => n.tag === 'details').length,
    bars: all((n) => n.className === 'bar').length,
    barWidths: all((n) => n.tag === 'span' && (n.getAttribute('style') || '').startsWith('width:')).map((n) => n.getAttribute('style')),
  };
}
const out = {};
for (const [name, spec] of Object.entries(specs)) out[name] = await show(spec.analysis, spec.reduced, spec.down);
console.log(JSON.stringify(out));
"""


def analysis_from(extractor):
    return post(make_client(extractor), png_bytes()).json()


@pytest.fixture(scope="module")
def pages():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    good = analysis_from(StubExtractor())
    thin = analysis_from(DegenerateLowerThird())
    old = copy.deepcopy(good)
    del old["psl"]
    other = copy.deepcopy(good)
    other["psl"]["overall"] = {"index": 12.0, "tier": "LTN"}
    broken = copy.deepcopy(good)
    broken["psl"]["overall"]["index"] = None
    specs = {
        "none": {"analysis": None}, "old": {"analysis": old}, "good": {"analysis": good},
        "reduced": {"analysis": good, "reduced": True}, "thin": {"analysis": thin},
        "other": {"analysis": other}, "broken": {"analysis": broken},
        "after": {"analysis": None}, "down": {"analysis": good, "down": True},
    }
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM.as_uri(), FRONTEND.as_uri()],
        input=json.dumps({"specs": specs, "profile": make_client(StubExtractor()).get("/api/psl/profile").json()}), capture_output=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    out["_good"] = good
    return out


def test_no_analysis_asks_for_one_and_shows_no_score(pages):
    p = pages["none"]
    assert "No analysis yet" in p["text"] and "#/analyzer" in p["links"]
    assert p["rings"] == [] and "Tier:" not in p["text"] and p["frames"] == 0


def test_an_older_analysis_is_told_to_be_analysed_again(pages):
    p = pages["old"]
    assert "before the experimental index existed" in p["text"]
    assert p["rings"] == [] and "Tier:" not in p["text"]


def test_a_scored_analysis_shows_ring_tier_disclaimer_and_separate_confidence(pages):
    p, psl = pages["good"], pages["_good"]["psl"]
    assert len(p["rings"]) == 1 and f"tier {psl['overall']['tier']}" in p["rings"][0]
    assert f"Tier: {psl['overall']['tier']}" in p["text"]
    assert "not a percentile" in p["text"].lower()
    assert "Confidence in the measurements:" in p["text"] and "never changes it" in p["text"]
    assert p["frames"] == 1  # the count-up is running


def test_category_cards_are_expandable_and_show_value_target_and_source(pages):
    p = pages["good"]
    assert p["details"] >= 4 and p["bars"] == 3  # three categories, the lists and the method panel
    for text in ("Eyes", "Symmetry", "Proportions", "Your value", "Target", "How it scores",
                 "Where the target comes from", "Community convention", "Classical canon",
                 "design choice", "metrics"):
        assert text in p["text"], text
    assert len(p["barWidths"]) == 3 and all(0 <= float(w[len("width:"):-1]) <= 100 for w in p["barWidths"])


def test_flagged_measurements_are_listed_apart_and_never_in_the_cards(pages):
    t = pages["good"]["text"]
    assert "Measured, but not in the score" in t and "Left out on purpose" in t
    assert t.index("Categories") < t.index("Measured, but not in the score")


def test_reduced_motion_runs_no_frames_and_shows_the_final_number(pages):
    p, psl = pages["reduced"], pages["_good"]["psl"]
    assert p["frames"] == 0
    assert f"{round(psl['overall']['index'])}of 100" in p["text"]


def test_insufficient_data_shows_no_score_tier_or_ring(pages):
    p = pages["thin"]
    assert "Not enough data for an index" in p["text"]
    assert p["rings"] == [] and "Tier:" not in p["text"] and p["frames"] == 0
    assert "No score or tier is shown" in p["text"]
    assert "Metric index" in p["text"] and "not scored" in p["text"]  # values shown, indices withheld


def test_a_broken_result_shows_a_notice_and_no_score(pages):
    p = pages["broken"]
    assert "could not be shown" in p["text"] and p["rings"] == [] and "Tier:" not in p["text"]


def test_a_newly_chosen_photo_never_shows_the_old_score(pages):
    good, other, after = pages["good"], pages["other"], pages["after"]
    assert good["rings"] != other["rings"] and "tier LTN" in other["rings"][0]
    assert after["rings"] == [] and "No analysis yet" in after["text"] and "Tier:" not in after["text"]


def test_no_page_text_contains_nan_or_undefined(pages):
    for name in ("none", "old", "good", "thin", "broken"):
        assert "NaN" not in pages[name]["text"] and "undefined" not in pages[name]["text"], name


def test_the_method_panel_comes_from_the_servers_own_profile(pages):
    p = pages["good"]
    assert p["fetched"] == ["/api/psl/profile"]
    for text in ("How this score works", "psl-experimental", "Metric index = 100 x max(0, 1 - d / falloff).",
                 "Confidence is reported separately and never changes any index.",
                 "At least 4 metrics in 3 categories", "Normie, LTN, MTN, HTN, Chadlite, Chad",
                 "not percentiles", "Community convention", "Design choice of this profile",
                 "All measurements not in the score (", "Interpupillary"):
        assert text in p["text"], text


def test_the_method_panel_is_there_in_every_state_including_no_analysis(pages):
    for name in ("none", "old", "thin", "broken"):
        assert "How this score works" in pages[name]["text"], name


def test_if_the_profile_cannot_be_loaded_the_score_still_shows(pages):
    p = pages["down"]
    assert "could not be loaded" in p["text"] and "How this score works" not in p["text"]
    assert len(p["rings"]) == 1 and "Tier:" in p["text"]
