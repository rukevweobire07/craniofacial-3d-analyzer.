import numpy as np
import pytest

from backend.app.validation import (
    mean_absolute_error,
    root_mean_squared_error,
    bias,
    bland_altman,
    agreement_report,
)

# Differences (estimated - reference) are [0, 1, -2]
EST = [10, 12, 14]
REF = [10, 11, 16]


def test_mae():
    assert mean_absolute_error(EST, REF) == pytest.approx(1.0)


def test_rmse():
    assert root_mean_squared_error(EST, REF) == pytest.approx(np.sqrt(5 / 3))


def test_bias_sign():
    # mean difference = -1/3: the system under-measures on average
    assert bias(EST, REF) == pytest.approx(-1 / 3)


def test_bland_altman_limits():
    result = bland_altman(EST, REF)
    sd = np.std([0, 1, -2], ddof=1)

    assert result["bias"] == pytest.approx(-1 / 3)
    assert result["sd_of_differences"] == pytest.approx(sd)
    assert result["lower_limit"] == pytest.approx(-1 / 3 - 1.96 * sd)
    assert result["upper_limit"] == pytest.approx(-1 / 3 + 1.96 * sd)


def test_perfect_agreement():
    report = agreement_report(EST, EST)

    assert report["mae"] == 0
    assert report["rmse"] == 0
    assert report["bias"] == 0


def test_report_contains_pair_count():
    assert agreement_report(EST, REF)["n_pairs"] == 3


def test_length_mismatch():
    with pytest.raises(ValueError):
        mean_absolute_error([1, 2, 3], [1, 2])


def test_too_few_pairs():
    with pytest.raises(ValueError):
        bland_altman([1], [1])


def test_non_finite_values():
    with pytest.raises(ValueError):
        bias([1, np.nan], [1, 2])


def test_non_numeric_values():
    with pytest.raises(ValueError):
        bias(["a", "b"], [1, 2])
