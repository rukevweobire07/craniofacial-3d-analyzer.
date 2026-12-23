"""
Property tests for the measurement engine.

The other tests check single numbers on one hand-made face. These check
rules that must hold for any face: moving or resizing a face must change the
numbers in the way geometry says, and a face that cannot give a number must
give None, never NaN or infinity. All faces are built from fixed seeds, so a
failure can be repeated.

Passing these shows the maths behaves consistently. It does not show that
the measurements are accurate on real people.
"""

import math

import numpy as np
import pytest

from backend.app import definitions
from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics

# Rounding steps used by the engine, so a comparison allows exactly that much.
ROUNDING = {"ratio": 0.0011, "%": 0.11, "% of total height": 0.011, "degrees": 0.11}
UNIT_OF = {tuple(m["value_path"]): m["unit"] for m in definitions.MEASUREMENTS}
SEEDS = list(range(8))


def flatten(result):
    """{('distances', 'jaw_width'): 61.2, ('proportions', 'fifths', 0): 30.6, ...}"""
    out = {}
    for section, values in result.items():
        if section == "metadata":
            continue
        for key, value in values.items():
            if key == "unit":
                continue
            if isinstance(value, list):
                for i, item in enumerate(value):
                    out[(section, key, i)] = item
            else:
                out[(section, key)] = value
    return out


def unit_of(path):
    return UNIT_OF[path[:2]]


def is_length(path):
    return unit_of(path).startswith("mm")


def tolerance(path, scale=1.0):
    unit = unit_of(path)
    if unit.startswith("mm"):
        return 0.005 * (1 + scale) + 1e-9  # rounded to 2 decimals before and after
    return ROUNDING[unit]


def seeded_face(seed):
    """The hand-made symmetric face with seeded noise: a different, asymmetric face per seed."""
    rng = np.random.default_rng(seed)
    base = np.zeros((478, 3))
    for i, name in enumerate(LANDMARKS):
        base[LANDMARKS[name]] = rng.normal(size=3) * 20
    return base


def plausible_face(psl_landmarks, seed):
    noise = np.random.default_rng(seed).normal(0, 1.5, size=psl_landmarks.shape)
    return psl_landmarks + noise


def numbers(result):
    return {k: v for k, v in flatten(result).items() if v is not None}


def assert_all_finite_or_none(result):
    for path, value in flatten(result).items():
        if value is None:
            continue
        assert isinstance(value, (int, float, np.floating)), path
        assert math.isfinite(value), (path, value)


# ---------------------------------------------------------------- A. translation

@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("shift", [(100.0, -50.0, 30.0), (-7.0, 0.0, 0.0), (0.0, 1000.0, -1000.0)])
def test_translation_does_not_change_any_measurement(seed, shift):
    face = seeded_face(seed)
    before = flatten(compute_anthropometrics(face))
    after = flatten(compute_anthropometrics(face + np.array(shift)))

    assert before.keys() == after.keys()
    for path, value in before.items():
        if value is None:
            assert after[path] is None, path
        else:
            assert after[path] == pytest.approx(value, abs=1e-9), path


# ---------------------------------------------------------------- B. uniform scaling

@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("scale", [0.5, 2.0, 3.7])
def test_lengths_scale_by_the_factor(seed, scale):
    face = seeded_face(seed)
    before = flatten(compute_anthropometrics(face))
    after = flatten(compute_anthropometrics(face * scale))

    checked = 0
    for path, value in before.items():
        if value is not None and is_length(path):
            assert after[path] == pytest.approx(value * scale, abs=tolerance(path, scale)), path
            checked += 1
    assert checked >= 15  # the distances, fifths and height differences


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("scale", [0.5, 2.0, 3.7])
def test_ratios_percentages_and_angles_do_not_change_with_size(seed, scale):
    face = seeded_face(seed)
    before = flatten(compute_anthropometrics(face))
    after = flatten(compute_anthropometrics(face * scale))

    checked = 0
    for path, value in before.items():
        if is_length(path):
            continue
        if value is None:
            assert after[path] is None, path
        else:
            assert after[path] == pytest.approx(value, abs=tolerance(path)), path
            checked += 1
    assert checked >= 15


@pytest.mark.parametrize("seed", SEEDS)
def test_a_missing_value_stays_missing_after_scaling(seed):
    face = seeded_face(seed)
    for scale in (0.5, 3.0):
        before = flatten(compute_anthropometrics(face))
        after = flatten(compute_anthropometrics(face * scale))
        assert {p for p, v in before.items() if v is None} == {p for p, v in after.items() if v is None}


# ---------------------------------------------------------------- C. degenerate geometry

def collapse(face, a, b):
    """Move landmark a onto landmark b."""
    face = face.copy()
    face[LANDMARKS[a]] = face[LANDMARKS[b]]
    return face


def test_zero_interpupillary_separation(psl_landmarks):
    result = compute_anthropometrics(collapse(psl_landmarks, "right_pupil", "left_pupil"))
    assert result["distances"]["interpupillary_width"] == 0.0
    assert result["proportions"]["fifths"] is None
    assert result["proportions"]["fifths_pct"] is None
    assert_all_finite_or_none(result)


def test_zero_alar_width(psl_landmarks):
    result = compute_anthropometrics(collapse(psl_landmarks, "right_alar_point", "left_alar_point"))
    assert result["distances"]["alar_base_width"] == 0.0
    assert result["proportions"]["intercanthal_to_alar_ratio"] is None
    assert_all_finite_or_none(result)


def test_zero_midface_height(psl_landmarks):
    flat_midface = psl_landmarks.copy()
    flat_midface[LANDMARKS["glabella_approx"]][1] = flat_midface[LANDMARKS["subnasale_approx"]][1]
    result = compute_anthropometrics(flat_midface)
    assert result["distances"]["mid_third_height"] == 0.0
    assert result["proportions"]["midface_ratio"] is None
    assert result["proportions"]["chin_projection_ratio"] is None
    assert_all_finite_or_none(result)


def test_zero_upper_face_height(psl_landmarks):
    flat = psl_landmarks.copy()
    flat[LANDMARKS["trichion_approx"]][1] = flat[LANDMARKS["subnasale_approx"]][1]
    result = compute_anthropometrics(flat)
    assert result["distances"]["upper_face_height"] == 0.0
    assert result["proportions"]["fwh_ratio"] is None
    assert_all_finite_or_none(result)


@pytest.mark.parametrize("a, b, undefined, still_defined", [
    # A canthal tilt line with no length has no direction. The difference needs both eyes.
    ("right_outer_canthus", "right_inner_canthus",
     ["right_canthal_tilt", "canthal_tilt_diff"], ["left_canthal_tilt"]),
    ("left_outer_canthus", "left_inner_canthus",
     ["left_canthal_tilt", "canthal_tilt_diff"], ["right_canthal_tilt"]),
    # A jaw angle with a zero-length arm. The mean needs both sides.
    ("right_gonion", "menton", ["right_jaw_angle", "mean_jaw_angle"], ["left_jaw_angle"]),
    ("left_gonion", "menton", ["left_jaw_angle", "mean_jaw_angle"], ["right_jaw_angle"]),
    ("right_gonion", "right_zygion", ["right_jaw_angle", "mean_jaw_angle"], ["left_jaw_angle"]),
    ("left_gonion", "left_zygion", ["left_jaw_angle", "mean_jaw_angle"], ["right_jaw_angle"]),
])
def test_coincident_points_in_an_angle_give_none_not_a_made_up_number(
    psl_landmarks, a, b, undefined, still_defined
):
    result = compute_anthropometrics(collapse(psl_landmarks, a, b))
    assert_all_finite_or_none(result)
    for name in undefined:
        assert result["angles_deg"][name] is None, name
    for name in still_defined:
        assert result["angles_deg"][name] is not None, name


def test_an_undefined_tilt_difference_is_none_in_the_symmetry_section_too(psl_landmarks):
    result = compute_anthropometrics(collapse(psl_landmarks, "right_outer_canthus", "right_inner_canthus"))
    assert result["symmetry"]["canthal_tilt_diff"] is None


def test_a_level_eye_is_zero_degrees_not_none(psl_landmarks):
    # Zero is a real answer when the outer and inner canthus are at the same height.
    angles = compute_anthropometrics(psl_landmarks)["angles_deg"]
    assert angles["right_canthal_tilt"] == 0.0
    assert angles["left_canthal_tilt"] == 0.0
    assert angles["canthal_tilt_diff"] == 0.0


def test_every_landmark_at_one_point(psl_landmarks):
    result = compute_anthropometrics(np.zeros((478, 3)))
    assert_all_finite_or_none(result)
    assert result["proportions"]["fwh_ratio"] is None
    assert result["proportions"]["fifths"] is None


def test_a_face_far_too_small_to_measure_gives_none_not_nan(psl_landmarks):
    result = compute_anthropometrics(psl_landmarks * 1e-9)
    assert_all_finite_or_none(result)
    assert result["proportions"]["fwh_ratio"] is None


# ---------------------------------------------------------------- D. numerical stability

@pytest.mark.parametrize("seed", range(40))
def test_random_faces_give_finite_numbers(seed):
    assert_all_finite_or_none(compute_anthropometrics(seeded_face(seed)))


@pytest.mark.parametrize("scale", [1e-3, 1.0, 1e3, 1e6])
def test_a_wide_range_of_sizes_stays_finite(psl_landmarks, scale):
    assert_all_finite_or_none(compute_anthropometrics(psl_landmarks * scale))


@pytest.mark.parametrize("seed", range(10))
def test_plausible_asymmetric_faces_give_numbers_for_every_measurement_that_can_be_defined(psl_landmarks, seed):
    result = compute_anthropometrics(plausible_face(psl_landmarks, seed))
    assert_all_finite_or_none(result)
    missing = {p for p, v in flatten(result).items() if v is None}
    # jaw_width_diff is a documented placeholder that is always None.
    assert missing == {("symmetry", "jaw_width_diff")}


def test_the_same_input_always_gives_the_same_output():
    face = seeded_face(3)
    assert compute_anthropometrics(face) == compute_anthropometrics(face.copy())
