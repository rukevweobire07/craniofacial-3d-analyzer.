"""
Property tests for the experimental PSL index.

test_psl.py checks single worked examples. These check rules that must hold for
any input: indices stay in range, a worse value never scores better, key order
and photo warnings cannot change a score, and missing data never turns into a
number or an error. Inputs come from fixed seeds so a failure can be repeated.

Passing them shows the scoring maths is consistent. It does not show that the
index means anything about a real face.
"""

import json

import numpy as np
import pytest

from backend.app import psl

SEEDS = range(40)


def random_analysis(rng):
    tilt_r, tilt_l = rng.uniform(-20, 30, 2)
    return {
        "angles_deg": {"right_canthal_tilt": float(tilt_r), "left_canthal_tilt": float(tilt_l),
                       "canthal_tilt_diff": float(abs(tilt_r - tilt_l))},
        "symmetry": {"eye_height_diff": float(rng.uniform(0, 8))},
        "distances": {"mid_third_height": float(rng.uniform(5, 60)),
                      "lower_third_height": float(rng.uniform(5, 60))},
    }


@pytest.mark.parametrize("seed", SEEDS)
def test_every_index_stays_between_0_and_100_and_the_overall_sits_among_the_categories(seed):
    r = psl.evaluate(random_analysis(np.random.default_rng(seed)), [])
    assert r["status"] == "scored"
    for m in r["metrics"]:
        assert 0.0 <= m["index"] <= 100.0
    cats = [c["index"] for c in r["categories"]]
    assert all(0.0 <= c <= 100.0 for c in cats)
    assert min(cats) - 0.05 <= r["overall"]["index"] <= max(cats) + 0.05  # 0.05: rounding to 1 decimal
    assert r["overall"]["tier"] in psl.TIERS


@pytest.mark.parametrize("seed", SEEDS)
def test_moving_a_value_away_from_its_target_never_raises_its_index(seed):
    rng = np.random.default_rng(seed)
    for spec in psl.PROFILE["metrics"]:
        low, high = spec["band"]
        start = float(rng.uniform(high, high + 2 * spec["falloff"]))
        step = float(rng.uniform(0, spec["falloff"]))
        assert psl._normalise(start + step, spec) <= psl._normalise(start, spec) + 1e-9
        below = float(rng.uniform(low - 2 * spec["falloff"], low))
        assert psl._normalise(below - step, spec) <= psl._normalise(below, spec) + 1e-9


@pytest.mark.parametrize("seed", SEEDS)
def test_key_order_and_photo_warnings_cannot_change_the_index(seed):
    rng = np.random.default_rng(seed)
    m = random_analysis(rng)
    shuffled = {g: dict(reversed(list(v.items()))) for g, v in reversed(list(m.items()))}
    warns = [{"id": "yaw", "label": "Head turn", "status": "warn"},
             {"id": "brightness", "label": "Brightness", "status": "warn"}]
    base = psl.evaluate(m, [])
    for other in (psl.evaluate(shuffled, []), psl.evaluate(m, warns)):
        assert other["overall"] == base["overall"]
        assert [x["index"] for x in other["metrics"]] == [x["index"] for x in base["metrics"]]


@pytest.mark.parametrize("seed", SEEDS)
def test_the_height_ratio_ignores_the_size_of_the_face(seed):
    rng = np.random.default_rng(seed)
    m = random_analysis(rng)
    k = float(rng.uniform(0.5, 2.0))
    bigger = json.loads(json.dumps(m))
    for key in ("mid_third_height", "lower_third_height"):
        bigger["distances"][key] *= k
    a = next(x for x in psl.evaluate(m, [])["metrics"] if x["id"] == "mid_to_lower_third_ratio")
    b = next(x for x in psl.evaluate(bigger, [])["metrics"] if x["id"] == "mid_to_lower_third_ratio")
    assert a["index"] == pytest.approx(b["index"], abs=0.11)  # both rounded to 1 decimal


@pytest.mark.parametrize("seed", SEEDS)
def test_missing_values_never_become_numbers_or_errors(seed):
    rng = np.random.default_rng(seed)
    m = random_analysis(rng)
    paths = [("angles_deg", "right_canthal_tilt"), ("angles_deg", "left_canthal_tilt"),
             ("angles_deg", "canthal_tilt_diff"), ("symmetry", "eye_height_diff"),
             ("distances", "mid_third_height"), ("distances", "lower_third_height")]
    dropped = [p for p in paths if rng.random() < 0.4]
    for group, key in dropped:
        m[group][key] = None if rng.random() < 0.5 else float("nan")
    r = psl.evaluate(m, [])
    json.dumps(r, allow_nan=False)  # no NaN or infinity anywhere in the output
    if dropped:
        assert r["status"] == "insufficient_data" and r["overall"]["index"] is None
        assert all(x["index"] is None for x in r["metrics"])
    else:
        assert r["status"] == "scored"


def test_a_lower_third_of_zero_is_missing_not_a_division_error():
    m = random_analysis(np.random.default_rng(0))
    m["distances"]["lower_third_height"] = 0.0
    r = psl.evaluate(m, [])
    assert r["status"] == "insufficient_data"
    assert next(x for x in r["metrics"] if x["id"] == "mid_to_lower_third_ratio")["state"] == "missing"
