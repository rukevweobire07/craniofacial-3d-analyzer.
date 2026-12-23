"""
Every analysis says how its scale was set and what that scale does not
guarantee, so a developer reading a response can tell estimated millimetres
from physically measured ones.
"""

import numpy as np
import pytest

pytest.importorskip("httpx")

from backend.app import definitions, geometry
from backend.tests.test_api import StubExtractor, make_client, png_bytes, post


def analysis():
    return post(make_client(StubExtractor()), png_bytes()).json()


def test_every_analysis_has_calibration_metadata():
    body = analysis()
    assert "calibration" in body
    assert body["calibration"]["method"] == "assumed_interpupillary_distance"


def test_it_says_the_scale_is_estimated_not_physical():
    c = analysis()["calibration"]
    assert c["status"] == "estimated"
    assert c["physically_calibrated"] is False
    assert c["estimated_unit"] == "mm"


def test_it_names_the_reference_landmarks_and_distance():
    c = analysis()["calibration"]
    assert c["reference_landmarks"] == [468, 473]
    assert c["assumed_reference_distance_mm"] == 63.0


def test_it_agrees_with_the_constants_the_extractor_really_uses():
    c = definitions.calibration_metadata(10.0)
    assert c["assumed_reference_distance_mm"] == geometry.REFERENCE_IPD_MM
    assert c["reference_landmarks"] == list(geometry.IRIS_LANDMARKS)


def test_the_measured_distance_and_scale_match_the_response():
    body = analysis()
    c = body["calibration"]
    assert c["measured_reference_distance_px"] == body["ipd_pixels"] == 12.5
    # Scale times measured distance gives back the assumed 63 mm.
    assert c["scale_mm_per_pixel"] * c["measured_reference_distance_px"] == pytest.approx(63.0, rel=1e-4)


def test_it_states_what_the_scale_does_not_guarantee():
    c = analysis()["calibration"]
    assert c["scaling_method"]
    assert any("assumed average" in text for text in c["does_not_guarantee"])
    assert any("physical or clinical" in text for text in c["does_not_guarantee"])
    assert c["guarantees"]


def test_the_method_description_has_no_measured_values():
    c = definitions.calibration_metadata()
    assert c["measured_reference_distance_px"] is None
    assert c["scale_mm_per_pixel"] is None


def test_methodology_endpoint_describes_the_method():
    body = make_client(StubExtractor()).get("/api/methodology").json()
    assert body["calibration_model"]["physically_calibrated"] is False
    assert body["calibration"]  # the older list of notes is still there


def test_existing_response_fields_and_engine_labels_are_unchanged():
    body = analysis()
    assert {"analysis_id", "analyzed_at", "measurements", "points", "all_landmarks",
            "image_size", "ipd_pixels", "head_pose_deg", "quality", "notes"} <= set(body)
    # The standalone engine still describes its output generically.
    assert body["measurements"]["distances"]["unit"] == "input_coordinate_units"
    assert body["measurements"]["metadata"]["calibration_status"] == "inherited_from_input"


def test_real_extractor_scale_matches_its_metadata():
    pytest.importorskip("mediapipe")
    from backend.tests.test_calibration import IMAGE, _extractor_with, _points

    result = _extractor_with(_points(0.4, 0.6)).extract_from_bgr(IMAGE)
    c = definitions.calibration_metadata(result["ipd_pixels"])
    v = np.array(result["vertices"])
    iris_mm = np.linalg.norm(v[c["reference_landmarks"][0]] - v[c["reference_landmarks"][1]])
    assert iris_mm == pytest.approx(c["assumed_reference_distance_mm"], abs=0.01)
    assert c["scale_mm_per_pixel"] * result["ipd_pixels"] == pytest.approx(63.0, rel=1e-4)
