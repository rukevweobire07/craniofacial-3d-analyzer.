"""
Agreement statistics for comparing estimated measurements with
reference measurements.

Example: the analyzer estimates intercanthal width for 20 people, and
you also measured the same 20 people by another method. These
functions describe how closely the two lists agree.

Important:
    This is statistical comparison code. Running it does NOT make the
    analyzer clinically validated. That needs a proper study design,
    reference method and sample size.
"""

import numpy as np


def _paired(estimated, reference):
    """
    Convert two lists into NumPy arrays and check that they can be
    compared pair by pair. Raises ValueError if they cannot.
    """
    est = np.asarray(estimated, dtype=np.float64)
    ref = np.asarray(reference, dtype=np.float64)

    if est.ndim != 1 or ref.ndim != 1:
        raise ValueError("Inputs must be one-dimensional lists of numbers.")

    if est.shape != ref.shape:
        raise ValueError(
            f"Both lists need the same length, got {est.size} and {ref.size}."
        )

    if est.size < 2:
        raise ValueError("At least 2 measurement pairs are required.")

    if not (np.all(np.isfinite(est)) and np.all(np.isfinite(ref))):
        raise ValueError("Inputs contain NaN or infinite values.")

    return est, ref


def mean_absolute_error(estimated, reference) -> float:
    """MAE: the average size of the error, ignoring direction."""
    est, ref = _paired(estimated, reference)
    return float(np.mean(np.abs(est - ref)))


def root_mean_squared_error(estimated, reference) -> float:
    """RMSE: like MAE, but large errors count for more (they are squared)."""
    est, ref = _paired(estimated, reference)
    return float(np.sqrt(np.mean((est - ref) ** 2)))


def bias(estimated, reference) -> float:
    """
    Mean signed error: estimated minus reference.
    Positive = the system tends to over-measure.
    Negative = the system tends to under-measure.
    """
    est, ref = _paired(estimated, reference)
    return float(np.mean(est - ref))


def bland_altman(estimated, reference) -> dict:
    """
    Bland-Altman limits of agreement.

    Uses the differences (estimated - reference). About 95% of future
    differences are expected to fall between the lower and upper limit,
    if the differences are roughly normally distributed.
    """
    est, ref = _paired(estimated, reference)
    diff = est - ref

    mean_diff = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1))  # ddof=1: sample standard deviation

    return {
        "bias": mean_diff,
        "sd_of_differences": sd_diff,
        "lower_limit": mean_diff - 1.96 * sd_diff,
        "upper_limit": mean_diff + 1.96 * sd_diff,
    }


def agreement_report(estimated, reference) -> dict:
    """All of the above in one dictionary, rounded for reading."""
    ba = bland_altman(estimated, reference)

    return {
        "n_pairs": len(estimated),
        "mae": round(mean_absolute_error(estimated, reference), 3),
        "rmse": round(root_mean_squared_error(estimated, reference), 3),
        "bias": round(ba["bias"], 3),
        "sd_of_differences": round(ba["sd_of_differences"], 3),
        "lower_limit_of_agreement": round(ba["lower_limit"], 3),
        "upper_limit_of_agreement": round(ba["upper_limit"], 3),
    }
