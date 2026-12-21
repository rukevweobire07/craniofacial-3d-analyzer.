"""
Some PSL outputs are the same number as an earlier one under another name.
They are kept (the Lab planning table and the API use the names), but each
must say so in definitions.py, so a count of "how many measurements" cannot
quietly count one value twice.
"""

import itertools

import numpy as np

from backend.app import definitions
from backend.app.anthropometrics import compute_anthropometrics


def random_face():
    return np.random.default_rng(0).normal(size=(478, 3)) * 10


def numbers_by_measurement(result):
    found = {}
    for m in definitions.MEASUREMENTS:
        section, key = m["value_path"]
        value = result[section][key]
        if isinstance(value, (int, float)):
            found[m["id"]] = value
    return found


def test_declared_duplicates_really_are_equal():
    numbers = numbers_by_measurement(compute_anthropometrics(random_face()))
    declared = {m["id"]: m["duplicate_of"] for m in definitions.MEASUREMENTS if "duplicate_of" in m}

    assert declared  # the three known ones
    for copy, original in declared.items():
        assert numbers[copy] == numbers[original], (copy, original)


def test_every_pair_of_equal_numbers_is_declared():
    numbers = numbers_by_measurement(compute_anthropometrics(random_face()))
    undeclared = [
        (a, b)
        for (a, x), (b, y) in itertools.combinations(numbers.items(), 2)
        if x == y and definitions.canonical_measurement_id(a) != definitions.canonical_measurement_id(b)
    ]

    assert undeclared == []


def test_duplicate_points_at_a_real_different_measurement():
    ids = {m["id"] for m in definitions.MEASUREMENTS}
    for m in definitions.MEASUREMENTS:
        original = m.get("duplicate_of")
        if original is not None:
            assert original in ids and original != m["id"]
            assert "duplicate_of" not in next(x for x in definitions.MEASUREMENTS if x["id"] == original)


def test_canonical_id_maps_copies_and_leaves_others_alone():
    assert definitions.canonical_measurement_id("nasal_width") == "alar_base_width"
    assert definitions.canonical_measurement_id("alar_base_width") == "alar_base_width"
    assert definitions.canonical_measurement_id("not_a_measurement") == "not_a_measurement"
