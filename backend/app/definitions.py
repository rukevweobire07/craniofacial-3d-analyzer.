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
from backend.app.geometry import IRIS_LANDMARKS, REFERENCE_IPD_MM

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
    "psl_pupils": {"label": "Pupils (PSL)", "color": "#6c5ce7"},
    "psl_mouth": {"label": "Mouth (PSL)", "color": "#fd79a8"},
    "psl_jaw": {"label": "Jaw & Chin (PSL)", "color": "#00b894"},
    "psl_cheek": {"label": "Cheekbones (PSL)", "color": "#fdcb6e"},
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

    # PSL additions
    "right_pupil": {
        "label": "Right pupil centre", "group": "psl_pupils",
        "status": "approximate",
        "note": "Iris centre from MediaPipe face mesh (landmark 468). Used for IPD scaling.",
    },
    "left_pupil": {
        "label": "Left pupil centre", "group": "psl_pupils",
        "status": "approximate",
        "note": "Iris centre from MediaPipe face mesh (landmark 473). Used for IPD scaling.",
    },
    "right_mouth_corner": {
        "label": "Right mouth corner", "group": "psl_mouth",
        "status": "needs_verification",
        "note": "Index 61. Position varies with expression. Neutral face recommended.",
    },
    "left_mouth_corner": {
        "label": "Left mouth corner", "group": "psl_mouth",
        "status": "needs_verification",
        "note": "Index 291. Position varies with expression. Neutral face recommended.",
    },
    "upper_lip_top": {
        "label": "Upper lip top (philtrum)", "group": "psl_mouth",
        "status": "needs_verification",
        "note": "Index 13. Upper lip vermillion border midpoint.",
    },
    "upper_lip_bottom": {
        "label": "Upper lip bottom", "group": "psl_mouth",
        "status": "needs_verification",
        "note": "Index 14. Lower edge of upper lip.",
    },
    "lower_lip_top": {
        "label": "Lower lip top", "group": "psl_mouth",
        "status": "needs_verification",
        "note": "Index 17. Upper edge of lower lip.",
    },
    "right_zygion": {
        "label": "Right zygion (cheekbone)", "group": "psl_cheek",
        "status": "needs_verification",
        "note": "Index 234. Approximate cheekbone prominence on mesh. Not true bony zygion.",
    },
    "left_zygion": {
        "label": "Left zygion (cheekbone)", "group": "psl_cheek",
        "status": "needs_verification",
        "note": "Index 454. Mirror of 234. Approximate cheekbone prominence.",
    },
    "right_gonion": {
        "label": "Right gonion (jaw angle)", "group": "psl_jaw",
        "status": "needs_verification",
        "note": "Index 172. Approximate jaw angle on mesh. Not true bony gonion.",
    },
    "left_gonion": {
        "label": "Left gonion (jaw angle)", "group": "psl_jaw",
        "status": "needs_verification",
        "note": "Index 397. Mirror of 172. Approximate jaw angle.",
    },
    "philtrum_top": {
        "label": "Philtrum top (columella base)", "group": "psl_mouth",
        "status": "approximate",
        "note": "Index 18. Base of philtrum where it meets the columella.",
    },
}

_SCALE_NOTE = ("Scaled so the pupil distance is 63 mm. Real pupil distance "
               "varies, so the absolute value can be off.")
_RATIO_NOTE = "A ratio: the 63 mm scale cancels out."
_ANGLE_NOTE = "An angle: the scale does not affect it."
_PSL_NOTE = "PSL metric: community convention, not scientifically validated."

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

    # --- PSL Measurements ---

    {
        "id": "interpupillary_width", "name": "Interpupillary width",
        "category": "PSL: Facial Fifths", "unit": "mm (estimated)",
        "value_path": ["distances", "interpupillary_width"],
        "definition": "Straight-line distance between the two pupil centres.",
        "landmarks": ["right_pupil", "left_pupil"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "approximate",
        "note": _PSL_NOTE + " This is the scale reference: the image is scaled so that this distance is "
                "63 mm, so it always reads 63.0. It is a calibration constant, not an independent "
                "measurement, and it is not used in the experimental index.",
        "lines": [["right_pupil", "left_pupil"]],
    },
    {
        "id": "outer_intercanthal_width", "name": "Outer intercanthal width",
        "category": "PSL: Facial Fifths", "unit": "mm (estimated)",
        "value_path": ["distances", "outer_intercanthal_width"],
        "definition": "Straight-line distance between the outer corners of the eyes.",
        "landmarks": ["right_outer_canthus", "left_outer_canthus"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "approximate",
        "note": _PSL_NOTE,
        "lines": [["right_outer_canthus", "left_outer_canthus"]],
    },
    {
        "id": "bizygomatic_width", "name": "Bizygomatic width",
        "category": "PSL: Facial Fifths", "unit": "mm (estimated)",
        "value_path": ["distances", "bizygomatic_width"],
        "definition": "Straight-line distance between the two cheekbone prominences (zygion).",
        "landmarks": ["right_zygion", "left_zygion"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Zygion landmarks are approximate mesh points, not bony landmarks.",
        "lines": [["right_zygion", "left_zygion"]],
    },
    {
        "id": "fifths", "name": "Facial fifths (absolute)",
        "category": "PSL: Facial Fifths", "unit": "mm (estimated)",
        "value_path": ["proportions", "fifths"],
        "definition": "Five horizontal facial segments: right 5th, right 4th, middle 3rd, left 4th, left 5th.",
        "landmarks": ["right_outer_canthus", "right_pupil", "right_inner_canthus",
                      "left_inner_canthus", "left_pupil", "left_outer_canthus"],
        "formula": "Distances between successive landmarks across the face",
        "method": "3D Euclidean distances between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "approximate",
        "note": _PSL_NOTE,
        "lines": [
            ["right_outer_canthus", "right_pupil"],
            ["right_pupil", "right_inner_canthus"],
            ["right_inner_canthus", "left_inner_canthus"],
            ["left_inner_canthus", "left_pupil"],
            ["left_pupil", "left_outer_canthus"],
        ],
    },
    {
        "id": "fifths_pct", "name": "Facial fifths (% of interpupillary)",
        "category": "PSL: Facial Fifths", "unit": "%",
        "value_path": ["proportions", "fifths_pct"],
        "definition": "Each fifth as a percentage of the interpupillary width.",
        "landmarks": ["right_outer_canthus", "right_pupil", "right_inner_canthus",
                      "left_inner_canthus", "left_pupil", "left_outer_canthus"],
        "formula": "fifth / interpupillary_width x 100",
        "method": "Ratio of 3D distances.",
        "calibration": _RATIO_NOTE, "status": "approximate",
        "note": _PSL_NOTE + " These five segments run between eye landmarks, and together they do not "
                "add up to the interpupillary width, so they are not the classical facial fifths "
                "(five equal parts of the full face width) and the 20% each ideal does not apply. "
                "Shown for reference only and not used in the experimental index.",
        "lines": [],
    },
    {
        "id": "fwh_ratio", "name": "Bizygomatic width / mesh-top-to-subnasale height ratio (experimental)",
        "category": "PSL: FWHR", "unit": "ratio",
        "value_path": ["proportions", "fwh_ratio"],
        "definition": "Bizygomatic width divided by the vertical distance from the top of the face mesh (trichion_approx) to subnasale. The top of the mesh is not the hairline.",
        "landmarks": ["right_zygion", "left_zygion", "trichion_approx", "subnasale_approx"],
        "formula": "bizygomatic_width / upper_face_height",
        "method": "Ratio of 3D distance to vertical height.",
        "calibration": _RATIO_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Published facial width-to-height ratios generally use a different upper boundary than the top of the mesh, so do not compare this number with them. Sex not inferred.",
        "lines": [],
    },
    {
        "id": "jaw_width", "name": "Jaw width",
        "category": "PSL: Jaw & Chin", "unit": "mm (estimated)",
        "value_path": ["distances", "jaw_width"],
        "definition": "Straight-line distance between the two jaw angles (gonion).",
        "landmarks": ["right_gonion", "left_gonion"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Gonion landmarks are approximate mesh points, not bony landmarks.",
        "lines": [["right_gonion", "left_gonion"]],
    },
    {
        "id": "chin_projection", "name": "Lower-third vertical height (legacy alias)", "duplicate_of": "lower_third_height",
        "category": "PSL: Jaw & Chin", "unit": "mm (estimated)",
        "value_path": ["distances", "chin_projection"],
        "definition": "Vertical distance from subnasale to menton: the same number as lower third height. It measures height, not how far the chin projects forward.",
        "landmarks": ["subnasale_approx", "menton"],
        "formula": "|y(subnasale) - y(menton)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "approximate",
        "note": _PSL_NOTE + " Legacy alias of lower_third_height, kept so existing IDs keep working. Count it once.",
        "lines": [["subnasale_approx", "menton"]],
    },
    {
        "id": "chin_projection_ratio", "name": "Lower-to-middle facial height ratio",
        "category": "PSL: Jaw & Chin", "unit": "ratio",
        "value_path": ["proportions", "chin_projection_ratio"],
        "definition": "Lower third height divided by middle third height.",
        "landmarks": ["trichion_approx", "glabella_approx", "subnasale_approx", "menton"],
        "formula": "lower_third / mid_third",
        "method": "Ratio of vertical-axis differences.",
        "calibration": _RATIO_NOTE, "status": "unreliable",
        "note": _PSL_NOTE + " Inherits unreliable upper third in total. Despite the ID, this is not chin projection: it divides two vertical heights.",
        "lines": [],
    },
    {
        "id": "mean_jaw_angle", "name": "Mean jaw angle",
        "category": "PSL: Jaw & Chin", "unit": "degrees",
        "value_path": ["angles_deg", "mean_jaw_angle"],
        "definition": "Average of left and right jaw angles (zygion-gonion-menton).",
        "landmarks": ["right_zygion", "right_gonion", "left_zygion", "left_gonion", "menton"],
        "formula": "mean(acos((v1·v2)/(|v1||v2|))) at each gonion",
        "method": "2D angle in photo plane at each gonion, averaged.",
        "calibration": _ANGLE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Approximate 2D estimate; true jaw angle requires 3D/CT.",
        "lines": [
            ["right_zygion", "right_gonion"],
            ["right_gonion", "menton"],
            ["left_zygion", "left_gonion"],
            ["left_gonion", "menton"],
        ],
    },
    {
        "id": "mean_palpebral_fissure_ratio", "name": "Mean palpebral fissure ratio (height/width)",
        "category": "PSL: Orbital", "unit": "ratio",
        "value_path": ["proportions", "mean_palpebral_fissure_ratio"],
        "definition": "Average of left and right palpebral fissure height-to-width ratios.",
        "landmarks": ["right_outer_canthus", "right_inner_canthus",
                      "left_inner_canthus", "left_outer_canthus"],
        "formula": "mean((upper_lid - lower_lid) / (outer_canthus - inner_canthus))",
        "method": "Vertical distance between lid landmarks / horizontal canthal distance.",
        "calibration": _RATIO_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Requires neutral, open eyes. Lid landmarks approximate.",
        "lines": [],
    },
    {
        "id": "right_palpebral_fissure_ratio", "name": "Right palpebral fissure ratio",
        "category": "PSL: Orbital", "unit": "ratio",
        "value_path": ["proportions", "right_palpebral_fissure_ratio"],
        "definition": "Right eye palpebral fissure height-to-width ratio.",
        "landmarks": ["right_outer_canthus", "right_inner_canthus"],
        "formula": "(upper_lid - lower_lid) / (outer_canthus - inner_canthus)",
        "method": "Vertical distance between lid landmarks / horizontal canthal distance.",
        "calibration": _RATIO_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Requires neutral, open eyes. Lid landmarks approximate.",
        "lines": [],
    },
    {
        "id": "left_palpebral_fissure_ratio", "name": "Left palpebral fissure ratio",
        "category": "PSL: Orbital", "unit": "ratio",
        "value_path": ["proportions", "left_palpebral_fissure_ratio"],
        "definition": "Left eye palpebral fissure height-to-width ratio.",
        "landmarks": ["left_inner_canthus", "left_outer_canthus"],
        "formula": "(upper_lid - lower_lid) / (outer_canthus - inner_canthus)",
        "method": "Vertical distance between lid landmarks / horizontal canthal distance.",
        "calibration": _RATIO_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Requires neutral, open eyes. Lid landmarks approximate.",
        "lines": [],
    },
    {
        "id": "symmetry_canthal_tilt_diff", "name": "Canthal tilt difference (symmetry)",
        "category": "PSL: Symmetry", "unit": "degrees",
        "value_path": ["symmetry", "canthal_tilt_diff"],
        "definition": "Absolute difference between left and right canthal tilt.",
        "landmarks": ["right_inner_canthus", "right_outer_canthus",
                      "left_inner_canthus", "left_outer_canthus"],
        "formula": "|right_tilt - left_tilt|",
        "method": "Absolute difference of two angles.",
        "calibration": _ANGLE_NOTE, "status": "approximate",
        "note": _PSL_NOTE,
        "lines": [],
    },
    {
        "id": "eye_height_diff", "name": "Eye height difference (symmetry)",
        "category": "PSL: Symmetry", "unit": "mm (estimated)",
        "value_path": ["symmetry", "eye_height_diff"],
        "definition": "Vertical difference between left and right outer canthi.",
        "landmarks": ["right_outer_canthus", "left_outer_canthus"],
        "formula": "|y(right_outer) - y(left_outer)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "approximate",
        "note": _PSL_NOTE,
        "lines": [],
    },
    {
        "id": "mouth_corner_height_diff", "name": "Mouth corner height difference (symmetry)",
        "category": "PSL: Symmetry", "unit": "mm (estimated)",
        "value_path": ["symmetry", "mouth_corner_height_diff"],
        "definition": "Vertical difference between left and right mouth corners.",
        "landmarks": ["right_mouth_corner", "left_mouth_corner"],
        "formula": "|y(right_corner) - y(left_corner)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Mouth corner landmarks vary with expression.",
        "lines": [],
    },
    {
        "id": "zygion_height_diff", "name": "Zygion height difference (symmetry)",
        "category": "PSL: Symmetry", "unit": "mm (estimated)",
        "value_path": ["symmetry", "zygion_height_diff"],
        "definition": "Vertical difference between left and right cheekbone landmarks.",
        "landmarks": ["right_zygion", "left_zygion"],
        "formula": "|y(right_zygion) - y(left_zygion)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Zygion landmarks are approximate.",
        "lines": [],
    },
    {
        "id": "gonion_height_diff", "name": "Gonion height difference (symmetry)",
        "category": "PSL: Symmetry", "unit": "mm (estimated)",
        "value_path": ["symmetry", "gonion_height_diff"],
        "definition": "Vertical difference between left and right jaw angle landmarks.",
        "landmarks": ["right_gonion", "left_gonion"],
        "formula": "|y(right_gonion) - y(left_gonion)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Gonion landmarks are approximate.",
        "lines": [],
    },
    {
        "id": "midface_ratio", "name": "Lower-to-middle facial height ratio (legacy alias)", "duplicate_of": "chin_projection_ratio",
        "category": "PSL: Midface", "unit": "ratio",
        "value_path": ["proportions", "midface_ratio"],
        "definition": "Lower third height divided by middle third height.",
        "landmarks": ["trichion_approx", "glabella_approx", "subnasale_approx", "menton"],
        "formula": "lower_third / mid_third",
        "method": "Ratio of vertical-axis differences.",
        "calibration": _RATIO_NOTE, "status": "unreliable",
        "note": _PSL_NOTE + " Inherits unreliable upper third in total. Legacy alias of chin_projection_ratio: the same calculation, comparing the lower and middle thirds rather than the midface alone. Count it once.",
        "lines": [],
    },
    {
        "id": "upper_face_height", "name": "Upper face height",
        "category": "PSL: FWHR", "unit": "mm (estimated)",
        "value_path": ["distances", "upper_face_height"],
        "definition": "Vertical distance from trichion to subnasale.",
        "landmarks": ["trichion_approx", "subnasale_approx"],
        "formula": "|y(trichion) - y(subnasale)|",
        "method": "Vertical-axis difference after head rotation removed.",
        "calibration": _SCALE_NOTE, "status": "unreliable",
        "note": _PSL_NOTE + " Trichion is unreliable (mesh top, not hairline).",
        "lines": [["trichion_approx", "subnasale_approx"]],
    },
    {
        "id": "nasal_width", "name": "Nasal width", "duplicate_of": "alar_base_width",
        "category": "PSL: Facial Fifths", "unit": "mm (estimated)",
        "value_path": ["distances", "nasal_width"],
        "definition": "Alar base width (same landmarks).",
        "landmarks": ["right_alar_point", "left_alar_point"],
        "formula": "sqrt((x2-x1)^2 + (y2-y1)^2 + (z2-z1)^2)",
        "method": "3D Euclidean distance between pose-normalized landmarks.",
        "calibration": _SCALE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Same as alar_base_width.",
        "lines": [["right_alar_point", "left_alar_point"]],
    },
    {
        "id": "right_jaw_angle", "name": "Right jaw angle",
        "category": "PSL: Jaw & Chin", "unit": "degrees",
        "value_path": ["angles_deg", "right_jaw_angle"],
        "definition": "Jaw angle at right gonion (zygion-gonion-menton).",
        "landmarks": ["right_zygion", "right_gonion", "menton"],
        "formula": "acos((v1·v2)/(|v1||v2|)) at gonion",
        "method": "2D angle in photo plane.",
        "calibration": _ANGLE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Approximate 2D estimate.",
        "lines": [["right_zygion", "right_gonion"], ["right_gonion", "menton"]],
    },
    {
        "id": "left_jaw_angle", "name": "Left jaw angle",
        "category": "PSL: Jaw & Chin", "unit": "degrees",
        "value_path": ["angles_deg", "left_jaw_angle"],
        "definition": "Jaw angle at left gonion (zygion-gonion-menton).",
        "landmarks": ["left_zygion", "left_gonion", "menton"],
        "formula": "acos((v1·v2)/(|v1||v2|)) at gonion",
        "method": "2D angle in photo plane.",
        "calibration": _ANGLE_NOTE, "status": "needs_verification",
        "note": _PSL_NOTE + " Approximate 2D estimate.",
        "lines": [["left_zygion", "left_gonion"], ["left_gonion", "menton"]],
    },
    {
        "id": "symmetry_jaw_width_diff", "name": "Jaw width diff (symmetry placeholder)",
        "category": "PSL: Symmetry", "unit": "mm (estimated)",
        "value_path": ["symmetry", "jaw_width_diff"],
        "definition": "Placeholder for jaw width symmetry (always None, single measure).",
        "landmarks": ["right_gonion", "left_gonion"],
        "formula": "N/A",
        "method": "N/A",
        "calibration": _SCALE_NOTE, "status": "unreliable",
        "note": _PSL_NOTE + " Single jaw width measure; no left/right split.",
        "lines": [],
    },
]

COORDINATE_CONVENTIONS = [
    "After processing, x points right, y points up and z points toward the camera.",
    "Landmarks come from MediaPipe as fractions of the photo. They are converted to pixels, "
    "with y and z flipped so that up and toward-the-camera are positive.",
    "Head rotation is removed with the rotation part of MediaPipe's pose matrix, cleaned with SVD.",
    "If that matrix is missing, contains invalid numbers or is a mirror image, no rotation is removed "
    "and head turn is reported as unavailable, so a turned head then affects the numbers.",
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

def calibration_metadata(ipd_pixels=None):
    """
    How the measurement scale of one analysis was set, and what it does not
    guarantee. Sent with every analysis, so the numbers carry their own caveat.

    ipd_pixels is the iris distance found in the photo, before scaling. Left
    out (None) it describes the method only, with no measured values.
    The standalone maths engine is untouched: it still reports
    "input_coordinate_units" and works on any coordinates it is given.
    """
    right, left = IRIS_LANDMARKS
    measured = ipd_pixels is not None
    return {
        "method": "assumed_interpupillary_distance",
        "status": "estimated",
        "physically_calibrated": False,
        "estimated_unit": "mm",
        "reference_landmarks": [right, left],
        "assumed_reference_distance_mm": REFERENCE_IPD_MM,
        "measured_reference_distance_px": float(ipd_pixels) if measured else None,
        "scale_mm_per_pixel": round(REFERENCE_IPD_MM / ipd_pixels, 6) if measured else None,
        "scaling_method": (
            f"After head rotation is removed, every landmark is multiplied by "
            f"{REFERENCE_IPD_MM} mm divided by the distance between the two iris centres "
            f"(landmarks {right} and {left}). The same factor applies to all three axes."
        ),
        "guarantees": [
            "Ratios, proportions and angles do not depend on the scale.",
            "Analysis stops with an error if the iris distance is zero, tiny or not a number.",
        ],
        "does_not_guarantee": [
            f"That the person's real pupil distance is {REFERENCE_IPD_MM} mm. It is an assumed "
            "average, and every absolute distance is wrong by the same percentage as that assumption.",
            "That the iris landmarks sit exactly on the iris centres. They come from a model, "
            "not from a physical measurement.",
            "Agreement with any physical or clinical reference. None has been checked.",
        ],
    }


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


def canonical_measurement_id(measurement_id: str) -> str:
    """
    The id of the measurement a value really comes from. Three PSL outputs
    repeat an earlier one under another name (see "duplicate_of"); anything
    that counts how many separate measurements were used must count them once.
    """
    for m in MEASUREMENTS:
        if m["id"] == measurement_id:
            return m.get("duplicate_of", measurement_id)
    return measurement_id


def landmark_table() -> list:
    """Landmarks with their index numbers, ready to send to the page."""
    return [
        {"name": name, "index": index, **LANDMARK_INFO[name]}
        for name, index in LANDMARKS.items()
    ]
