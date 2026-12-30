"""
PSL_AUDIT_AND_METHODOLOGY.md must describe the engine that is actually running.
If a target, a weight, a gate or a measurement's role changes in psl.py and the
document is not updated, these tests fail.
"""

import re
from pathlib import Path

from backend.app import psl

DOC = (Path(__file__).resolve().parents[2] / "PSL_AUDIT_AND_METHODOLOGY.md").read_text(encoding="utf-8")
PROFILE = psl.describe_profile()


def row(metric_id):
    lines = [l for l in DOC.splitlines() if l.startswith(f"| `{metric_id}` |") and "Falloff" not in l]
    assert lines, f"{metric_id} has no row in the metrics table"
    return lines[0]


def test_the_document_names_the_profile_version_it_describes():
    assert f"`{PROFILE['id']}` version `{PROFILE['version']}`" in DOC


def test_every_metric_row_matches_the_engine():
    for m in PROFILE["metrics"]:
        text = next(l for l in DOC.splitlines()
                    if l.startswith(f"| `{m['id']}` |") and m["category"].capitalize() in l)
        assert f"| {m['falloff']:g} |" in text and f"| {m['weight']:g} |" in text, m["id"]
        assert all(f"`{i}`" in text for i in m["inputs"]), m["id"]
        assert f"({m['derive']})" in text, m["id"]
        low, high = m["band"]
        if m["direction"] == "target_band":
            assert (f"| {low:g} |" if low == high else f"| {low:g} to {high:g} |") in text, m["id"]
        else:
            assert "lower is better" in text, m["id"]


def test_the_metric_table_lists_exactly_the_engines_metrics():
    in_doc = set(re.findall(r"^\| `([a-z_]+)` \| (?:Eyes|Symmetry|Proportions) \|", DOC, re.M))
    assert in_doc == {m["id"] for m in PROFILE["metrics"]}


def test_every_measurement_is_in_the_document_under_its_real_role():
    sections = {"scored": "### Used in the index", "flagged": "### Shown, never scored", "excluded": "### Left out"}
    positions = {role: DOC.index(h) for role, h in sections.items()}
    order = sorted(positions, key=positions.get)
    for r in PROFILE["eligibility"]:
        at = DOC.index(f"| `{r['id']}` | {r['reason']} |")
        mine = max((p for p in positions.values() if p < at), default=None)
        assert mine == positions[r["role"]], f"{r['id']} is under the wrong heading"
    assert order == ["scored", "flagged", "excluded"]
    counts = {role: sum(1 for r in PROFILE["eligibility"] if r["role"] == role) for role in sections}
    for role, h in sections.items():
        assert f"{h} ({counts[role]})" in DOC


def test_the_gates_and_tiers_in_the_document_are_the_engines():
    g = PROFILE["gates"]
    assert f"at least **{g['min_metrics']} metrics** in **{g['min_categories']} categories**" in DOC
    assert f"`{g['blocking_quality_checks'][0]}`" in DOC
    assert ", ".join(PROFILE["tiers"]["names"]) in DOC


def test_the_worked_example_is_the_one_the_engine_reproduces():
    assert "**58.3**" in DOC and "tier **HTN**" in DOC
    for n in ("= 70", "= 50", "= 40", "= 60"):
        assert n in DOC


def test_the_rejected_ideas_and_stale_sections_are_gone():
    for stale in ("Facts for Fact-Forcing Gate", "Phase 1: Foundation", "status weight", "Status weight"):
        assert stale not in DOC
    assert "dropped on 2026-12-27" in DOC
