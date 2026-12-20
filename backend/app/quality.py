"""
Photo quality checks.

Every threshold below is an engineering heuristic chosen to flag photos
that are likely to give poor landmarks. None of them is a validated
limit, and the notes shown to the user say so.
"""

import cv2
import numpy as np

MIN_SHORT_SIDE_PX = 480
MIN_FACE_WIDTH_FRACTION = 0.25
MAX_YAW_DEG = 10.0
MAX_PITCH_DEG = 10.0
MAX_ROLL_DEG = 8.0
MIN_BRIGHTNESS = 60
MAX_BRIGHTNESS = 200

HEURISTIC = "Engineering heuristic, not a validated limit."


def _check(check_id, label, value, unit, status, note):
    return {
        "id": check_id,
        "label": label,
        "value": value,
        "unit": unit,
        "status": status,  # "ok", "warn" or "info"
        "note": note,
    }


def build_quality_checks(bgr, landmarks_2d, head_pose_deg) -> list:
    """
    Return a list of quality checks for one photo.

    bgr            the decoded photo (OpenCV array)
    landmarks_2d   the 478 landmark positions in image pixels
    head_pose_deg  {"yaw", "pitch", "roll"} or None
    """
    h, w = bgr.shape[:2]
    pts = np.asarray(landmarks_2d, dtype=np.float64)
    x0, y0 = pts.min(axis=0)
    x1, y1 = pts.max(axis=0)
    checks = []

    short_side = min(h, w)
    checks.append(_check(
        "resolution", "Photo resolution (short side)", short_side, "px",
        "ok" if short_side >= MIN_SHORT_SIDE_PX else "warn",
        f"Photos with a short side under {MIN_SHORT_SIDE_PX} px give fewer "
        f"pixels per landmark. {HEURISTIC}",
    ))

    face_fraction = round(float((x1 - x0) / w), 2)
    checks.append(_check(
        "face_size", "Face width as a share of the photo", face_fraction, "ratio",
        "ok" if face_fraction >= MIN_FACE_WIDTH_FRACTION else "warn",
        f"A face narrower than {MIN_FACE_WIDTH_FRACTION:.0%} of the photo width "
        f"leaves fewer pixels per landmark. {HEURISTIC}",
    ))

    outside = int(np.sum(
        (pts[:, 0] < 0) | (pts[:, 0] > w) | (pts[:, 1] < 0) | (pts[:, 1] > h)
    ))
    checks.append(_check(
        "face_in_frame", "Landmarks outside the photo", outside, "count",
        "ok" if outside == 0 else "warn",
        "Any landmark outside the photo means part of the face is cropped "
        "and its position is a guess.",
    ))

    if head_pose_deg:
        for key, label, limit in (
            ("yaw", "Head turn (yaw)", MAX_YAW_DEG),
            ("pitch", "Head nod (pitch)", MAX_PITCH_DEG),
            ("roll", "Head tilt (roll)", MAX_ROLL_DEG),
        ):
            size = abs(head_pose_deg[key])
            checks.append(_check(
                key, label, round(size, 1), "deg from frontal",
                "ok" if size <= limit else "warn",
                f"Measurements assume a near-frontal face; more than {limit:g} "
                f"degrees is flagged. {HEURISTIC}",
            ))
    else:
        checks.append(_check(
            "head_pose", "Head pose", None, "", "info",
            "No usable head-pose matrix was available for this photo, so head turn "
            "was not checked and head rotation was not removed from the measurements.",
        ))

    # Work on the face region only, clamped to the photo.
    fx0, fy0 = max(0, int(x0)), max(0, int(y0))
    fx1, fy1 = min(w, int(x1)), min(h, int(y1))
    face = bgr[fy0:fy1, fx0:fx1]

    if face.size == 0:
        checks.append(_check(
            "brightness", "Face brightness", None, "", "info",
            "No face region could be cropped from the photo.",
        ))
        checks.append(_check(
            "sharpness", "Face sharpness", None, "", "info",
            "No face region could be cropped from the photo.",
        ))
        return checks

    gray = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)

    brightness = round(float(gray.mean()), 1)
    checks.append(_check(
        "brightness", "Face brightness (0 to 255)", brightness, "",
        "ok" if MIN_BRIGHTNESS <= brightness <= MAX_BRIGHTNESS else "warn",
        f"Very dark or very bright faces lose detail. {HEURISTIC}",
    ))

    # Resize first so the number does not depend on how big the photo is.
    scale = 256.0 / gray.shape[1]
    small = cv2.resize(gray, (256, max(1, int(gray.shape[0] * scale))))
    sharpness = round(float(cv2.Laplacian(small, cv2.CV_64F).var()), 1)
    checks.append(_check(
        "sharpness", "Face sharpness (higher is sharper)", sharpness, "", "info",
        "Variance of the Laplacian on the face resized to 256 px wide. "
        "Compare photos with each other; no limit has been validated.",
    ))

    return checks


def summarise(checks) -> dict:
    """Count checks by status, for dashboards."""
    counts = {"ok": 0, "warn": 0, "info": 0}
    for check in checks:
        counts[check["status"]] += 1
    return counts
