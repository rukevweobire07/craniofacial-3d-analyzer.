import json
import sys
from typing import Sequence

import numpy as np


# --------------------------------------------------
# LANDMARK DEFINITIONS
# --------------------------------------------------

LANDMARKS = {
    "trichion_approx": 10,     # NOTE: top of the face mesh, not the true hairline
    "glabella_approx": 9,      # nasion/nasal-bridge area (168 sits between the eyes)
    "pronasale": 1,
    "subnasale_approx": 2,     # base of nose (4 is near the nose tip)
    "menton": 152,
    "right_outer_canthus": 33,
    "right_inner_canthus": 133,
    "left_inner_canthus": 362,
    "left_outer_canthus": 263,
    "right_alar_point": 48,
    "left_alar_point": 278,    # mirror of 48 (280 is on the cheek)
}

MIN_LANDMARK_COUNT = max(LANDMARKS.values()) + 1


# --------------------------------------------------
# GEOMETRY FUNCTIONS
# --------------------------------------------------

def _dist_3d(p1: np.ndarray, p2: np.ndarray) -> float:
    """
    Calculate Euclidean distance between two 3D points.

    Formula:
        d = sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)

    Units are inherited from the input coordinates.
    """
    return float(np.linalg.norm(p1 - p2))


def _canthal_tilt_deg(
    outer_pt: np.ndarray,
    inner_pt: np.ndarray
) -> float:
    """
    Calculate canthal tilt in degrees.

    Coordinate convention:
        +X = right
        +Y = up
        +Z = depth

    Positive angle:
        Outer canthus is higher than inner canthus.

    Negative angle:
        Outer canthus is lower than inner canthus.

    The horizontal distance is taken as an absolute value
    so that the calculation works for both eyes.
    """

    dx = abs(float(outer_pt[0] - inner_pt[0]))
    dy = float(outer_pt[1] - inner_pt[1])

    angle = np.degrees(np.arctan2(dy, dx))

    return round(float(angle), 2)


# --------------------------------------------------
# INPUT VALIDATION
# --------------------------------------------------

def _validate_vertices(vertices_list: Sequence) -> np.ndarray:
    """
    Validate and convert landmark coordinates into
    a NumPy array.

    Expected format:
        [
            [x1, y1, z1],
            [x2, y2, z2],
            ...
        ]

    At least 363 landmarks are required because
    the highest landmark index used is 362.
    """

    try:
        vertices = np.asarray(vertices_list, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            "Landmark coordinates must contain valid numeric values."
        ) from exc

    if vertices.ndim != 2:
        raise ValueError(
            f"Expected a 2D landmark array, got {vertices.ndim} dimensions."
        )

    if vertices.shape[1] != 3:
        raise ValueError(
            f"Expected 3 coordinates per landmark (x, y, z), "
            f"got {vertices.shape[1]}."
        )

    if vertices.shape[0] < MIN_LANDMARK_COUNT:
        raise ValueError(
            f"Expected at least {MIN_LANDMARK_COUNT} landmarks, "
            f"got {vertices.shape[0]}."
        )

    if not np.all(np.isfinite(vertices)):
        raise ValueError(
            "Landmark coordinates contain NaN or infinite values."
        )

    return vertices


# --------------------------------------------------
# MAIN ANTHROPOMETRIC ENGINE
# --------------------------------------------------

def compute_anthropometrics(vertices_list: Sequence) -> dict:
    """
    Calculate selected 3D craniofacial measurements.

    Input:
        3D facial landmarks with shape (N, 3).

    Coordinate convention:
        +X = right
        +Y = up
        +Z = depth

    Important:
        This function does not perform calibration.

        Output distances inherit their units from the
        input coordinates.

        If input coordinates were normalized using an
        assumed 63 mm interpupillary distance, results
        are estimated millimetres rather than independently
        calibrated physical measurements.

    Measurements:
        - Vertical facial thirds
        - Intercanthal width
        - Alar base width
        - Intercanthal-to-alar ratio
        - Bilateral canthal tilt
    """

    v = _validate_vertices(vertices_list)

    # --------------------------------------------------
    # 1. VERTICAL FACIAL THIRDS
    # --------------------------------------------------

    trichion = LANDMARKS["trichion_approx"]
    glabella = LANDMARKS["glabella_approx"]
    subnasale = LANDMARKS["subnasale_approx"]
    menton = LANDMARKS["menton"]

    # These are vertical-axis distances, not full
    # Euclidean distances between the landmarks.

    upper_height = abs(
        float(v[trichion, 1] - v[glabella, 1])
    )

    mid_height = abs(
        float(v[glabella, 1] - v[subnasale, 1])
    )

    lower_height = abs(
        float(v[subnasale, 1] - v[menton, 1])
    )

    total_vertical = (
        upper_height + mid_height + lower_height
    )

    if total_vertical > 1e-6:
        thirds_pct = {
            "upper_third_pct": round(
                upper_height / total_vertical * 100, 2
            ),
            "mid_third_pct": round(
                mid_height / total_vertical * 100, 2
            ),
            "lower_third_pct": round(
                lower_height / total_vertical * 100, 2
            ),
        }
    else:
        thirds_pct = {
            "upper_third_pct": None,
            "mid_third_pct": None,
            "lower_third_pct": None,
        }

    # --------------------------------------------------
    # 2. INTERCANTHAL WIDTH
    # --------------------------------------------------

    right_inner = LANDMARKS["right_inner_canthus"]
    left_inner = LANDMARKS["left_inner_canthus"]

    intercanthal_width = _dist_3d(
        v[right_inner],
        v[left_inner]
    )

    # --------------------------------------------------
    # 3. ALAR BASE WIDTH
    # --------------------------------------------------

    right_alar = LANDMARKS["right_alar_point"]
    left_alar = LANDMARKS["left_alar_point"]

    alar_width = _dist_3d(
        v[right_alar],
        v[left_alar]
    )

    # Avoid division by zero.

    intercanthal_to_alar_ratio = (
        round(intercanthal_width / alar_width, 3)
        if alar_width > 1e-6
        else None
    )

    # --------------------------------------------------
    # 4. BILATERAL CANTHAL TILT
    # --------------------------------------------------

    right_outer = LANDMARKS["right_outer_canthus"]
    left_outer = LANDMARKS["left_outer_canthus"]

    right_eye_tilt_deg = _canthal_tilt_deg(
        v[right_outer],
        v[right_inner]
    )

    left_eye_tilt_deg = _canthal_tilt_deg(
        v[left_outer],
        v[left_inner]
    )

    canthal_tilt_difference = abs(
        right_eye_tilt_deg - left_eye_tilt_deg
    )

    # --------------------------------------------------
    # 5. OUTPUT
    # --------------------------------------------------

    return {
        "distances": {
            "unit": "input_coordinate_units",
            "upper_third_height": round(upper_height, 2),
            "mid_third_height": round(mid_height, 2),
            "lower_third_height": round(lower_height, 2),
            "intercanthal_width": round(intercanthal_width, 2),
            "alar_base_width": round(alar_width, 2),
        },

        "proportions": {
            **thirds_pct,
            "intercanthal_to_alar_ratio": (
                intercanthal_to_alar_ratio
            ),
        },

        "angles_deg": {
            "right_canthal_tilt": right_eye_tilt_deg,
            "left_canthal_tilt": left_eye_tilt_deg,
            "canthal_tilt_diff": round(
                canthal_tilt_difference, 2
            ),
        },

        "metadata": {
            "landmark_count": int(v.shape[0]),
            "coordinate_dimensions": 3,
            "calibration_status": "inherited_from_input",
            "measurement_status": "experimental",
        },
    }


# --------------------------------------------------
# COMMAND-LINE EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    json_path = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "sample_mesh.json"
    )

    with open(json_path, "r", encoding="utf-8") as file:
        payload = json.load(file)

    metrics = compute_anthropometrics(
        payload["vertices"]
    )

    print(json.dumps(metrics, indent=2))