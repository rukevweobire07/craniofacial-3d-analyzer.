"""
What the Looksmax Lab page decides to show, tested on real /analyze responses
from the backend run through the real frontend module in Node (no browser).
Skipped when Node is not installed.

The rule being checked: a score is shown only for a complete `scored` result,
and every other case is its own state with no number that looks like a score.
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

SCRIPT = """
const [jsRoot] = process.argv.slice(1);
const input = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
const lab = await import(`${jsRoot}/lab-model.js`);
const out = {};
for (const [name, analysis] of Object.entries(input.cases)) out[name] = lab.labModel(analysis);
out.formats = {
  deg: lab.formatValue(6.504, 'degrees'), ratio: lab.formatValue(1.2, 'ratio'),
  frac: lab.formatValue(0.03, 'fraction of pupil distance'), nan: lab.formatValue(NaN, 'degrees'),
  band: lab.targetText({ band: [5, 8], direction: 'target_band' }, 'degrees'),
  exact: lab.targetText({ band: [1, 1], direction: 'target_band' }, 'ratio'),
  lower: lab.targetText({ band: [0, 0], direction: 'lower_is_better' }, 'degrees'),
  fall: lab.falloffText({ falloff: 10 }, 'degrees'),
};
console.log(JSON.stringify(out));
"""


def analysis_from(extractor):
    return post(make_client(extractor), png_bytes()).json()


@pytest.fixture(scope="module")
def run():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    good = analysis_from(StubExtractor())
    thin = analysis_from(DegenerateLowerThird())

    old = copy.deepcopy(good)
    del old["psl"]

    def broken(change):
        a = copy.deepcopy(good)
        change(a["psl"])
        return a

    cases = {
        "none": None,
        "old": old,
        "good": good,
        "thin": thin,
        "unavailable": broken(lambda p: p.update(status="unavailable", overall={"index": None, "tier": None})),
        "null_index": broken(lambda p: p["overall"].update(index=None)),
        "too_high": broken(lambda p: p["overall"].update(index=101)),
        "negative": broken(lambda p: p["overall"].update(index=-1)),
        "string_index": broken(lambda p: p["overall"].update(index="58")),
        "no_tier": broken(lambda p: p["overall"].update(tier=None)),
        "bad_category": broken(lambda p: p["categories"][0].update(index=250)),
        "no_categories": broken(lambda p: p.pop("categories")),
        "other_analysis": {**copy.deepcopy(good), "analysis_id": "other", "psl": {**good["psl"], "overall": {"index": 12.0, "tier": "LTN"}}},
    }
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FRONTEND.as_uri()],
        input=json.dumps({"cases": cases}), capture_output=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    out["_good"], out["_thin"] = good, thin
    return out


def test_no_analysis_and_an_analysis_without_an_index_are_their_own_states(run):
    assert run["none"] == {"kind": "none", "analysisId": None, "analyzedAt": None}
    assert run["old"]["kind"] == "old" and "overall" not in run["old"]


def test_a_complete_scored_result_becomes_the_scored_state(run):
    m = run["good"]
    assert m["kind"] == "scored"
    assert m["overall"]["rounded"] == round(m["overall"]["index"]) and m["overall"]["tier"]
    assert m["analysisId"] == run["_good"]["analysis_id"]
    assert [c["id"] for c in m["categories"]] == ["eyes", "symmetry", "proportions"]
    assert "not a percentile" in m["disclaimer"]
    assert m["profile"] == run["_good"]["psl"]["profile"]


def test_every_metric_shows_value_target_source_and_how_the_curve_was_chosen(run):
    metrics = [x for c in run["good"]["categories"] for x in c["metrics"]]
    assert len(metrics) == 4
    for x in metrics:
        assert x["targetText"].startswith("Target:") and x["falloffText"].startswith("The index falls to 0")
        assert x["source"] in ("Community convention", "Classical canon")
        assert x["sourceNote"] and "design choice" in x["curveNote"]
        assert x["indexText"] is not None and x["valueText"] != "not available"
    tilt = next(x for x in metrics if x["id"] == "mean_canthal_tilt")
    assert tilt["source"] == "Community convention" and tilt["targetText"] == "Target: 5\u00b0 to 8\u00b0"
    assert tilt["valueText"].endswith("\u00b0")


def test_flagged_measurements_are_listed_apart_from_the_score(run):
    flagged = {f["id"] for f in run["good"]["flagged"]}
    assert {"bizygomatic_width", "fwh_ratio", "jaw_width", "upper_third_height"} <= flagged
    scored_inputs = {i for c in run["good"]["categories"] for m in c["metrics"] for i in [m["id"]]}
    assert not flagged & scored_inputs
    not_scored = {n["id"] for n in run["good"]["notScored"]}
    assert {"interpupillary_width", "fifths_pct"} <= not_scored
    assert all(f["reason"] for f in run["good"]["flagged"] + run["good"]["notScored"])


def test_confidence_is_separate_and_never_called_high(run):
    c = run["good"]["confidence"]
    assert c["label"] in ("Low", "Moderate") and c["reasons"]
    assert "confidence" not in run["good"]["overall"]


def test_too_little_data_shows_no_score_anywhere(run):
    m = run["thin"]
    assert m["kind"] == "insufficient"
    assert "overall" not in m and "categories" not in m
    assert m["reasons"] and any("3 of the 4 metrics" in r for r in m["reasons"])
    assert all(x["index"] is None and x["indexText"] is None for x in m["metrics"])
    assert m["flagged"]  # what was left out is still explained


@pytest.mark.parametrize("name", ["unavailable", "null_index", "too_high", "negative", "string_index",
                                  "no_tier", "bad_category", "no_categories"])
def test_an_incomplete_or_invalid_result_never_becomes_a_score(run, name):
    m = run[name]
    assert m["kind"] == "unavailable", name
    assert "overall" not in m and "categories" not in m
    assert m["reasons"]


def test_the_model_follows_the_analysis_it_is_given_and_nothing_else(run):
    other = run["other_analysis"]
    assert other["analysisId"] == "other" and other["overall"]["index"] == 12.0
    assert run["good"]["analysisId"] != other["analysisId"]


def test_no_text_in_any_state_contains_nan_or_undefined(run):
    for name in ("good", "thin", "unavailable", "old", "none"):
        text = json.dumps(run[name])
        assert "NaN" not in text and "undefined" not in text, name


def test_number_wording(run):
    f = run["formats"]
    assert f["deg"] == "6.5\u00b0" and f["ratio"] == "1.2" and f["nan"] == "not available"
    assert f["frac"] == "0.03 of the pupil distance"
    assert f["band"] == "Target: 5\u00b0 to 8\u00b0" and f["exact"] == "Target: 1"
    assert f["lower"] == "Target: no difference. Lower is better."
    assert f["fall"] == "The index falls to 0 when the value is 10\u00b0 away from the target."
