"""
The experimental index inside the /analyze response.

The rule these tests protect: adding `psl` must not change anything that was
already in the response, and a problem with the index must never turn a good
analysis into an error. Like test_api.py, they use a stand-in for the face
detector, so they check the web layer, not real photos.
"""

import copy
import logging

import numpy as np
import pytest

pytest.importorskip("httpx")

from backend.app import main, psl
from backend.tests.test_api import StubExtractor, make_client, png_bytes, post

# Every top-level key the response had before the index was added.
EXISTING_KEYS = {
    "analysis_id", "analyzed_at", "measurements", "points", "all_landmarks", "image_size",
    "ipd_pixels", "calibration", "head_pose_deg", "quality", "notes",
}
PSL_KEYS = {
    "mode", "profile", "disclaimer", "metrics", "categories", "coverage", "measurements",
    "status", "insufficient_reasons", "overall", "confidence",
}


def analyze(extractor=None):
    response = post(make_client(extractor or StubExtractor()), png_bytes())
    assert response.status_code == 200, response.text
    return response.json()


class DegenerateLowerThird(StubExtractor):
    """Chin on top of the nose base: a lower third of zero, so no ratio can be calculated."""

    def extract_from_bgr(self, bgr):
        out = super().extract_from_bgr(bgr)
        out["vertices"][152] = list(out["vertices"][2])
        return out


class CroppedFace(StubExtractor):
    """One landmark outside the photo, as when the face runs off the edge."""

    def extract_from_bgr(self, bgr):
        out = super().extract_from_bgr(bgr)
        out["landmarks_2d"][5] = [-40.0, 3.0]
        return out


def test_the_response_keeps_every_existing_key_and_adds_only_psl():
    body = analyze()
    assert EXISTING_KEYS <= set(body)
    assert set(body) - EXISTING_KEYS == {"psl"}


def test_the_existing_values_are_unchanged_by_adding_the_index():
    body = analyze()
    assert body["measurements"]["distances"]["intercanthal_width"] == 30.0
    assert body["image_size"] == [30, 20] and len(body["points"]) == 23
    assert len(body["all_landmarks"]) == 478 and body["head_pose_deg"]["yaw"] == 2.0


def test_the_index_has_the_documented_shape_and_labels():
    result = analyze()["psl"]
    assert set(result) == PSL_KEYS
    assert result["mode"] == "entertainment"
    assert result["profile"] == {"id": psl.PROFILE_ID, "version": psl.PROFILE_VERSION}
    assert "not a percentile" in result["disclaimer"]
    assert result["status"] == "scored"
    assert 0 <= result["overall"]["index"] <= 100 and result["overall"]["tier"] in psl.TIERS


def test_the_index_is_what_the_engine_gives_for_the_same_measurements_and_photo_checks():
    body = analyze()
    assert body["psl"] == psl.evaluate(body["measurements"], body["quality"])


def test_photo_warnings_in_the_response_do_not_change_the_index():
    body = analyze()
    warnings = [c["id"] for c in body["quality"] if c["status"] == "warn"]
    assert warnings  # the 20 x 30 test image trips the resolution and brightness checks
    assert body["psl"]["overall"] == psl.evaluate(body["measurements"], [])["overall"]
    assert body["psl"]["confidence"]["level"] == "low"
    assert body["psl"]["confidence"]["quality_warnings"] == len(warnings)


def test_the_index_never_changes_the_measurements_it_reads():
    body = analyze()
    before = copy.deepcopy(body["measurements"])
    psl.evaluate(body["measurements"], body["quality"])
    assert body["measurements"] == before


def test_a_lower_third_of_zero_gives_an_insufficient_result_not_an_error():
    body = analyze(DegenerateLowerThird())
    result = body["psl"]
    assert result["status"] == "insufficient_data"
    assert result["overall"] == {"index": None, "tier": None}
    assert result["coverage"]["metrics_used"] == 3
    assert any("3 of the 4 metrics" in r for r in result["insufficient_reasons"])
    assert body["measurements"]["distances"]["intercanthal_width"] == 30.0  # the analysis is intact


def test_a_cropped_face_gets_no_index():
    result = analyze(CroppedFace())["psl"]
    assert result["status"] == "insufficient_data" and result["overall"]["index"] is None
    assert any("outside the photo" in r.lower() for r in result["insufficient_reasons"])


def test_a_failure_in_the_index_never_breaks_the_analysis(monkeypatch, caplog):
    def boom(*args, **kwargs):
        raise RuntimeError("scoring blew up")

    monkeypatch.setattr(psl, "evaluate", boom)
    with caplog.at_level(logging.ERROR):
        body = analyze()
    assert EXISTING_KEYS <= set(body)
    assert body["psl"]["status"] == "unavailable"
    assert body["psl"]["overall"] == {"index": None, "tier": None}
    assert "scoring blew up" in caplog.text  # the cause is logged, not hidden


def test_the_response_carries_no_demographic_fields():
    text = str(analyze()["psl"]).lower()
    for key in ("'sex'", "'gender'", "'race'", "'ethnicity'", "'age'", "'percentile'"):
        assert key not in text


def test_the_uploaded_pixels_are_not_part_of_the_index():
    result = analyze()["psl"]
    assert not any(isinstance(v, (bytes, bytearray)) for v in result.values())
    assert "image" not in " ".join(result).lower()
