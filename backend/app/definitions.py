"""
What each landmark and measurement means.

This file is the single source of truth. The server sends it to the web
page, so the page never has its own copy of a definition that could
drift away from the maths in anthropometrics.py. A test checks that
every measurement listed here really appears in the engine's output.

Status words used below:
    approximate         landmark chosen from MediaPipe's mesh; its position
                        on a real face is not independently validated
    needs_verification  position is doubtful; check it visually first
    unreliable          known not to match the anatomical definition
No landmark or measurement is clinically validated.
"""

from backend.app.anthropometrics import LANDMARKS

STATUS_LABELS = {
    "approximate": {
        "label": "Approximate",
        "meaning": "The landmark is picked from MediaPipe's face mesh. "
                   "Its position on a real face is not independently validated.",
    },
    "needs_verification": {
        "label": "Needs verification",
        "meaning": "The landmark position is doubtful. Check it on the "
                   "photo overlay before trusting the number.",
    },
    "unreliable": {
        "label": "Unreliable",
        "meaning": "The landmark is known not to match its anatomical "
                   "definition. The number is shown but should not be used.",
    },
}

GROUPS = {
    "vertical": {"label": "Facial thirds", "color": "#ff6b6b"},
    "eyes": {"label": "Eyes (canthi)", "color": "#3ecf8e"},
    "nose": {"label": "Nose (alar)", "color": "#f5b942"},
}

# name -> display information. Index numbers come from LANDMARKS, never typed twice.
LANDMARK_INFO = {
    "trichion_approx": {
        "label": "Top of face mesh (trichion, approx.)", "group": "vertical",
        "status": "unreliable",
        "note": "Index 10 is the top of MediaPipe's face mesh, not the hairline.",
    },
    "glabella_approx": {
        "label": "Brow midline (glabella, approx.)", "group": "vertical",
        "status": "approximate",
        "note": "Index 9 lies on the midline between the eyebrows on MediaPipe's reference mesh.",
    },
    "pronasale": {
        "label": "Nose tip (pronasale)", "group": "vertical",
        "status": "approximate",
        "note": "Used as the coordinate origin. It is not part of any measurement.",
    },
    "subnasale_approx": {
        "label": "Base of nose (subnasale, approx.)", "group": "vertical",
        "status": "approximate",
        "note": "Index 2 sits at the base of the nose on the reference mesh.",
    },
    "menton": {
        "label": "Chin (menton)", "group": "vertical",
        "status": "approximate",
        "note": "Lowest point of the chin on the mesh.",
    },
    "right_outer_canthus": {
        "label": "Outer corner, subject's right eye", "group": "eyes",
        "status": "approximate",
        "note": "The subject's right eye appears on the left of an unmirrored photo.",
    },
    "right_inner_canthus": {
        "label": "Inner corner, subject's right eye", "group": "eyes",
        "status": "approximate", "note": "",
    },
    "left_inner_canthus": {
        "label": "Inner corner, subject's left eye", "group": "eyes",
        "status": "approximate", "note": "",
    },
    "left_outer_canthus": {
        "label": "Outer corner, subject's left eye", "group": "eyes",
        "status": "approximate", "note": "",
    },
    "right_alar_point": {
        "label": "Right nostril side (alar, approx.)", "group": "nose",
        "status": "needs_verification",
        "note": "Index 48 sits at the side of the nostril on the reference mesh. "
                "The true alar point, the widest part of the nose wing, may be further out.",
    },
    "left_alar_point": {
        "label": "Left nostril side (alar, approx.)", "group": "nose",
        "status": "needs_verification",
        "note": "Index 278 mirrors index 48.",
    },
}

_SCALE_NOTE = ("Scaled so the pupil distance is 63 mm. Real pupil distance "
               "varies, so the absolute value can be off.")
_RATIO_NOTE = "A ratio: the 63 mm scale cancels out."
_ANGLE_NOTE = "An angle: the scale does not affect it."

MEASUREMENTS = [
    {
        "id": "upper_third_height", "name": "Upper third height",
        "category": "Facial thirds", "unit": "mm (estimated)",
        "value_path": ["distances", "upper_third_height"],
        "definition": "Vertical distance from the top of the face mesh to the brow midline.",
        "landmarks": ["trichion_approx", "glabella_approx"],
        "formula": "|y(trichion) - y(glabella)|",
        "method": "Difference along the vertical axis only, after head rotation is removed.",
        "calibration": _SCALE_NOTE, "status": "unreliable",
        "note": "The top landmark is not the hairline, so this is not a true upper third.",
        "lines": [["trichion_approx", "glabella_approx"]],
    },
    {
        "id": "mid_third_height", "name": "Middle third height",
        "category": "Facial thirds", "unit": "mm (estimated)",
        "value_path": ["distances", "mid_third_height"],
        "definition": "Vertical distance from the brow midline to the base of the nose.",
        "landmarks": ["glabella_approx", "subnasale_approx"],
        "formula": "|y(glabella) - y(subnasale)|",
        "method": "Difference along the vertical axis only, after head rotation is removed.",
        "calibration": _SCALE_NOTE, "status": "approximate", "note": "",
        "lines": [["glabella_approx", "subnasale_approx"]],
    },
    {
        "id": "lower_third_height", "name": "Lower third height",
        "category": "Facial thirds", "unit": "mm (estimated)",
        "value_path": ["distances", "lower_third_height"],
        "definition": "Vertical distance from the base of the nose to the chin.",
        "landmarks": ["subnasale_approx", "menton"],
        "formula": "|y(subnasale) - y(menton)|",
        "method": "Difference along the vertical axis only, after head rotation is removed.",
        "calibration": _SCALE_NOTE, "status": "approximate", "note": "",
        "lines": [["subnasale_approx", "menton"]],
    },
    {
        "id": "upper_third_pct", "name": "Upper third share",
        "category": "Facial thirds", "unit": "% of total height",
        "value_path": ["proportions", "upper_third_pct"],
        "definition": "Upper third height as a share of the three heights added together.",
        "landmarks": ["trichion_approx", "glabella_approx", "subnasale_approx", "menton"],
        "formula": "upper / (upper + middle + lower) x 100",
        "method": "Ratio of vertical-axis differences.",
        "calibration": _RATIO_NOTE, "status": "unreliable",
        "note": "Inherits the unreliable upper third.",
        "lines": [],
    },
    {
        "id": "mid_third_pct", "name": "Middle third share",
        "category": "Facial thirds", "unit": "% of total height",
        "value_path": ["proportions", "mid_third_pct"],
        "definition": "Middle third height as a share of the three heights added together.",
        "landmarks": ["trichion_approx", "glabella_approx", "subnasale_approx", "menton"],
        "formula": "middle / (upper + middle + lower) x 100",
        "method": "Ratio of vertical-axis differences.",
        "calibration": _RATIO_NOTE, "status": "unreliable",
        "note": "The total includes the unreliable upper third, so this share shifts with it.",
        "lines": [],
    },
    {
        "id": "lower_third_pct", "name": "Lower third share",
        "category": "Facial thirds", "unit": "% of total height",
        "value_path": ["proportions", "lower_third_pct"],
        "definition": "Lower third height as a share of the three heights added together.",
        "landmarks": ["trichion_approx", "glabella_approx", "subnasale_approx", "menton"],
        "formula": "lower / (upper + middle + lower) x 100",
        "method": "Ratio of vertical-axis differences.",
        "calibration": _RATIO_NOTE, "status": "unreliable",
        "note": "The total includes the unreliable upper third, so this share shifts with it.",
        "lines": [],
    },
    {
        "id": "intercanthal_width", "name": "Intercanthal width",
        "category": "Periocular", "unit": "mm (estimated)",
        "value_path": ["distances", "intercanthal_width"],
        "definition": "Straight-line distance between the inner corners of the two eyes.",
        "landmarks": ["right_inner_canthus", "left_inner_canthus"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "approximate", "note": "",
        "lines": [["right_inner_canthus", "left_inner_canthus"]],
    },
    {
        "id": "right_canthal_tilt", "name": "Right canthal tilt",
        "category": "Periocular", "unit": "degrees",
        "value_path": ["angles_deg", "right_canthal_tilt"],
        "definition": "Angle of the line from the inner to the outer corner of the subject's right eye. Positive means the outer corner is higher.",
        "landmarks": ["right_inner_canthus", "right_outer_canthus"],
        "formula": "atan2(y(outer) - y(inner), |x(outer) - x(inner)|)",
        "method": "Angle in the photo plane (x and y only), after head rotation is removed.",
        "calibration": _ANGLE_NOTE, "status": "approximate", "note": "",
        "lines": [["right_inner_canthus", "right_outer_canthus"]],
    },
    {
        "id": "left_canthal_tilt", "name": "Left canthal tilt",
        "category": "Periocular", "unit": "degrees",
        "value_path": ["angles_deg", "left_canthal_tilt"],
        "definition": "Angle of the line from the inner to the outer corner of the subject's left eye. Positive means the outer corner is higher.",
        "landmarks": ["left_inner_canthus", "left_outer_canthus"],
        "formula": "atan2(y(outer) - y(inner), |x(outer) - x(inner)|)",
        "method": "Angle in the photo plane (x and y only), after head rotation is removed.",
        "calibration": _ANGLE_NOTE, "status": "approximate", "note": "",
        "lines": [["left_inner_canthus", "left_outer_canthus"]],
    },
    {
        "id": "canthal_tilt_diff", "name": "Canthal tilt difference",
        "category": "Periocular", "unit": "degrees",
        "value_path": ["angles_deg", "canthal_tilt_diff"],
        "definition": "How much the two canthal tilts differ.",
        "landmarks": ["right_inner_canthus", "right_outer_canthus",
                      "left_inner_canthus", "left_outer_canthus"],
        "formula": "|right tilt - left tilt|",
        "method": "Absolute difference of the two angles.",
        "calibration": _ANGLE_NOTE, "status": "approximate", "note": "",
        "lines": [],
    },
    {
        "id": "alar_base_width", "name": "Alar base width",
        "category": "Nasal", "unit": "mm (estimated)",
        "value_path": ["distances", "alar_base_width"],
        "definition": "Straight-line distance between the two sides of the nose base.",
        "landmarks": ["right_alar_point", "left_alar_point"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": "The landmarks may sit inside the true alar width. Check them on the overlay.",
        "lines": [["right_alar_point", "left_alar_point"]],
    },
    {
        "id": "intercanthal_to_alar_ratio", "name": "Intercanthal to alar ratio",
        "category": "Nasal", "unit": "ratio",
        "value_path": ["proportions", "intercanthal_to_alar_ratio"],
        "definition": "Intercanthal width divided by alar base width.",
        "landmarks": ["right_inner_canthus", "left_inner_canthus",
                      "right_alar_point", "left_alar_point"],
        "formula": "intercanthal width / alar base width",
        "method": "Ratio of two 3D distances.",
        "calibration": _RATIO_NOTE, "status": "needs_verification",
        "note": "Inherits the unverified alar landmarks.",
        "lines": [],
    },
]

COORDINATE_CONVENTIONS = [
    "After processing, x points right, y points up and z points toward the camera.",
    "Landmarks come from MediaPipe as fractions of the photo. They are converted to pixels, "
    "with y and z flipped so that up and toward-the-camera are positive.",
    "Head rotation is removed with the rotation part of MediaPipe's pose matrix, cleaned with SVD.",
    "The nose tip (landmark 1) is moved to the origin.",
    "MediaPipe's landmark z is relative and scaled like x. It is an estimate and is noisier than x and y.",
]

CALIBRATION_NOTES = [
    "Lengths are in estimated millimetres: the whole face is scaled so the distance between the "
    "two iris centres (landmarks 468 and 473) is 63 mm.",
    "63 mm is an assumed average. A person's real pupil distance can differ by several millimetres, "
    "which scales every absolute distance by the same factor.",
    "Ratios, proportions and angles do not depend on that scale.",
    "No measurement has been calibrated against a physical reference or validated against clinical measurements.",
]

PRIVACY_NOTES = [
    "The app does not save your photo. It is decoded in memory for the analysis.",
    "While a photo larger than 1 MB is uploading, the web framework may hold it in a temporary file on this computer.",
    "The server listens on this computer only unless you change that.",
    "Results exist only in the open browser tab until saved sessions are built.",
]

LIMITATIONS = [
    "Research and educational use only. This is not a medical device.",
    "The landmarks are a visual model of the face surface. They are not bone, muscle or other internal structure.",
    "One photo cannot show depth reliably. Treat the z axis and every distance as an estimate.",
    "Photo quality checks use heuristic limits that have not been validated.",
]


def landmark_table() -> list:
    """Landmarks with their index numbers, ready to send to the page."""
    return [
        {"name": name, "index": index, **LANDMARK_INFO[name]}
        for name, index in LANDMARKS.items()
    ]
