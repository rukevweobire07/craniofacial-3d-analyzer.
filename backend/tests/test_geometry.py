import numpy as np
import pytest

from backend.app.geometry import rotation_to_euler_deg


def rot(yaw, pitch, roll):
    """Build R = Ry(yaw) @ Rx(pitch) @ Rz(roll) from angles in degrees."""
    a, b, c = np.radians([yaw, pitch, roll])
    ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
    rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return ry @ rx @ rz


@pytest.mark.parametrize("angles", [(0, 0, 0), (30, 10, 5), (-25, -12, 7), (5, -3, -9)])
def test_euler_angles_are_recovered(angles):
    result = rotation_to_euler_deg(rot(*angles))

    assert result["yaw"] == pytest.approx(angles[0], abs=0.1)
    assert result["pitch"] == pytest.approx(angles[1], abs=0.1)
    assert result["roll"] == pytest.approx(angles[2], abs=0.1)


def test_identity_has_no_negative_zero():
    result = rotation_to_euler_deg(np.eye(3))
    assert str(result["pitch"]) == "0.0"


def test_rejects_wrong_shape():
    with pytest.raises(ValueError):
        rotation_to_euler_deg(np.eye(4))


def test_rejects_non_finite():
    bad = np.eye(3)
    bad[0, 0] = np.nan
    with pytest.raises(ValueError):
        rotation_to_euler_deg(bad)
