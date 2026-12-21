"""
The type scale lives in :root as --text-* tokens. These checks stop a token
from being defined and then ignored (or used without being defined), which
would silently fall back to the browser default size.
"""

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[2] / "frontend" / "css" / "app.css").read_text(encoding="utf-8")

TOKENS = {
    "--text-page-title": "26px",
    "--text-card-heading": "15px",
    "--text-body": "15px",
    "--text-label": "11px",
    "--text-mono": "0.92em",
}


def root_block():
    return re.search(r":root\s*\{(.*?)\n\}", CSS, re.S).group(1)


def test_every_token_is_defined_in_root_with_the_expected_value():
    root = root_block()
    for name, value in TOKENS.items():
        assert re.search(rf"{re.escape(name)}:\s*{re.escape(value)};", root), name


def test_every_token_is_used_somewhere():
    for name in TOKENS:
        assert f"var({name})" in CSS, name


def test_no_text_token_is_used_without_being_defined():
    used = set(re.findall(r"var\((--text-[a-z-]+)\)", CSS))
    assert used <= set(TOKENS), used - set(TOKENS)
