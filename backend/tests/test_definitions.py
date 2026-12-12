"""
Checks that the written definitions (definitions.py) agree with the
maths (anthropometrics.py), so the web page can never describe a
measurement the engine does not produce.
"""

import numpy as np

from backend.app import definitions
from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics


def synthetic_landmarks():
    v = np.zeros((478, 3))
    v[10] = [0, 30, 0]
    v[9] = [0, 20, 0]
    v[2] = [0, 10, 0]
    v[152] = [0, 0, 0]
    v[133] = [0, 0, 0]
    v[362] = [30, 0, 0]
    v[48] = [0, 0, 0]
    v[278] = [20, 0, 0]
    v[33] = [-10, 2, 0]
    v[263] = [40, 3, 0]
    return v


def numeric_paths(result):
    paths = set()
    for section in ("distances", "proportions", "angles_deg"):
        for key, value in result[section].items():
            if key != "unit":
                paths.add((section, key))
    return paths


def test_every_value_path_exists_in_engine_output():
    result = compute_anthropometrics(synthetic_landmarks())

    for m in definitions.MEASUREMENTS:
        section, key = m["value_path"]
        assert key in result[section], m["id"]
        assert result[section][key] is not None, m["id"]


def test_every_engine_output_is_defined():
    result = compute_anthropometrics(synthetic_landmarks())
    defined = {tuple(m["value_path"]) for m in definitions.MEASUREMENTS}

    assert defined == numeric_paths(result)


def test_measurement_ids_are_unique():
    ids = [m["id"] for m in definitions.MEASUREMENTS]
    assert len(ids) == len(set(ids))


def test_measurement_landmarks_and_lines_exist():
    for m in definitions.MEASUREMENTS:
        for name in m["landmarks"]:
            assert name in LANDMARKS, (m["id"], name)
        for a, b in m["lines"]:
            assert a in LANDMARKS and b in LANDMARKS, m["id"]


def test_every_landmark_has_valid_info():
    assert set(definitions.LANDMARK_INFO) == set(LANDMARKS)

    for name, info in definitions.LANDMARK_INFO.items():
        assert info["group"] in definitions.GROUPS, name
        assert info["status"] in definitions.STATUS_LABELS, name


def test_every_measurement_status_is_defined():
    for m in definitions.MEASUREMENTS:
        assert m["status"] in definitions.STATUS_LABELS, m["id"]


def test_landmark_table_uses_engine_indices():
    for row in definitions.landmark_table():
        assert row["index"] == LANDMARKS[row["name"]]
