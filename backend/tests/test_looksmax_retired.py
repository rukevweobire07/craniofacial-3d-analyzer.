"""
looksmax.py is retired in favour of psl.py. It stays only so its own tests keep
running, so these tests make sure nothing quietly starts depending on it again
and that the two cannot disagree about the tier names.
"""

import re
from pathlib import Path

from backend.app import looksmax, psl

APP = Path(__file__).resolve().parents[1] / "app"


def test_the_tier_names_have_one_owner():
    assert looksmax.TIERS is psl.TIERS
    assert psl.TIERS == ["Normie", "LTN", "MTN", "HTN", "Chadlite", "Chad"]


def test_no_app_module_imports_the_retired_engine():
    pattern = re.compile(r"(from backend\.app import[^\n]*\blooksmax\b|import backend\.app\.looksmax|"
                         r"from backend\.app\.looksmax)")
    users = [p.name for p in APP.glob("*.py") if p.name != "looksmax.py" and pattern.search(p.read_text(encoding="utf-8"))]
    assert users == []


def test_the_retired_engine_says_so_and_still_refuses_to_invent_a_tier():
    assert looksmax.__doc__.lstrip().startswith("DEPRECATED")
    assert "psl.py" in looksmax.__doc__.split("\n\n")[0]
    assert looksmax.evaluate({"angles_deg": {"right_canthal_tilt": 5, "left_canthal_tilt": 5}})["tier"] is None


def test_the_app_response_does_not_use_the_retired_engines_result_shape():
    # looksmax.evaluate returned "metrics_used"; the live index reports it under "coverage".
    result = psl.evaluate({}, [])
    assert "coverage" in result and "metrics_used" not in result
