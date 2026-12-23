"""
Small pure-maths helpers. No MediaPipe and no OpenCV in here, so they
are easy to test on their own.
"""

import numpy as np

# The scale of every analysis is set by assuming this distance between the
# two iris centres. It is an average, not a measurement of the person.
REFERENCE_IPD_MM = 63.0
# Iris centres closer than this (in image pixels) cannot set a scale.
MIN_IPD = 1e-6
IRIS_LANDMARKS = (468, 473)  # right and left iris centre


class CalibrationError(ValueError):
    """
    The measurement scale could not be established.

    A ValueError, so the web layer already answers it with HTTP 422.
    """


def scale_to_reference_ipd(vertices):
    """
    Scale the points so the two iris centres are REFERENCE_IPD_MM apart.

    Returns (scaled_vertices, ipd) where ipd is the iris distance before
    scaling. Raises CalibrationError if that distance is not a finite number
    above MIN_IPD, because then the numbers would not be estimated
    millimetres and must not be passed on as if they were.
    """
    v = np.asarray(vertices, dtype=np.float64)
    a, b = IRIS_LANDMARKS
    if v.ndim != 2 or v.shape[0] <= max(a, b) or v.shape[1] != 3:
        raise CalibrationError(
            f"Cannot set the scale: expected an (N, 3) landmark array that includes "
            f"the iris landmarks {a} and {b}."
        )
    if not (np.all(np.isfinite(v[a])) and np.all(np.isfinite(v[b]))):
        raise CalibrationError(
            f"Cannot set the scale: the iris landmarks {a} and {b} contain "
            "values that are not finite numbers."
        )

    ipd = float(np.linalg.norm(v[a] - v[b]))
    if not np.isfinite(ipd) or ipd <= MIN_IPD:
        raise CalibrationError(
            f"Cannot set the scale: the two iris centres (landmarks {a} and {b}) are "
            f"{ipd:.3g} pixels apart. The face may be too small, turned too far "
            "from the camera, or the iris landmarks were not found reliably."
        )
    return (v / ipd) * REFERENCE_IPD_MM, ipd


def rotation_to_euler_deg(rotation) -> dict:
    """
    Split a 3x3 rotation matrix into yaw, pitch and roll, in degrees.

    Convention (axes: x right, y up, z toward the camera):
        R = Ry(yaw) @ Rx(pitch) @ Rz(roll)

        yaw   = turning the head left or right (rotation about y)
        pitch = nodding up or down             (rotation about x)
        roll  = tilting the head sideways      (rotation about z)

    The size of each angle is meaningful as "how far from frontal".
    The sign convention has not been validated against real photos,
    so use absolute values for quality checks.
    """
    r = np.asarray(rotation, dtype=np.float64)

    if r.shape != (3, 3) or not np.all(np.isfinite(r)):
        raise ValueError("Expected a finite 3x3 rotation matrix.")

    pitch = np.degrees(np.arcsin(np.clip(-r[1, 2], -1.0, 1.0)))
    yaw = np.degrees(np.arctan2(r[0, 2], r[2, 2]))
    roll = np.degrees(np.arctan2(r[1, 0], r[1, 1]))

    return {
        "yaw": round(float(yaw), 1) + 0.0,  # + 0.0 turns -0.0 into 0.0
        "pitch": round(float(pitch), 1) + 0.0,  # + 0.0 turns -0.0 into 0.0
        "roll": round(float(roll), 1) + 0.0,  # + 0.0 turns -0.0 into 0.0
    }


def remove_head_rotation(vertices, transform):
    """
    Undo the head rotation in a set of landmark positions.

    vertices   (N, 3) array: x right, y up, z toward the camera
    transform  MediaPipe's 4x4 pose matrix, or None if there was none

    Only the top-left 3x3 part is used. An SVD (u @ vt) turns it into the
    nearest pure rotation, which drops any scale it carried. Points are rows,
    so "vertices @ R" applies the inverse rotation and the face looks at the
    camera. Returns (vertices, head_pose_deg).

    If there is no usable matrix (none given, smaller than 3x3, invalid
    numbers, or a mirror image with determinant below zero) the points are
    returned unchanged and head_pose_deg is None. A mirror image must never
    be applied: it would flip the face left to right.
    """
    if transform is None:
        return vertices, None

    rotation = np.asarray(transform, dtype=np.float64)[:3, :3]
    if rotation.shape != (3, 3) or not np.all(np.isfinite(rotation)):
        return vertices, None

    u, _, vt = np.linalg.svd(rotation)
    pure_rot = u @ vt
    if np.linalg.det(pure_rot) <= 0:
        return vertices, None

    return vertices @ pure_rot, rotation_to_euler_deg(pure_rot)
