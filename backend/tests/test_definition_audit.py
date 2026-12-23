"""
Names and descriptions must say what the maths really calculates.

Three measurements had names that claimed more than their formula does:
"chin projection" is the vertical height of the lower third, the "midface
ratio" divides the lower third by the middle third, and the "facial
width-to-height ratio" divides by the height from the top of the face mesh,
which is not a hairline. IDs and value paths stay as they were, so nothing
that reads the API breaks; only the display text is corrected.
"""

import pytest

from backend.app import definitions
from backend.app.anthropometrics import compute_anthropometrics

BY_ID = {m["id"]: m for m in definitions.MEASUREMENTS}


@pytest.fixture
def numbers(psl_landmarks):
    return compute_anthropometrics(psl_landmarks)


# --- identifiers and API paths are preserved ---

@pytest.mark.parametrize("measurement_id, path", [
    ("chin_projection", ["distances", "chin_projection"]),
    ("chin_projection_ratio", ["proportions", "chin_projection_ratio"]),
    ("midface_ratio", ["proportions", "midface_ratio"]),
    ("fwh_ratio", ["proportions", "fwh_ratio"]),
])
def test_ids_and_value_paths_are_unchanged(measurement_id, path):
    assert BY_ID[measurement_id]["value_path"] == path


def test_every_definition_still_resolves_to_an_engine_output(numbers):
    for m in definitions.MEASUREMENTS:
        section, key = m["value_path"]
        assert key in numbers[section], m["id"]


# --- the names describe the calculations ---

def test_the_vertical_height_is_not_called_a_projection(numbers):
    # The engine's "chin_projection" is the lower third height, exactly.
    assert numbers["distances"]["chin_projection"] == numbers["distances"]["lower_third_height"] == 20.0
    name = BY_ID["chin_projection"]["name"]
    assert "projection" not in name.lower()
    assert "legacy alias" in name
    assert "not how far the chin projects" in BY_ID["chin_projection"]["definition"]


def test_no_vertical_only_measurement_is_named_a_projection():
    # Projection means forward depth. A formula that only reads y cannot show it.
    for m in definitions.MEASUREMENTS:
        if m["formula"].startswith("|y("):
            assert "projection" not in m["name"].lower(), m["id"]


def test_the_two_third_ratios_are_named_for_what_they_divide(numbers):
    # lower third (20) over middle third (30) on the hand-made face.
    expected = round(20 / 30, 3)
    assert numbers["proportions"]["midface_ratio"] == numbers["proportions"]["chin_projection_ratio"] == expected
    for measurement_id in ("midface_ratio", "chin_projection_ratio"):
        name = BY_ID[measurement_id]["name"].lower()
        assert "lower-to-middle" in name
        assert "chin projection" not in name
        assert "midface ratio" not in name
    assert "legacy alias" in BY_ID["midface_ratio"]["name"]


def test_fwhr_is_named_for_its_real_denominator(numbers):
    # Denominator on the hand-made face: top of mesh (y=60) to subnasale (y=10).
    assert numbers["distances"]["upper_face_height"] == 50.0
    expected = round(numbers["distances"]["bizygomatic_width"] / 50.0, 3)
    assert numbers["proportions"]["fwh_ratio"] == expected

    m = BY_ID["fwh_ratio"]
    assert "mesh-top-to-subnasale" in m["name"]
    assert "experimental" in m["name"]
    assert "not the hairline" in m["definition"]
    assert m["formula"] == "bizygomatic_width / upper_face_height"


def test_the_fwhr_note_no_longer_offers_literature_ranges():
    note = BY_ID["fwh_ratio"]["note"]
    assert "1.6" not in note and "1.4" not in note
    assert "do not compare" in note


# --- aliases stay aliases ---

def test_legacy_aliases_point_at_a_real_original_that_is_not_an_alias_itself():
    for m in definitions.MEASUREMENTS:
        original = m.get("duplicate_of")
        if original:
            assert original in BY_ID, m["id"]
            assert "duplicate_of" not in BY_ID[original], (m["id"], original)


def test_aliases_still_count_once():
    assert definitions.canonical_measurement_id("chin_projection") == "lower_third_height"
    assert definitions.canonical_measurement_id("midface_ratio") == "chin_projection_ratio"
    assert definitions.canonical_measurement_id("fwh_ratio") == "fwh_ratio"


# --- warnings are kept ---

@pytest.mark.parametrize("measurement_id, status", [
    ("upper_face_height", "unreliable"),
    ("chin_projection_ratio", "unreliable"),
    ("midface_ratio", "unreliable"),
    ("fwh_ratio", "needs_verification"),
    ("alar_base_width", "needs_verification"),
])
def test_warning_statuses_are_kept(measurement_id, status):
    assert BY_ID[measurement_id]["status"] == status
