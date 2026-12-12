"""
Small pure-maths helpers. No MediaPipe and no OpenCV in here, so they
are easy to test on their own.
"""

import numpy as np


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
