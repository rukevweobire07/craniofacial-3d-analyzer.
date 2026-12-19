import numpy as np
import pytest

from backend.app.anthropometrics import LANDMARKS


@pytest.fixture
def psl_landmarks():
    """
    A symmetric synthetic face with round numbers (x right, y up), so every
    PSL measurement has an answer that can be checked by hand.
    Landmarks are set by name, so the indices are never typed twice.
    Tests that need an asymmetric face change a copy of this one.
    """
    v = np.zeros((478, 3), dtype=float)

    def put(name, x, y):
        v[LANDMARKS[name]] = [x, y, 0.0]

    # Vertical: upper 20, middle 30, lower 20.
    put("trichion_approx", 0, 60)
    put("glabella_approx", 0, 40)
    put("subnasale_approx", 0, 10)
    put("menton", 0, -10)

    # Eyes, all on y = 0: fifths are 10, 10, 20, 10, 10.
    put("right_outer_canthus", -30, 0)
    put("right_pupil", -20, 0)
    put("right_inner_canthus", -10, 0)
    put("left_inner_canthus", 10, 0)
    put("left_pupil", 20, 0)
    put("left_outer_canthus", 30, 0)

    put("right_alar_point", -12, 10)
    put("left_alar_point", 12, 10)
    put("right_mouth_corner", -15, -20)
    put("left_mouth_corner", 15, -20)

    # Cheekbones directly above the jaw angles, so the jaw angles are 90.
    put("right_zygion", -30, 5)
    put("left_zygion", 30, 5)
    put("right_gonion", -30, -10)
    put("left_gonion", 30, -10)
    return v
