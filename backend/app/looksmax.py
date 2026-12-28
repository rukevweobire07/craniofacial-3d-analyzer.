"""
DEPRECATED: superseded by backend/app/psl.py, which the app uses.

This earlier engine has one preset with placeholder cut-offs, so it can never
give a tier, and nothing in the app calls it. It is kept only so its tests keep
running, and it will not be extended. New work goes in psl.py.

Looksmax Lab engine (entertainment only).

This is NOT part of the scientific measurements. The tier names and the
ranges below are community conventions, not scientific or medical
standards, and no score says anything about a person's worth.

Rules built into the code:
  * a metric that could not be calculated is left out, never scored as poor;
  * a tier is given only when enough metrics were really calculated
    (MIN_METRICS), otherwise the result says "insufficient". Metrics that
    are the same value under two names count once;
  * nothing here infers race or gender, and nothing recommends surgery.
"""

from typing import Optional

from backend.app.definitions import canonical_measurement_id
from backend.app.psl import TIERS  # one list of tier names, owned by psl.py

MIN_METRICS = 4


def _mean_canthal_tilt(measurements: dict) -> Optional[float]:
    angles = measurements.get("angles_deg", {})
    right = angles.get("right_canthal_tilt")
    left = angles.get("left_canthal_tilt")
    if right is None or left is None:
        return None
    return (right + left) / 2


# metric id -> how to read it and how to rate it.
# "cutoffs" are 5 ascending lower bounds, one for each tier after Normie:
# a value at or above the first cutoff is at least LTN, and so on.
# PLACEHOLDER numbers: they are here to make the code work and to be
# edited. They are not sourced and not validated.
PRESETS = {
    "mean_canthal_tilt": {
        "label": "Canthal tilt (mean of both eyes, degrees)",
        "get": _mean_canthal_tilt,
        "cutoffs": [-2.0, 1.0, 4.0, 6.0, 9.0],
        "status": "approximate",
        "placeholder": True,
    },
}


def _tier_index(value: float, cutoffs: list) -> int:
    return sum(1 for cutoff in cutoffs if value >= cutoff)


def evaluate(measurements: dict, presets: Optional[dict] = None,
             min_metrics: int = MIN_METRICS) -> dict:
    """
    Rate the metrics that can be calculated and, only if there are
    enough of them, combine them into one tier.
    """
    presets = PRESETS if presets is None else presets
    rated = []
    for metric_id, preset in presets.items():
        value = preset["get"](measurements)
        if value is None:
            continue
        rated.append({
            "id": metric_id,
            "label": preset["label"],
            "value": round(float(value), 2),
            "tier": TIERS[_tier_index(value, preset["cutoffs"])],
            "tier_index": _tier_index(value, preset["cutoffs"]),
            "placeholder_range": bool(preset.get("placeholder")),
        })

    # Two presets that read the same underlying value count once, so the
    # minimum cannot be met by one measurement under two names.
    used = len({canonical_measurement_id(m["id"]) for m in rated})
    result = {
        "mode": "entertainment",
        "metrics_used": used,
        "metrics_available": len(presets),
        "metrics_required": min_metrics,
        "metrics": rated,
        "tier": None,
    }

    if used < min_metrics:
        result["message"] = (
            f"Insufficient data: {used} of the {min_metrics} metrics needed "
            "for a tier could be calculated. No tier is given."
        )
        return result

    mean_index = sum(m["tier_index"] for m in rated) / len(rated)
    result["tier"] = TIERS[int(round(mean_index))]
    result["message"] = (
        f"Entertainment only. Based on {used} metrics. Ranges are "
        "community conventions, not scientific or medical standards."
    )
    return result
