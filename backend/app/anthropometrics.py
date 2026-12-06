import json
import sys
import numpy as np


def _dist_3d(p1: np.ndarray, p2: np.ndarray) -> float:
    return float(np.linalg.norm(p1 - p2))


def compute_anthropometrics(vertices_list: list) -> dict:
    """
    Computes key 3D craniofacial distances, ratios, and angles (in mm and degrees)
    from IPD-normalized (63.0 mm baseline) MediaPipe 478-point landmarks.

    Key MediaPipe landmark indices used:
      - 10: upper forehead / trichion-like upper boundary approximation
      - 1: pronasale (nose tip)
      - 4: subnasale / nasal base region
      - 152: menton / bottom of chin
      - 33: right outer canthus (viewer's left on unmirrored image)
      - 133: right inner canthus
      - 362: left inner canthus
      - 263: left outer canthus
      - 48 / 280: alar base / lateral nasal width points
    """
    v = np.array(vertices_list, dtype=np.float64)
    if v.shape[0] < 474:
        raise ValueError(f"Expected at least 474 landmarks, got {v.shape[0]}")

    # Vertical facial third approximations (using Y axis)
    upper_height = abs(float(v[10, 1] - v[168, 1]))   # Upper face to glabella/bridge region
    mid_height = abs(float(v[168, 1] - v[4, 1]))     # Midface (glabella region to subnasale)
    lower_height = abs(float(v[4, 1] - v[152, 1]))    # Lower face (subnasale to menton)
    total_vertical = upper_height + mid_height + lower_height

    thirds_pct = {}
    if total_vertical > 1e-6:
        thirds_pct = {
            "upper_third_pct": round((upper_height / total_vertical) * 100, 2),
            "mid_third_pct": round((mid_height / total_vertical) * 100, 2),
            "lower_third_pct": round((lower_height / total_vertical) * 100, 2),
        }

    # Horizontal eye & nasal width metrics (in normalized mm)
    intercanthal_width = _dist_3d(v[133], v[362])
    alar_width = _dist_3d(v[48], v[280])
    intercanthal_to_alar_ratio = (
        round(intercanthal_width / alar_width, 3) if alar_width > 1e-6 else None
    )

    # Canthal tilt angles (in degrees) for both eyes
    def _canthal_tilt_deg(outer_pt: np.ndarray, inner_pt: np.ndarray) -> float:
        dx = abs(float(outer_pt[0] - inner_pt[0]))
        dy = float(outer_pt[1] - inner_pt[1])  # +Y is up in our normalized space
        if dx < 1e-6:
            return 0.0
        return round(float(np.degrees(np.arctan2(dy, dx))), 2)

    right_eye_tilt_deg = _canthal_tilt_deg(v[33], v[133])
    left_eye_tilt_deg = _canthal_tilt_deg(v[263], v[362])

    return {
        "distances_mm": {
            "upper_third_height": round(upper_height, 2),
            "mid_third_height": round(mid_height, 2),
            "lower_third_height": round(lower_height, 2),
            "intercanthal_width": round(intercanthal_width, 2),
            "alar_base_width": round(alar_width, 2),
        },
        "proportions": {
            **thirds_pct,
            "intercanthal_to_alar_ratio": intercanthal_to_alar_ratio,
        },
        "angles_deg": {
            "right_canthal_tilt": right_eye_tilt_deg,
            "left_canthal_tilt": left_eye_tilt_deg,
            "canthal_tilt_diff": round(abs(right_eye_tilt_deg - left_eye_tilt_deg), 2),
        },
    }


if __name__ == "__main__":
    json_path = sys.argv[1] if len(sys.argv) > 1 else "sample_mesh.json"
    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    metrics = compute_anthropometrics(payload["vertices"])
    print(json.dumps(metrics, indent=2))