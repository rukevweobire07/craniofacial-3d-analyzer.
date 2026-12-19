import numpy as np
import pytest

from backend.app.anthropometrics import (
    compute_anthropometrics,
    _dist_3d,
    _canthal_tilt_deg,
)


def make_test_landmarks():
    """
    Create synthetic landmarks with predictable
    coordinates for mathematical testing.
    """

    v = np.zeros((478, 3), dtype=float)

    # Facial thirds: three equal vertical sections
    v[10] = [0, 30, 0]
    v[9] = [0, 20, 0]
    v[2] = [0, 10, 0]
    v[152] = [0, 0, 0]

    # Inner canthi: 30 units apart
    v[133] = [0, 0, 0]
    v[362] = [30, 0, 0]

    # Alar points: 20 units apart
    v[48] = [0, 0, 0]
    v[278] = [20, 0, 0]

    # Outer canthi: controlled vertical differences
    v[33] = [-10, 2, 0]
    v[263] = [40, 3, 0]

    return v


def test_euclidean_distance():
    p1 = np.array([0, 0, 0])
    p2 = np.array([3, 4, 0])

    assert _dist_3d(p1, p2) == pytest.approx(5.0)


def test_equal_facial_thirds():
    result = compute_anthropometrics(
        make_test_landmarks()
    )

    proportions = result["proportions"]

    assert proportions["upper_third_pct"] == pytest.approx(33.33)
    assert proportions["mid_third_pct"] == pytest.approx(33.33)
    assert proportions["lower_third_pct"] == pytest.approx(33.33)


def test_intercanthal_width():
    result = compute_anthropometrics(
        make_test_landmarks()
    )

    assert result["distances"]["intercanthal_width"] == 30.0


def test_alar_width():
    result = compute_anthropometrics(
        make_test_landmarks()
    )

    assert result["distances"]["alar_base_width"] == 20.0


def test_intercanthal_to_alar_ratio():
    result = compute_anthropometrics(
        make_test_landmarks()
    )

    assert result["proportions"]["intercanthal_to_alar_ratio"] == 1.5


def test_canthal_tilt():
    outer = np.array([-10, 2, 0])
    inner = np.array([0, 0, 0])

    angle = _canthal_tilt_deg(outer, inner)

    assert angle == pytest.approx(11.31, abs=0.01)


def test_insufficient_landmarks():
    v = np.zeros((100, 3))

    with pytest.raises(ValueError):
        compute_anthropometrics(v)


def test_invalid_coordinate_dimensions():
    v = np.zeros((478, 2))

    with pytest.raises(ValueError):
        compute_anthropometrics(v)


def test_non_finite_coordinates():
    v = make_test_landmarks()
    v[10, 0] = np.nan

    with pytest.raises(ValueError):
        compute_anthropometrics(v)


def test_zero_alar_width():
    v = make_test_landmarks()
    v[278] = v[48]

    result = compute_anthropometrics(v)

    assert result["proportions"]["intercanthal_to_alar_ratio"] is None


def test_jaw_width_difference_is_unavailable():
    v = make_test_landmarks()
    v[172] = [-60, -5, 0]  # right gonion, far from the midline
    v[397] = [20, -5, 0]   # left gonion, close to it

    result = compute_anthropometrics(v)

    # One jaw width cannot show a left-right difference, so it must not read as 0 mm.
    assert result["symmetry"]["jaw_width_diff"] is None
