"""
Two measurement notes used to say something untrue. These tests keep them honest:
the pupil distance is the scale reference, and the five 'fifths' segments are not
the classical equal fifths.
"""

from backend.app.definitions import MEASUREMENTS


def note(measurement_id):
    return next(m for m in MEASUREMENTS if m["id"] == measurement_id)["note"]


def test_the_pupil_distance_is_described_as_the_calibration_constant_it_is():
    text = note("interpupillary_width")
    assert "scale reference" in text and "63" in text and "calibration constant" in text
    assert "not an independent measurement" in text


def test_the_fifths_note_no_longer_claims_a_twenty_percent_ideal_applies():
    text = note("fifths_pct")
    assert "Classical ideal: 20% each" not in text
    assert "do not add up to the interpupillary width" in text
    assert "not the classical facial fifths" in text
