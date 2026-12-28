"""
Experimental PSL-style index (entertainment only).

This reads an analysis that already exists. It never detects a face, never
stores a photo, and never infers race, sex or age. The index is not a
percentile, not a measure of attractiveness and not a medical result.

How a result is produced, in order (all of it is driven by PROFILE below, so
the same input and the same profile version always give the same output):

  1. Eligibility. A profile metric is used only if every measurement it reads
     is currently marked "approximate" in definitions.py, is not an alias of
     another measurement, and has a value. Measurements flagged
     "needs_verification" or "unreliable" are listed but never scored.
  2. Normalisation. A value becomes a 0-100 index from an explicit target band
     and falloff (see _normalise).
  3. Aggregation. A weighted mean per category, then a weighted mean of the
     categories that have a score.
  4. Gates. Without enough independent metrics and categories there is no
     score and no tier, only an "insufficient_data" result that says why.
  5. Confidence. Reported next to the index and never mixed into it.
     Uncertainty does not lower the index.

Where the numbers come from. A target band is a documented convention, and its
provenance says which kind. The falloff (how far outside the band the index
reaches zero) and the weights are design choices of this profile. They are
labelled "design_choice" because no study fixes them. Changing any of them
means a new PROFILE_VERSION.
"""

from typing import Optional

from backend.app import definitions

# Display names of the six bins of the 0-100 index. The only list of them.
TIERS = ["Normie", "LTN", "MTN", "HTN", "Chadlite", "Chad"]

PROFILE_ID = "psl-experimental"
PROFILE_VERSION = "1.0.0"

DISCLAIMER = (
    "Experimental entertainment index. It is not a percentile, not a measure of "
    "attractiveness or worth, and not clinically validated. Targets are community "
    "or classical conventions, and the scale is a design choice. It does not infer "
    "race, sex or age and it does not recommend any procedure."
)

# Provenance labels. "literature" is reserved for a cited study; this profile
# currently has none, and a test fails if a "literature" entry has no citation.
COMMUNITY = "community_convention"
CLASSICAL = "classical_canon"
LITERATURE = "literature"
PROVENANCE_KINDS = (COMMUNITY, CLASSICAL, LITERATURE)

PROFILE = {
    "id": PROFILE_ID,
    "version": PROFILE_VERSION,
    "gates": {
        "min_metrics": 4,
        "min_categories": 3,
        # A cropped face means some landmarks are guesses, so nothing is scored.
        "blocking_quality_checks": ["face_in_frame"],
    },
    "categories": {
        "eyes": {"label": "Eyes", "weight": 1.0},
        "symmetry": {"label": "Symmetry", "weight": 1.0},
        "proportions": {"label": "Proportions", "weight": 1.0},
    },
    "metrics": [
        {
            "id": "mean_canthal_tilt",
            "label": "Canthal tilt (mean of both eyes)",
            "category": "eyes",
            "inputs": ["right_canthal_tilt", "left_canthal_tilt"],
            "derive": "mean",
            "unit": "degrees",
            "direction": "target_band",
            "band": [5.0, 8.0],
            "falloff": 10.0,
            "weight": 1.0,
            "provenance": {
                "target": COMMUNITY,
                "target_note": "Positive tilt of about +5 to +8 degrees is the usual community target. "
                               "Not from a cited study; population averages differ.",
                "curve": "design_choice",
            },
        },
        {
            "id": "canthal_tilt_symmetry",
            "label": "Left-right difference in canthal tilt",
            "category": "symmetry",
            "inputs": ["canthal_tilt_diff"],
            "derive": "identity",
            "unit": "degrees",
            "direction": "lower_is_better",
            "band": [0.0, 0.0],
            "falloff": 10.0,
            "weight": 1.0,
            "provenance": {
                "target": CLASSICAL,
                "target_note": "Perfect left-right symmetry (no difference) as the target. "
                               "Every real face differs somewhat.",
                "curve": "design_choice",
            },
        },
        {
            "id": "eye_level_symmetry",
            "label": "Left-right difference in outer eye corner height",
            "category": "symmetry",
            "inputs": ["eye_height_diff"],
            "derive": "over_ipd",
            "unit": "fraction of pupil distance",
            "direction": "lower_is_better",
            "band": [0.0, 0.0],
            "falloff": 0.05,
            "weight": 1.0,
            "provenance": {
                "target": CLASSICAL,
                "target_note": "Both outer eye corners at the same height as the target. Divided by the "
                               "assumed pupil distance so the unit does not depend on the 63 mm assumption.",
                "curve": "design_choice",
            },
        },
        {
            "id": "mid_to_lower_third_ratio",
            "label": "Middle third height compared with lower third height",
            "category": "proportions",
            "inputs": ["mid_third_height", "lower_third_height"],
            "derive": "ratio",
            "unit": "ratio",
            "direction": "target_band",
            "band": [1.0, 1.0],
            "falloff": 0.5,
            "weight": 1.0,
            "provenance": {
                "target": CLASSICAL,
                "target_note": "The classical canon of equal facial thirds. The upper third is left out "
                               "because it is measured to the mesh top, not the hairline.",
                "curve": "design_choice",
            },
        },
    ],
    # Evenly spaced display bins over 0-100. Not community thresholds.
    "tiers": {"names": TIERS, "basis": "evenly_spaced_display_bins"},
}

# Why a measurement is not scored, where the generic reason would not be enough.
SPECIAL_REASONS = {
    "interpupillary_width": (
        "calibration_constant",
        "This is the distance the whole face is scaled to (63 mm), so it is the same for every photo "
        "and says nothing about the face.",
    ),
    "fifths": (
        "no_valid_target",
        "These five segments are measured across the eyes and divided by the pupil distance. They are "
        "not the classical facial fifths, and five equal parts cannot each be 20 percent of a length "
        "that they together exceed.",
    ),
    "fifths_pct": (
        "no_valid_target",
        "The classical 20 percent target does not apply when the denominator is the pupil distance, "
        "because the five segments together span more than that distance.",
    ),
    "symmetry_canthal_tilt_diff": (
        "duplicate",
        "Same value as canthal_tilt_diff, counted once through that measurement.",
    ),
}

# Measurements that are the same value under two names but not flagged in definitions.py.
EXTRA_ALIASES = {"symmetry_canthal_tilt_diff": "canthal_tilt_diff"}


# --------------------------------------------------------------------------
# Reading values
# --------------------------------------------------------------------------

def _by_id() -> dict:
    return {m["id"]: m for m in definitions.MEASUREMENTS}


def _read(measurements: dict, measurement_id: str):
    path = _by_id()[measurement_id]["value_path"]
    node = measurements
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _number(value) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or value in (float("inf"), float("-inf")):
        return None
    return float(value)


def _derive(kind: str, values: list) -> Optional[float]:
    if any(v is None for v in values):
        return None
    if kind == "identity":
        return values[0]
    if kind == "mean":
        return sum(values) / len(values)
    if kind == "over_ipd":
        return values[0] / definitions.REFERENCE_IPD_MM
    if kind == "ratio":
        return values[0] / values[1] if values[1] > 1e-9 else None
    raise ValueError(f"unknown derivation {kind}")


def _normalise(value: float, spec: dict) -> float:
    """
    0-100 index. Inside the target band the index is 100. Outside it falls in a
    straight line to 0 at `falloff` away from the nearest edge of the band.
    "lower_is_better" uses the same line with the band [0, 0].
    """
    low, high = spec["band"]
    distance = 0.0 if low <= value <= high else min(abs(value - low), abs(value - high))
    return max(0.0, 100.0 * (1.0 - distance / spec["falloff"]))


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------

def _metric_state(spec: dict, measurements: dict, by_id: dict) -> dict:
    inputs = spec["inputs"]
    row = {
        "id": spec["id"],
        "label": spec["label"],
        "category": spec["category"],
        "unit": spec["unit"],
        "weight": spec["weight"],
        "inputs": inputs,
        "reference": {
            "direction": spec["direction"],
            "band": spec["band"],
            "falloff": spec["falloff"],
            "provenance": spec["provenance"],
        },
        "value": None,
        "index": None,
        "state": "missing",
        "reason": None,
    }
    ineligible = [i for i in inputs
                  if by_id[i]["status"] != "approximate" or i in EXTRA_ALIASES
                  or "duplicate_of" in by_id[i]]
    if ineligible:
        row["state"] = "ineligible"
        row["reason"] = "Reads " + ", ".join(ineligible) + ", which is not eligible for the primary index."
        return row
    value = _derive(spec["derive"], [_number(_read(measurements, i)) for i in inputs])
    if value is None:
        row["reason"] = "A needed measurement could not be calculated for this photo."
        return row
    row["value"] = round(value, 4)
    row["state"] = "scored"
    row["_raw"] = value
    return row


def _audit(by_id: dict, used_inputs: dict) -> list:
    """Every measurement once: scored, flagged or excluded, each with a reason."""
    rows = []
    for m in definitions.MEASUREMENTS:
        mid = m["id"]
        if mid in used_inputs:
            role, code, reason = "scored", "used", f"Read by the metric {used_inputs[mid]}."
        elif mid in SPECIAL_REASONS:
            role, (code, reason) = "excluded", SPECIAL_REASONS[mid]
        elif "duplicate_of" in m:
            role, code = "excluded", "duplicate"
            reason = f"Same value as {m['duplicate_of']}, counted once through that measurement."
        elif m["status"] == "needs_verification":
            role, code = "flagged", "needs_verification"
            reason = "Shown for information. Its landmarks are not verified, so it does not affect the index."
        elif m["status"] == "unreliable":
            role, code = "flagged", "unreliable"
            reason = "Shown for information. It is unreliable, so it does not affect the index."
        else:
            role, code = "excluded", "no_documented_target"
            reason = "No documented reference target in this profile, so it is not scored."
        rows.append({"id": mid, "name": m["name"], "status": m["status"],
                     "role": role, "code": code, "reason": reason})
    return rows


def _insufficient(base: dict, reasons: list) -> dict:
    base["status"] = "insufficient_data"
    base["insufficient_reasons"] = reasons
    base["overall"] = {"index": None, "tier": None}
    for metric in base["metrics"]:
        metric["index"] = None  # no score is shown from data that fails the gates
    for category in base["categories"]:
        category["index"] = None
    return base


def evaluate(measurements: dict, quality: Optional[list] = None, profile: Optional[dict] = None) -> dict:
    """
    Build the experimental index from an analysis' `measurements` (and, optionally,
    its `quality` list). Returns a JSON-ready dict, always the same shape.
    """
    profile = PROFILE if profile is None else profile
    by_id = _by_id()
    quality = quality or []
    gates = profile["gates"]

    metrics = [_metric_state(spec, measurements, by_id) for spec in profile["metrics"]]
    specs = {s["id"]: s for s in profile["metrics"]}
    raw_index = {}  # unrounded, so the overall is not built from numbers already rounded for display
    for row in metrics:
        if row["state"] == "scored":
            raw_index[row["id"]] = _normalise(row.pop("_raw"), specs[row["id"]])
            row["index"] = round(raw_index[row["id"]], 1)
    used_inputs = {i: row["id"] for row in metrics if row["state"] == "scored" for i in row["inputs"]}

    categories = []
    raw_category = {}
    for cid, cat in profile["categories"].items():
        scored = [m for m in metrics if m["category"] == cid and m["state"] == "scored"]
        total = [m for m in metrics if m["category"] == cid]
        weight_sum = sum(m["weight"] for m in scored)
        index = (sum(raw_index[m["id"]] * m["weight"] for m in scored) / weight_sum) if scored else None
        if index is not None:
            raw_category[cid] = index
        categories.append({
            "id": cid, "label": cat["label"], "weight": cat["weight"],
            "index": round(index, 1) if index is not None else None,
            "metrics_used": len(scored), "metrics_total": len(total),
        })

    used = sum(1 for m in metrics if m["state"] == "scored")
    cats_used = sum(1 for c in categories if c["index"] is not None)
    warnings = [c for c in quality if c.get("status") == "warn"]
    blockers = [c for c in warnings if c.get("id") in gates["blocking_quality_checks"]]

    result = {
        "mode": "entertainment",
        "profile": {"id": profile["id"], "version": profile["version"]},
        "disclaimer": DISCLAIMER,
        "metrics": metrics,
        "categories": categories,
        "coverage": {
            "metrics_used": used, "metrics_required": gates["min_metrics"],
            "metrics_in_profile": len(metrics),
            "categories_used": cats_used, "categories_required": gates["min_categories"],
        },
        "measurements": _audit(by_id, used_inputs),
        "status": "scored",
        "insufficient_reasons": [],
        "overall": {"index": None, "tier": None},
    }

    reasons = []
    if used < gates["min_metrics"]:
        reasons.append(f"{used} of the {gates['min_metrics']} metrics needed could be used.")
    if cats_used < gates["min_categories"]:
        reasons.append(f"{cats_used} of the {gates['min_categories']} categories needed have a score.")
    for check in blockers:
        reasons.append(f"Photo check failed: {check.get('label', check['id'])}. Landmarks outside the photo are guesses.")
    for m in metrics:
        if m["state"] != "scored":
            reasons.append(f"{m['label']}: {m['reason']}")

    result["confidence"] = _confidence(metrics, warnings)
    if used < gates["min_metrics"] or cats_used < gates["min_categories"] or blockers:
        result["confidence"] = {"level": "insufficient", "coverage": used / len(metrics),
                                "quality_warnings": len(warnings), "reasons": ["No score was produced."]}
        return _insufficient(result, reasons)

    weight_sum = sum(c["weight"] for c in categories if c["id"] in raw_category)
    overall = sum(raw_category[c["id"]] * c["weight"] for c in categories if c["id"] in raw_category) / weight_sum
    result["overall"] = {"index": round(overall, 1), "tier": _tier(overall, profile)}
    return result


def _tier(index: float, profile: dict) -> str:
    names = profile["tiers"]["names"]
    return names[min(len(names) - 1, int(index / (100.0 / len(names))))]


def _confidence(metrics: list, warnings: list) -> dict:
    """
    How far to trust the measurements behind the index. It is reported beside the
    index and never changes it. It is never "high": every input is an approximate
    value from one photo, scaled by an assumed pupil distance.
    """
    reasons = ["Every input is approximate and one photo cannot check it.",
               "Distances assume a 63 mm pupil distance; ratios and angles do not."]
    missing = [m for m in metrics if m["state"] != "scored"]
    if missing:
        reasons.append(f"{len(missing)} metric(s) could not be used.")
    for w in warnings:
        reasons.append(f"Photo check flagged: {w.get('label', w['id'])}.")
    level = "low" if (warnings or missing) else "moderate"
    return {"level": level, "coverage": round(1 - len(missing) / len(metrics), 3),
            "quality_warnings": len(warnings), "reasons": reasons}


PROVENANCE_LABELS = {
    COMMUNITY: "Community convention. Widely repeated, not from a cited study.",
    CLASSICAL: "Classical canon. An art and anatomy convention, not population data.",
    LITERATURE: "Published study. Must come with a citation.",
    "design_choice": "Design choice of this profile. No study fixes it.",
}

# The method in plain steps, so a published result can be reproduced by hand.
METHOD = [
    "Read the measurements named under each metric's inputs. A metric is used only when every input is "
    "currently approximate, is not an alias and has a number.",
    "Combine the inputs as the metric's derive field says: identity, mean, ratio (first over second), "
    "or over_ipd (millimetres divided by 63, the assumed pupil distance).",
    "Distance d is 0 when the value is inside the band [low, high], otherwise the gap to the nearest edge. "
    "For lower_is_better the band is [0, 0].",
    "Metric index = 100 x max(0, 1 - d / falloff).",
    "Category index = weighted mean of its used metrics' indices (weights as listed).",
    "Overall index = weighted mean of the category indices that have a score. Both are worked out from "
    "unrounded numbers and rounded to one decimal only for display.",
    "Tier = one of six evenly spaced bins of 0 to 100 (bin = floor(index / (100 / 6))).",
    "If fewer than min_metrics metrics or min_categories categories are used, or a blocking photo check "
    "fails, there is no index, no tier and no per-metric index, only the reasons.",
    "Confidence is reported separately and never changes any index. It is never high.",
]


def eligibility_table(profile: Optional[dict] = None) -> list:
    """Every measurement and what this profile does with it, without needing an analysis."""
    profile = PROFILE if profile is None else profile
    used = {i: spec["id"] for spec in profile["metrics"] for i in spec["inputs"]}
    return _audit(_by_id(), used)


def describe_profile(profile: Optional[dict] = None) -> dict:
    """The profile as published, for the methodology page and for reproducing a result."""
    import copy
    profile = PROFILE if profile is None else profile
    out = copy.deepcopy(profile)
    out["disclaimer"] = DISCLAIMER
    out["tiers"]["names"] = list(profile["tiers"]["names"])
    out["method"] = list(METHOD)
    out["provenance_labels"] = dict(PROVENANCE_LABELS)
    out["eligibility"] = eligibility_table(profile)
    return out
