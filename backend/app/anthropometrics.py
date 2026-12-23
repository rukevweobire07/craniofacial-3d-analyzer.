import json
import math
import sys
from typing import Optional, Sequence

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

    # PSL additions
    "right_pupil": 468,
    "left_pupil": 473,
    "right_mouth_corner": 61,
    "left_mouth_corner": 291,
    "upper_lip_top": 13,
    "upper_lip_bottom": 14,
    "lower_lip_top": 17,
    "right_zygion": 234,       # cheekbone prominence (approximate)
    "left_zygion": 454,
    "right_gonion": 172,       # jaw angle (approximate)
    "left_gonion": 397,
    "philtrum_top": 18,        # base of philtrum / columella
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


def _vertical_dist(p1: np.ndarray, p2: np.ndarray) -> float:
    """Height difference between two points (Y axis only)."""
    return abs(float(p1[1] - p2[1]))


def _canthal_tilt_deg(
    outer_pt: np.ndarray,
    inner_pt: np.ndarray
) -> Optional[float]:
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

    Returns None when the two points coincide in the image plane: the line
    between them has no direction, and arctan2(0, 0) would silently return
    0.0, which looks like a level eye.
    """

    dx = abs(float(outer_pt[0] - inner_pt[0]))
    dy = float(outer_pt[1] - inner_pt[1])

    if math.hypot(dx, dy) <= 1e-6:
        return None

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
        - Facial fifths (PSL)
        - FWHR (PSL)
        - Jaw/chin metrics (PSL)
        - Palpebral fissure (PSL)
        - Symmetry diffs (PSL)
        - Midface ratio (PSL)
    """

    v = _validate_vertices(vertices_list)

    # Every named landmark's coordinates, looked up once.
    p = {name: v[index] for name, index in LANDMARKS.items()}

    # 1. Vertical facial thirds (height only, not full 3D distance).
    upper_height = _vertical_dist(p["trichion_approx"], p["glabella_approx"])
    mid_height = _vertical_dist(p["glabella_approx"], p["subnasale_approx"])
    lower_height = _vertical_dist(p["subnasale_approx"], p["menton"])
    total = upper_height + mid_height + lower_height

    def percent(height):
        return round(height / total * 100, 2) if total > 1e-6 else None

    thirds_pct = {
        "upper_third_pct": percent(upper_height),
        "mid_third_pct": percent(mid_height),
        "lower_third_pct": percent(lower_height),
    }

    # 2 and 3. Intercanthal width, alar base width and their ratio.
    intercanthal_width = _dist_3d(
        p["right_inner_canthus"], p["left_inner_canthus"]
    )
    alar_width = _dist_3d(p["right_alar_point"], p["left_alar_point"])
    intercanthal_to_alar_ratio = (
        round(intercanthal_width / alar_width, 3)
        if alar_width > 1e-6
        else None
    )

    # 4. Canthal tilt for each eye.
    right_eye_tilt_deg = _canthal_tilt_deg(
        p["right_outer_canthus"], p["right_inner_canthus"]
    )
    left_eye_tilt_deg = _canthal_tilt_deg(
        p["left_outer_canthus"], p["left_inner_canthus"]
    )
    canthal_tilt_difference = (
        abs(right_eye_tilt_deg - left_eye_tilt_deg)
        if right_eye_tilt_deg is not None and left_eye_tilt_deg is not None
        else None
    )

    # --------------------------------------------------
    # PSL ADDITIONS
    # --------------------------------------------------

    # 5. Facial fifths: interpupillary, inner/outer intercanthal, nasal, bizygomatic
    interpupillary_width = _dist_3d(p["right_pupil"], p["left_pupil"])
    outer_intercanthal_width = _dist_3d(p["right_outer_canthus"], p["left_outer_canthus"])
    nasal_width = alar_width  # same landmarks
    bizygomatic_width = _dist_3d(p["right_zygion"], p["left_zygion"])

    fifths = None  # None, like every other missing value, when it cannot be calculated
    if interpupillary_width > 1e-6:
        fifths = [
            round(_dist_3d(p["right_outer_canthus"], p["right_pupil"]), 2),  # right 5th
            round(_dist_3d(p["right_pupil"], p["right_inner_canthus"]), 2),  # right 4th
            round(_dist_3d(p["right_inner_canthus"], p["left_inner_canthus"]), 2),  # middle 3rd
            round(_dist_3d(p["left_inner_canthus"], p["left_pupil"]), 2),  # left 4th
            round(_dist_3d(p["left_pupil"], p["left_outer_canthus"]), 2),  # left 5th
        ]
    fifths_ratio = (
        [round(w / interpupillary_width * 100, 1) for w in fifths]
        if fifths is not None
        else None
    )

    # 6. FWHR: bizygomatic width / upper face height (trichion to subnasale)
    upper_face_height = _vertical_dist(p["trichion_approx"], p["subnasale_approx"])
    fwh_ratio = (
        round(bizygomatic_width / upper_face_height, 3)
        if upper_face_height > 1e-6 and bizygomatic_width > 1e-6
        else None
    )

    # 7. Jaw & Chin metrics
    jaw_width = _dist_3d(p["right_gonion"], p["left_gonion"])
    # Chin projection: menton to subnasale vertical (relative to midface)
    chin_projection = _vertical_dist(p["subnasale_approx"], p["menton"])
    # Chin projection ratio: lower third / mid third
    chin_projection_ratio = (
        round(lower_height / mid_height, 3)
        if mid_height > 1e-6
        else None
    )
    # Jaw angle: angle at gonion between menton and zygion (approximate 2D)
    def _angle_at(p1, p2, p3):
        """Angle at p2 formed by p1-p2-p3 (degrees)."""
        v1 = np.array([p1[0] - p2[0], p1[1] - p2[1]])
        v2 = np.array([p3[0] - p2[0], p3[1] - p2[1]])
        n1 = np.linalg.norm(v1)
        n2 = np.linalg.norm(v2)
        if n1 < 1e-6 or n2 < 1e-6:
            return None
        cos_angle = np.clip(np.dot(v1, v2) / (n1 * n2), -1.0, 1.0)
        return round(float(np.degrees(np.arccos(cos_angle))), 2)

    right_jaw_angle = _angle_at(p["right_zygion"], p["right_gonion"], p["menton"])
    left_jaw_angle = _angle_at(p["left_zygion"], p["left_gonion"], p["menton"])
    mean_jaw_angle = (
        round((right_jaw_angle + left_jaw_angle) / 2, 2)
        if right_jaw_angle is not None and left_jaw_angle is not None
        else None
    )

    # 8. Palpebral fissure proportions (eye openness)
    # Upper lid: 159 (right), 386 (left); Lower lid: 145 (right), 374 (left)
    # Using approximate indices - these are on the eyelid margin
    right_palpebral_height = _vertical_dist(v[159], v[145]) if len(v) > 386 else None
    left_palpebral_height = _vertical_dist(v[386], v[374]) if len(v) > 386 else None
    right_palpebral_width = _dist_3d(v[33], v[133]) if len(v) > 386 else None  # outer to inner canthus
    left_palpebral_width = _dist_3d(v[263], v[362]) if len(v) > 386 else None

    right_fissure_ratio = (
        round(right_palpebral_height / right_palpebral_width, 3)
        if right_palpebral_height and right_palpebral_width and right_palpebral_width > 1e-6
        else None
    )
    left_fissure_ratio = (
        round(left_palpebral_height / left_palpebral_width, 3)
        if left_palpebral_height and left_palpebral_width and left_palpebral_width > 1e-6
        else None
    )
    mean_fissure_ratio = (
        round((right_fissure_ratio + left_fissure_ratio) / 2, 3)
        if right_fissure_ratio is not None and left_fissure_ratio is not None
        else None
    )

    # 9. Symmetry diffs (absolute left-right differences)
    symmetry = {
        "canthal_tilt_diff": canthal_tilt_difference,
        "eye_height_diff": round(abs(p["right_outer_canthus"][1] - p["left_outer_canthus"][1]), 2),
        "mouth_corner_height_diff": round(abs(p["right_mouth_corner"][1] - p["left_mouth_corner"][1]), 2),
        "jaw_width_diff": None,  # placeholder: a single jaw width has no left/right difference
        "zygion_height_diff": round(abs(p["right_zygion"][1] - p["left_zygion"][1]), 2),
        "gonion_height_diff": round(abs(p["right_gonion"][1] - p["left_gonion"][1]), 2),
    }

    # 10. Midface ratio: lower third / mid third (already in thirds_pct as ratio)
    midface_ratio = (
        round(lower_height / mid_height, 3)
        if mid_height > 1e-6
        else None
    )

    # --------------------------------------------------
    # OUTPUT
    # --------------------------------------------------

    return {
        "distances": {
            "unit": "input_coordinate_units",
            "upper_third_height": round(upper_height, 2),
            "mid_third_height": round(mid_height, 2),
            "lower_third_height": round(lower_height, 2),
            "intercanthal_width": round(intercanthal_width, 2),
            "alar_base_width": round(alar_width, 2),
            "interpupillary_width": round(interpupillary_width, 2),
            "outer_intercanthal_width": round(outer_intercanthal_width, 2),
            "nasal_width": round(nasal_width, 2),
            "bizygomatic_width": round(bizygomatic_width, 2),
            "jaw_width": round(jaw_width, 2),
            "chin_projection": round(chin_projection, 2),
            "upper_face_height": round(upper_face_height, 2),
        },

        "proportions": {
            **thirds_pct,
            "intercanthal_to_alar_ratio": intercanthal_to_alar_ratio,
            "fifths": fifths,
            "fifths_pct": fifths_ratio,
            "fwh_ratio": fwh_ratio,
            "chin_projection_ratio": chin_projection_ratio,
            "midface_ratio": midface_ratio,
            "right_palpebral_fissure_ratio": right_fissure_ratio,
            "left_palpebral_fissure_ratio": left_fissure_ratio,
            "mean_palpebral_fissure_ratio": mean_fissure_ratio,
        },

        "angles_deg": {
            "right_canthal_tilt": right_eye_tilt_deg,
            "left_canthal_tilt": left_eye_tilt_deg,
            "canthal_tilt_diff": (
                round(canthal_tilt_difference, 2) if canthal_tilt_difference is not None else None
            ),
            "right_jaw_angle": right_jaw_angle,
            "left_jaw_angle": left_jaw_angle,
            "mean_jaw_angle": mean_jaw_angle,
        },

        "symmetry": symmetry,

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