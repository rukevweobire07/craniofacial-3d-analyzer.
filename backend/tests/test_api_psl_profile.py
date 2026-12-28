"""
The published PSL profile (GET /api/psl/profile).

The profile page is only honest if it describes what the engine really does.
The key test here rebuilds an index from the published numbers alone, with no
call into psl.py's scoring code, and checks it equals the engine's answer.
"""

import json

import numpy as np
import pytest

pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from backend.app import definitions, main, psl


@pytest.fixture()
def profile():
    response = TestClient(main.app).get("/api/psl/profile")
    assert response.status_code == 200
    return response.json()


def test_the_endpoint_publishes_the_profile_identity_and_gates(profile):
    assert profile["id"] == psl.PROFILE_ID and profile["version"] == psl.PROFILE_VERSION
    assert profile["gates"] == {"min_metrics": 4, "min_categories": 3,
                                "blocking_quality_checks": ["face_in_frame"]}
    assert "not a percentile" in profile["disclaimer"]


def test_every_metric_publishes_its_target_falloff_weight_and_provenance(profile):
    assert len(profile["metrics"]) == 4
    for m in profile["metrics"]:
        assert m["band"][0] <= m["band"][1] and m["falloff"] > 0 and m["weight"] > 0
        assert m["provenance"]["target"] in profile["provenance_labels"]
        assert m["provenance"]["curve"] in profile["provenance_labels"]
        assert m["provenance"]["target_note"]


def test_provenance_labels_do_not_overclaim(profile):
    labels = profile["provenance_labels"]
    assert "not from a cited study" in labels["community_convention"].lower()
    assert "not population data" in labels["classical_canon"].lower()
    assert all(m["provenance"]["target"] != "literature" for m in profile["metrics"])


def test_the_eligibility_table_covers_every_measurement_exactly_once(profile):
    ids = [row["id"] for row in profile["eligibility"]]
    assert sorted(ids) == sorted(m["id"] for m in definitions.MEASUREMENTS)
    assert all(row["reason"] for row in profile["eligibility"])


def test_flagged_and_unreliable_measurements_are_never_listed_as_scored(profile):
    status = {m["id"]: m["status"] for m in definitions.MEASUREMENTS}
    for row in profile["eligibility"]:
        if row["role"] == "scored":
            assert status[row["id"]] == "approximate"
        if status[row["id"]] in ("needs_verification", "unreliable") and "duplicate_of" not in \
                next(m for m in definitions.MEASUREMENTS if m["id"] == row["id"]):
            assert row["role"] == "flagged"


def test_the_two_unsuitable_measurements_are_excluded_with_their_reasons(profile):
    rows = {r["id"]: r for r in profile["eligibility"]}
    assert rows["interpupillary_width"]["code"] == "calibration_constant"
    assert rows["fifths_pct"]["code"] == "no_valid_target"


def test_the_method_is_published_as_plain_steps(profile):
    text = " ".join(profile["method"])
    assert "100 x max(0, 1 - d / falloff)" in text and "never high" in text
    assert len(profile["method"]) >= 8


def test_the_profile_is_strict_json_and_matches_the_one_in_analyses(profile):
    json.dumps(profile, allow_nan=False)
    from backend.tests.test_api import StubExtractor, make_client, png_bytes, post
    body = post(make_client(StubExtractor()), png_bytes()).json()
    assert body["psl"]["profile"] == {"id": profile["id"], "version": profile["version"]}


def test_a_published_result_can_be_reproduced_from_the_published_numbers_alone(profile):
    """Re-score random faces using only what the endpoint publishes."""
    methods = {
        "identity": lambda v: v[0],
        "mean": lambda v: sum(v) / len(v),
        "ratio": lambda v: v[0] / v[1],
        "over_ipd": lambda v: v[0] / 63.0,
    }
    by_id = {m["id"]: m for m in definitions.MEASUREMENTS}
    for seed in range(25):
        rng = np.random.default_rng(seed)
        tilt = rng.uniform(-10, 25, 2)
        measurements = {
            "angles_deg": {"right_canthal_tilt": float(tilt[0]), "left_canthal_tilt": float(tilt[1]),
                           "canthal_tilt_diff": float(abs(tilt[0] - tilt[1]))},
            "symmetry": {"eye_height_diff": float(rng.uniform(0, 6))},
            "distances": {"mid_third_height": float(rng.uniform(8, 50)),
                          "lower_third_height": float(rng.uniform(8, 50))},
        }
        metric_index = {}
        for m in profile["metrics"]:
            values = []
            for i in m["inputs"]:
                node = measurements
                for key in by_id[i]["value_path"]:
                    node = node[key]
                values.append(node)
            x = methods[m["derive"]](values)
            low, high = m["band"]
            d = 0 if low <= x <= high else min(abs(x - low), abs(x - high))
            metric_index[m["id"]] = (m["category"], m["weight"], 100 * max(0, 1 - d / m["falloff"]))
        cats = {}
        for cat, w, idx in metric_index.values():
            cats.setdefault(cat, []).append((w, idx))
        cat_index = {c: sum(w * i for w, i in v) / sum(w for w, _ in v) for c, v in cats.items()}
        overall = sum(cat_index.values()) / len(cat_index)  # every category weight is 1.0
        assert all(c["weight"] == 1.0 for c in profile["categories"].values())
        assert psl.evaluate(measurements, [])["overall"]["index"] == pytest.approx(overall, abs=0.051)  # engine rounds only the final number
