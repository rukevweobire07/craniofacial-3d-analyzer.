"""
The measurement scale comes from assuming the two iris centres are 63 mm
apart. If that distance cannot be established, analysis must stop with a
clear error. It must never carry on and return unscaled numbers as if they
were estimated millimetres.
"""

import numpy as np
import pytest

from backend.app import geometry
from backend.app.geometry import (
    MIN_IPD,
    REFERENCE_IPD_MM,
    CalibrationError,
    scale_to_reference_ipd,
)


def face(right=(-20.0, 0.0, 0.0), left=(20.0, 0.0, 0.0)):
    v = np.zeros((478, 3))
    v[468], v[473] = right, left
    v[152] = [0.0, -100.0, 0.0]  # some other point, to see it scaled too
    return v


def test_the_reference_distance_is_63_mm():
    assert REFERENCE_IPD_MM == 63.0


def test_valid_distance_scales_the_irises_to_exactly_63_mm():
    scaled, ipd = scale_to_reference_ipd(face())  # irises 40 apart
    assert ipd == pytest.approx(40.0)
    assert np.linalg.norm(scaled[468] - scaled[473]) == pytest.approx(63.0)


def test_every_point_gets_the_same_factor():
    scaled, ipd = scale_to_reference_ipd(face())
    factor = 63.0 / 40.0
    assert scaled[152, 1] == pytest.approx(-100.0 * factor)
    assert scaled[468, 0] == pytest.approx(-20.0 * factor)


def test_the_input_is_not_changed():
    v = face()
    before = v.copy()
    scale_to_reference_ipd(v)
    assert np.array_equal(v, before)


def test_depth_counts_toward_the_distance():
    scaled, ipd = scale_to_reference_ipd(face(right=(0, 0, 0), left=(3, 0, 4)))
    assert ipd == pytest.approx(5.0)


def test_zero_distance_is_refused_with_a_clear_message():
    with pytest.raises(CalibrationError) as err:
        scale_to_reference_ipd(face(right=(5, 5, 0), left=(5, 5, 0)))
    message = str(err.value)
    assert "468" in message and "473" in message
    assert "Cannot set the scale" in message


def test_near_zero_distance_is_refused():
    just_under = MIN_IPD / 2
    with pytest.raises(CalibrationError):
        scale_to_reference_ipd(face(right=(0, 0, 0), left=(just_under, 0, 0)))


def test_a_distance_just_above_the_limit_is_accepted():
    scaled, _ = scale_to_reference_ipd(face(right=(0, 0, 0), left=(MIN_IPD * 2, 0, 0)))
    assert np.all(np.isfinite(scaled))


@pytest.mark.parametrize("bad", [np.nan, np.inf, -np.inf])
@pytest.mark.parametrize("which", ["right", "left"])
def test_non_finite_iris_coordinates_are_refused(bad, which):
    kwargs = {which: (bad, 0.0, 0.0)}
    with pytest.raises(CalibrationError) as err:
        scale_to_reference_ipd(face(**kwargs))
    assert "not finite" in str(err.value)


def test_too_few_landmarks_is_refused():
    with pytest.raises(CalibrationError):
        scale_to_reference_ipd(np.zeros((100, 3)))


def test_the_error_is_a_value_error_so_the_api_answers_422():
    assert issubclass(CalibrationError, ValueError)


# --- the extractor itself, with a stand-in for MediaPipe's detector ---

class _Point:
    def __init__(self, x, y, z=0.0):
        self.x, self.y, self.z = x, y, z


class _FakeResult:
    def __init__(self, points):
        self.face_landmarks = [points]
        self.facial_transformation_matrixes = None


class _FakeDetector:
    def __init__(self, points):
        self.points = points

    def detect(self, _image):
        return _FakeResult(self.points)


def _extractor_with(points):
    pytest.importorskip("mediapipe")
    from backend.app.landmark_extractor import CraniofacialLandmarkExtractor

    extractor = object.__new__(CraniofacialLandmarkExtractor)  # skip loading the model file
    extractor.detector = _FakeDetector(points)
    return extractor


def _points(right_x, left_x):
    pts = [_Point(0.5, 0.5) for _ in range(478)]
    pts[468] = _Point(right_x, 0.5)
    pts[473] = _Point(left_x, 0.5)
    return pts


IMAGE = np.zeros((100, 200, 3), dtype=np.uint8)


def test_extractor_scales_a_normal_face_to_63_mm():
    result = _extractor_with(_points(0.4, 0.6)).extract_from_bgr(IMAGE)
    v = np.array(result["vertices"])
    assert np.linalg.norm(v[468] - v[473]) == pytest.approx(63.0, abs=0.01)
    assert result["ipd_pixels"] == pytest.approx(40.0)


def test_extractor_stops_when_the_irises_coincide():
    with pytest.raises(CalibrationError):
        _extractor_with(_points(0.5, 0.5)).extract_from_bgr(IMAGE)


def test_extractor_stops_when_a_coordinate_is_not_finite():
    with pytest.raises(CalibrationError):
        _extractor_with(_points(float("nan"), 0.6)).extract_from_bgr(IMAGE)
