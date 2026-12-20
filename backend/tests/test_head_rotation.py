"""
Tests for remove_head_rotation (backend/app/geometry.py).

Convention under test: MediaPipe's 4x4 pose matrix M maps the upright face to
the camera, so a face seen turned is  turned = upright @ R.T  (points as rows),
and remove_head_rotation must return the upright face. These tests check the
maths on synthetic points. They do not check it on real photos.
"""

import numpy as np
import pytest

from backend.app.geometry import remove_head_rotation
from backend.tests.test_geometry import rot


def pose_matrix(rotation, scale=1.0, shift=(0.0, 0.0, 0.0)):
    m = np.eye(4)
    m[:3, :3] = scale * rotation
    m[:3, 3] = shift
    return m


@pytest.fixture
def upright():
    return np.random.default_rng(0).normal(0, 30, (50, 3))


def test_identity_matrix_changes_nothing(upright):
    result, pose = remove_head_rotation(upright, np.eye(4))

    assert np.allclose(result, upright)
    assert pose == {"yaw": 0.0, "pitch": 0.0, "roll": 0.0}


def test_a_turned_face_is_turned_back(upright):
    r = rot(25, -10, 6)
    turned = upright @ r.T

    result, _ = remove_head_rotation(turned, pose_matrix(r))

    assert np.allclose(result, upright)


def test_head_pose_matches_the_rotation(upright):
    _, pose = remove_head_rotation(upright @ rot(20, 0, 0).T, pose_matrix(rot(20, 0, 0)))

    assert pose == {"yaw": 20.0, "pitch": 0.0, "roll": 0.0}


def test_scale_and_shift_in_the_matrix_are_ignored(upright):
    r = rot(-15, 8, 3)
    turned = upright @ r.T

    plain, _ = remove_head_rotation(turned, pose_matrix(r))
    busy, _ = remove_head_rotation(turned, pose_matrix(r, scale=7.5, shift=(10, -4, 2)))

    assert np.allclose(busy, plain)


def test_distances_between_points_are_kept(upright):
    r = rot(30, 12, -9)

    result, _ = remove_head_rotation(upright @ r.T, pose_matrix(r))

    assert np.linalg.norm(result[0] - result[1]) == pytest.approx(np.linalg.norm(upright[0] - upright[1]))


def test_no_matrix_leaves_the_points_alone(upright):
    result, pose = remove_head_rotation(upright, None)

    assert np.array_equal(result, upright)
    assert pose is None


def test_the_input_points_are_not_changed(upright):
    before = upright.copy()

    remove_head_rotation(upright, pose_matrix(rot(10, 5, 2)))

    assert np.array_equal(upright, before)


def test_a_mirrored_matrix_is_not_applied(upright):
    # diag(-1, 1, 1) has determinant -1: it is a mirror image, not a rotation.
    # Applying it would flip the face left to right.
    mirror = pose_matrix(np.diag([-1.0, 1.0, 1.0]))

    result, pose = remove_head_rotation(upright, mirror)

    assert np.array_equal(result, upright)
    assert pose is None


def test_a_matrix_with_invalid_numbers_is_not_applied(upright):
    bad = pose_matrix(rot(10, 0, 0))
    bad[0, 0] = np.nan

    result, pose = remove_head_rotation(upright, bad)

    assert np.array_equal(result, upright)
    assert pose is None


def test_a_matrix_of_the_wrong_size_is_not_applied(upright):
    result, pose = remove_head_rotation(upright, np.eye(2))

    assert np.array_equal(result, upright)
    assert pose is None
