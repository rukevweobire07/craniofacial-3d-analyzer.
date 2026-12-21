"""
Known-answer tests for the PSL distances and proportions.

They check the arithmetic on a hand-made face (see conftest.py), not the
science: PSL ranges are community conventions, not validated standards.
"""

import pytest

from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics


def test_widths_across_the_eyes(psl_landmarks):
    d = compute_anthropometrics(psl_landmarks)["distances"]

    assert d["interpupillary_width"] == 40.0
    assert d["outer_intercanthal_width"] == 60.0
    assert d["intercanthal_width"] == 20.0


def test_fifths_in_mm_and_as_percent_of_pupil_distance(psl_landmarks):
    p = compute_anthropometrics(psl_landmarks)["proportions"]

    assert p["fifths"] == [10.0, 10.0, 20.0, 10.0, 10.0]
    assert p["fifths_pct"] == [25.0, 25.0, 50.0, 25.0, 25.0]


def test_fifths_add_up_to_the_outer_intercanthal_width(psl_landmarks):
    result = compute_anthropometrics(psl_landmarks)

    # True here because the corners and pupils lie on one line.
    assert sum(result["proportions"]["fifths"]) == result["distances"]["outer_intercanthal_width"]


def test_fifths_are_none_not_empty_when_the_pupils_coincide(psl_landmarks):
    psl_landmarks[473] = psl_landmarks[468]

    proportions = compute_anthropometrics(psl_landmarks)["proportions"]

    assert proportions["fifths"] is None
    assert proportions["fifths_pct"] is None


def test_fifths_percent_is_none_when_the_pupils_coincide(psl_landmarks):
    psl_landmarks[LANDMARKS["left_pupil"]] = psl_landmarks[LANDMARKS["right_pupil"]]

    assert compute_anthropometrics(psl_landmarks)["proportions"]["fifths_pct"] is None


def test_face_width_to_height_ratio(psl_landmarks):
    result = compute_anthropometrics(psl_landmarks)

    # Bizygomatic width 60 / (trichion to subnasale = 50).
    assert result["distances"]["bizygomatic_width"] == 60.0
    assert result["distances"]["upper_face_height"] == 50.0
    assert result["proportions"]["fwh_ratio"] == pytest.approx(1.2)


def test_fwhr_is_none_when_the_cheekbones_coincide(psl_landmarks):
    psl_landmarks[LANDMARKS["left_zygion"]] = psl_landmarks[LANDMARKS["right_zygion"]]

    assert compute_anthropometrics(psl_landmarks)["proportions"]["fwh_ratio"] is None


def test_jaw_and_chin(psl_landmarks):
    result = compute_anthropometrics(psl_landmarks)

    assert result["distances"]["jaw_width"] == 60.0
    assert result["distances"]["chin_projection"] == 20.0
    # Lower third 20 / middle third 30.
    assert result["proportions"]["chin_projection_ratio"] == pytest.approx(0.667)


def test_alar_width_and_nasal_width_are_the_same_measurement(psl_landmarks):
    d = compute_anthropometrics(psl_landmarks)["distances"]

    assert d["alar_base_width"] == 24.0
    assert d["nasal_width"] == d["alar_base_width"]


def test_midface_ratio_is_none_when_the_middle_third_is_flat(psl_landmarks):
    psl_landmarks[LANDMARKS["glabella_approx"]] = psl_landmarks[LANDMARKS["subnasale_approx"]]

    assert compute_anthropometrics(psl_landmarks)["proportions"]["midface_ratio"] is None
