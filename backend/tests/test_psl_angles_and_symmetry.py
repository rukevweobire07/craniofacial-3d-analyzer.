"""
Known-answer tests for the PSL jaw angles, eye-opening ratios and
left/right differences, on the hand-made face in conftest.py.
"""

import pytest

from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics


def set_point(v, name, x, y):
    v[LANDMARKS[name]] = [x, y, 0.0]


def test_jaw_angles_are_right_angles_on_the_symmetric_face(psl_landmarks):
    a = compute_anthropometrics(psl_landmarks)["angles_deg"]

    assert a["right_jaw_angle"] == pytest.approx(90.0)
    assert a["left_jaw_angle"] == pytest.approx(90.0)
    assert a["mean_jaw_angle"] == pytest.approx(90.0)


def test_jaw_angle_follows_the_cheekbone_position(psl_landmarks):
    # Cheekbone 10 right and 10 up from the jaw angle: a 45 degree angle.
    set_point(psl_landmarks, "right_zygion", -20, 0)

    a = compute_anthropometrics(psl_landmarks)["angles_deg"]

    assert a["right_jaw_angle"] == pytest.approx(45.0)
    assert a["left_jaw_angle"] == pytest.approx(90.0)
    assert a["mean_jaw_angle"] == pytest.approx(67.5)


def test_jaw_angle_is_none_when_two_points_coincide(psl_landmarks):
    psl_landmarks[LANDMARKS["right_zygion"]] = psl_landmarks[LANDMARKS["right_gonion"]]

    a = compute_anthropometrics(psl_landmarks)["angles_deg"]

    assert a["right_jaw_angle"] is None
    assert a["mean_jaw_angle"] is None
    assert a["left_jaw_angle"] == pytest.approx(90.0)


def test_eye_opening_ratios(psl_landmarks):
    # Eyelid points (indices 159/145 right, 386/374 left) and the eye corners.
    # Right: opening 5 over width 20. Left: opening 4 over width 20.
    psl_landmarks[159] = [-20, 4, 0]
    psl_landmarks[145] = [-20, -1, 0]
    psl_landmarks[386] = [20, 3, 0]
    psl_landmarks[374] = [20, -1, 0]

    p = compute_anthropometrics(psl_landmarks)["proportions"]

    assert p["right_palpebral_fissure_ratio"] == pytest.approx(0.25)
    assert p["left_palpebral_fissure_ratio"] == pytest.approx(0.2)
    assert p["mean_palpebral_fissure_ratio"] == pytest.approx(0.225)


def test_symmetric_face_has_zero_differences(psl_landmarks):
    s = compute_anthropometrics(psl_landmarks)["symmetry"]

    assert s["eye_height_diff"] == 0.0
    assert s["mouth_corner_height_diff"] == 0.0
    assert s["zygion_height_diff"] == 0.0
    assert s["gonion_height_diff"] == 0.0


def test_height_differences_are_measured_per_pair(psl_landmarks):
    set_point(psl_landmarks, "left_outer_canthus", 30, 2)
    set_point(psl_landmarks, "left_mouth_corner", 15, -23)
    set_point(psl_landmarks, "left_zygion", 30, 7)
    set_point(psl_landmarks, "left_gonion", 30, -13)

    s = compute_anthropometrics(psl_landmarks)["symmetry"]

    assert s["eye_height_diff"] == 2.0
    assert s["mouth_corner_height_diff"] == 3.0
    assert s["zygion_height_diff"] == 2.0
    assert s["gonion_height_diff"] == 3.0


def test_height_differences_ignore_which_side_is_higher(psl_landmarks):
    set_point(psl_landmarks, "right_gonion", -30, -4)  # right side 6 higher

    s = compute_anthropometrics(psl_landmarks)["symmetry"]

    assert s["gonion_height_diff"] == 6.0
