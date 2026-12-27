"""
The experimental PSL index: profile integrity, eligibility, normalisation,
aggregation, the insufficient-data state and the separation of confidence from
the score. Every expected number below is worked out by hand in a comment.
"""

import copy
import json

import pytest

from backend.app import definitions, psl

OK_QUALITY = [{"id": "yaw", "label": "Head turn (yaw)", "status": "ok"}]


def analysis(**over):
    """Measurements for which every profile metric can be calculated."""
    m = {
        "angles_deg": {"right_canthal_tilt": 2.0, "left_canthal_tilt": 2.0, "canthal_tilt_diff": 5.0},
        "symmetry": {"eye_height_diff": 1.89},
        "distances": {"mid_third_height": 12.0, "lower_third_height": 10.0,
                      "interpupillary_width": 63.0, "bizygomatic_width": 130.0},
        "proportions": {"fifths_pct": [30, 20, 50, 20, 30], "fwh_ratio": 1.9, "upper_third_pct": 20.0},
    }
    for group, values in over.items():
        m.setdefault(group, {}).update(values)
    return m


def metric(result, metric_id):
    return next(m for m in result["metrics"] if m["id"] == metric_id)


# ---------------- the profile itself ----------------

def test_the_profile_declares_everything_a_score_depends_on():
    for spec in psl.PROFILE["metrics"]:
        assert spec["direction"] in ("target_band", "lower_is_better"), spec["id"]
        low, high = spec["band"]
        assert low <= high and spec["falloff"] > 0 and spec["weight"] > 0, spec["id"]
        assert spec["category"] in psl.PROFILE["categories"], spec["id"]
        assert spec["provenance"]["target"] in psl.PROVENANCE_KINDS, spec["id"]
        assert spec["provenance"]["target_note"], spec["id"]
        assert spec["provenance"]["curve"] == "design_choice", spec["id"]


def test_nothing_is_called_literature_without_a_citation():
    for spec in psl.PROFILE["metrics"]:
        prov = spec["provenance"]
        if prov["target"] == psl.LITERATURE:
            assert prov.get("citation"), spec["id"]
    # The profile has no cited study today, so none may claim to be one.
    assert all(s["provenance"]["target"] != psl.LITERATURE for s in psl.PROFILE["metrics"])


def test_every_input_exists_is_approximate_and_is_not_an_alias():
    by_id = {m["id"]: m for m in definitions.MEASUREMENTS}
    for spec in psl.PROFILE["metrics"]:
        for i in spec["inputs"]:
            assert i in by_id, i
            assert by_id[i]["status"] == "approximate", i
            assert "duplicate_of" not in by_id[i] and i not in psl.EXTRA_ALIASES, i


def test_no_measurement_feeds_two_metrics():
    seen = {}
    for spec in psl.PROFILE["metrics"]:
        for i in spec["inputs"]:
            canonical = psl.EXTRA_ALIASES.get(i, definitions.canonical_measurement_id(i))
            assert canonical not in seen, f"{canonical} used by {seen.get(canonical)} and {spec['id']}"
            seen[canonical] = spec["id"]


def test_no_metric_depends_on_the_assumed_63_mm_scale():
    by_id = {m["id"]: m for m in definitions.MEASUREMENTS}
    for spec in psl.PROFILE["metrics"]:
        in_mm = [i for i in spec["inputs"] if "mm" in by_id[i]["unit"]]
        if in_mm:
            assert spec["derive"] in ("ratio", "over_ipd"), spec["id"]


def test_the_pupil_distance_really_is_a_constant_and_is_not_scored():
    ids = {i for s in psl.PROFILE["metrics"] for i in s["inputs"]}
    assert "interpupillary_width" not in ids
    result = psl.evaluate(analysis(), OK_QUALITY)
    row = next(r for r in result["measurements"] if r["id"] == "interpupillary_width")
    assert row["role"] == "excluded" and row["code"] == "calibration_constant"


def test_the_published_profile_is_a_copy_and_json_ready():
    published = psl.describe_profile()
    json.dumps(published)
    published["metrics"][0]["weight"] = 99
    assert psl.PROFILE["metrics"][0]["weight"] == 1.0
    assert published["version"] == psl.PROFILE_VERSION


# ---------------- normalisation ----------------

BAND = {"band": [5.0, 8.0], "falloff": 10.0}
LOWER = {"band": [0.0, 0.0], "falloff": 10.0}


@pytest.mark.parametrize("value,expected", [
    (5.0, 100.0), (6.5, 100.0), (8.0, 100.0),   # inside the band
    (3.0, 80.0), (10.0, 80.0),                  # 2 outside either edge: 100 * (1 - 2/10)
    (-5.0, 0.0), (18.0, 0.0),                   # exactly one falloff away
    (-40.0, 0.0), (90.0, 0.0),                  # far away stays at 0, never negative
])
def test_band_normalisation(value, expected):
    assert psl._normalise(value, BAND) == pytest.approx(expected)


@pytest.mark.parametrize("value,expected", [(0.0, 100.0), (2.5, 75.0), (10.0, 0.0), (25.0, 0.0)])
def test_lower_is_better_normalisation(value, expected):
    assert psl._normalise(value, LOWER) == pytest.approx(expected)


# ---------------- a result worked out by hand ----------------

def test_a_known_input_gives_the_hand_calculated_result():
    r = psl.evaluate(analysis(), OK_QUALITY)
    # mean tilt 2 is 3 below the 5-8 band: 100 * (1 - 3/10)        = 70
    # tilt difference 5 degrees: 100 * (1 - 5/10)                  = 50
    # eye height 1.89 mm / 63 = 0.03: 100 * (1 - 0.03/0.05)        = 40
    # mid/lower = 12/10 = 1.2, 0.2 from 1.0: 100 * (1 - 0.2/0.5)   = 60
    assert [metric(r, i)["index"] for i in
            ("mean_canthal_tilt", "canthal_tilt_symmetry", "eye_level_symmetry", "mid_to_lower_third_ratio")
            ] == pytest.approx([70, 50, 40, 60])
    cats = {c["id"]: c["index"] for c in r["categories"]}
    assert cats == pytest.approx({"eyes": 70, "symmetry": 45, "proportions": 60})  # symmetry = (50 + 40) / 2
    assert r["overall"]["index"] == pytest.approx(58.3)                            # (70 + 45 + 60) / 3
    assert r["overall"]["tier"] == "HTN"                                           # bin 3 of 6 (50 to 66.7)
    assert r["status"] == "scored" and r["insufficient_reasons"] == []


def test_the_same_input_always_gives_the_same_output():
    first = json.dumps(psl.evaluate(analysis(), OK_QUALITY), sort_keys=True)
    second = json.dumps(psl.evaluate(copy.deepcopy(analysis()), OK_QUALITY), sort_keys=True)
    assert first == second


def test_every_measurement_appears_once_in_the_audit_with_a_reason():
    r = psl.evaluate(analysis(), OK_QUALITY)
    ids = [row["id"] for row in r["measurements"]]
    assert sorted(ids) == sorted(m["id"] for m in definitions.MEASUREMENTS)
    assert all(row["reason"] and row["role"] in ("scored", "flagged", "excluded") for row in r["measurements"])
    roles = {row["id"]: row["role"] for row in r["measurements"]}
    assert roles["bizygomatic_width"] == "flagged" and roles["upper_third_height"] == "flagged"
    assert roles["right_canthal_tilt"] == "scored"
    assert roles["symmetry_canthal_tilt_diff"] == "excluded"


# ---------------- flagged and unreliable measurements ----------------

def test_flagged_and_unreliable_values_cannot_change_the_score():
    base = psl.evaluate(analysis(), OK_QUALITY)
    changed = psl.evaluate(analysis(
        distances={"bizygomatic_width": 999.0, "interpupillary_width": 1.0},
        proportions={"fwh_ratio": 0.1, "upper_third_pct": 80.0, "fifths_pct": [1, 1, 1, 1, 1]},
    ), OK_QUALITY)
    assert changed["overall"] == base["overall"]
    assert [m["index"] for m in changed["metrics"]] == [m["index"] for m in base["metrics"]]


def test_a_metric_stops_counting_if_a_definition_is_downgraded(monkeypatch):
    entry = next(m for m in definitions.MEASUREMENTS if m["id"] == "canthal_tilt_diff")
    monkeypatch.setitem(entry, "status", "needs_verification")
    r = psl.evaluate(analysis(), OK_QUALITY)
    assert metric(r, "canthal_tilt_symmetry")["state"] == "ineligible"
    assert r["status"] == "insufficient_data" and r["overall"] == {"index": None, "tier": None}


def test_a_metric_stops_counting_if_its_input_becomes_an_alias(monkeypatch):
    entry = next(m for m in definitions.MEASUREMENTS if m["id"] == "canthal_tilt_diff")
    monkeypatch.setitem(entry, "duplicate_of", "right_canthal_tilt")
    r = psl.evaluate(analysis(), OK_QUALITY)
    assert metric(r, "canthal_tilt_symmetry")["state"] == "ineligible"


# ---------------- missing data and the insufficient state ----------------

def test_a_missing_value_is_left_out_and_never_scored_as_zero():
    m = analysis()
    m["angles_deg"]["canthal_tilt_diff"] = None
    r = psl.evaluate(m, OK_QUALITY)
    row = metric(r, "canthal_tilt_symmetry")
    assert row["state"] == "missing" and row["value"] is None and row["index"] is None


def test_too_few_metrics_gives_no_score_no_tier_and_says_why():
    m = analysis()
    m["symmetry"]["eye_height_diff"] = None
    r = psl.evaluate(m, OK_QUALITY)
    assert r["status"] == "insufficient_data"
    assert r["overall"] == {"index": None, "tier": None}
    assert all(c["index"] is None for c in r["categories"])
    assert all(x["index"] is None for x in r["metrics"])  # no partial scores leak out
    assert r["coverage"]["metrics_used"] == 3 and r["coverage"]["metrics_required"] == 4
    assert any("3 of the 4 metrics" in reason for reason in r["insufficient_reasons"])
    assert r["confidence"]["level"] == "insufficient"


def test_an_empty_analysis_is_insufficient_not_an_error():
    r = psl.evaluate({}, [])
    assert r["status"] == "insufficient_data" and r["coverage"]["metrics_used"] == 0


def test_non_numbers_are_treated_as_missing():
    m = analysis()
    m["angles_deg"]["right_canthal_tilt"] = float("nan")
    m["angles_deg"]["left_canthal_tilt"] = "2"
    assert metric(psl.evaluate(m, OK_QUALITY), "mean_canthal_tilt")["state"] == "missing"


def test_a_cropped_face_blocks_the_score():
    cropped = [{"id": "face_in_frame", "label": "Landmarks outside the photo", "status": "warn"}]
    r = psl.evaluate(analysis(), cropped)
    assert r["status"] == "insufficient_data"
    assert any("Landmarks outside the photo" in reason for reason in r["insufficient_reasons"])


# ---------------- confidence is separate from the score ----------------

def test_photo_warnings_lower_confidence_but_not_the_index():
    clean = psl.evaluate(analysis(), OK_QUALITY)
    warned = psl.evaluate(analysis(), [{"id": "yaw", "label": "Head turn (yaw)", "status": "warn"}])
    assert warned["overall"] == clean["overall"]
    assert [m["index"] for m in warned["metrics"]] == [m["index"] for m in clean["metrics"]]
    assert clean["confidence"]["level"] == "moderate" and warned["confidence"]["level"] == "low"
    assert warned["confidence"]["quality_warnings"] == 1


def test_confidence_is_never_high():
    assert psl.evaluate(analysis(), OK_QUALITY)["confidence"]["level"] != "high"


def test_confidence_does_not_appear_inside_any_score_field():
    r = psl.evaluate(analysis(), OK_QUALITY)
    assert set(r["overall"]) == {"index", "tier"}
    assert all("confidence" not in c for c in r["categories"])
    assert all("confidence" not in m for m in r["metrics"])


# ---------------- tiers and wording ----------------

@pytest.mark.parametrize("index,tier", [(0, "Normie"), (16.6, "Normie"), (16.7, "LTN"), (50, "HTN"),
                                        (83.4, "Chad"), (100, "Chad")])
def test_tiers_are_evenly_spaced_bins(index, tier):
    assert psl._tier(index, psl.PROFILE) == tier


def test_the_output_never_carries_demographic_fields():
    text = json.dumps(psl.evaluate(analysis(), OK_QUALITY)).lower()
    for key in ('"sex"', '"gender"', '"race"', '"ethnicity"', '"age"', '"percentile"'):
        assert key not in text


def test_the_disclaimer_denies_the_claims_it_must_deny():
    d = psl.DISCLAIMER.lower()
    for phrase in ("not a percentile", "not clinically validated", "does not infer", "design choice"):
        assert phrase in d


# ---------------- on real engine output ----------------

def test_it_scores_the_output_of_the_real_measurement_engine():
    import math
    import numpy as np
    from backend.app.anthropometrics import compute_anthropometrics

    v = np.zeros((478, 3))
    rise = math.tan(math.radians(6.5)) * 10
    for index, xyz in {133: [-15, 0, 0], 33: [-25, rise, 0], 362: [15, 0, 0], 263: [25, rise, 0],
                       10: [0, 60, 0], 9: [0, 40, 0], 2: [0, 20, 0], 152: [0, 0, 0],
                       468: [-31.5, 0, 0], 473: [31.5, 0, 0]}.items():
        v[index] = xyz
    r = psl.evaluate(compute_anthropometrics(v), OK_QUALITY)
    assert r["status"] == "scored" and r["overall"]["index"] == pytest.approx(100.0)
