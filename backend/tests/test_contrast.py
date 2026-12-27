"""
Colour contrast checks for the light theme (WCAG 2.x relative luminance).

The tokens are read from :root in app.css, so changing a colour there that
makes text unreadable fails here instead of being noticed on a screenshot.
Text needs 4.5:1. Borders of form controls and the focus ring need 3:1
(WCAG 1.4.11). The pale card border (--line) is decorative and is not held
to 3:1; the dashed drop zone and the form controls use --line-strong instead.
"""

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[2] / "frontend" / "css" / "app.css").read_text(encoding="utf-8")


def tokens():
    root = re.search(r":root\s*\{(.*?)\n\}", CSS, re.S).group(1)
    return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9A-Fa-f]{6});", root))


def _lin(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour):
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def ratio(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


T = tokens()
SURFACES = ("bg", "panel", "panel-2", "soft")


def test_the_palette_is_the_agreed_one():
    expected = {
        "bg": "#F6F8F6", "panel": "#FFFFFF", "panel-2": "#EEF3EF", "soft": "#E7F2EB",
        "line": "#DEE6E0", "text": "#202A25", "accent": "#176B4D",
    }
    for name, value in expected.items():
        assert T[name].upper() == value, name


def test_body_and_muted_text_are_readable_on_every_surface():
    for surface in SURFACES:
        for fg in ("text", "muted"):
            assert ratio(T[fg], T[surface]) >= 4.5, (fg, surface, ratio(T[fg], T[surface]))


def test_status_and_link_colours_are_readable_as_text_on_every_surface():
    for surface in SURFACES:
        for fg in ("accent", "accent-hover", "ok", "warn", "bad", "info"):
            assert ratio(T[fg], T[surface]) >= 4.5, (fg, surface, ratio(T[fg], T[surface]))


def test_button_text_is_readable_in_both_states():
    for bg in ("accent", "accent-hover", "accent-2"):
        assert ratio(T["on-accent"], T[bg]) >= 4.5, bg


def test_form_control_borders_and_focus_ring_reach_3_to_1():
    for surface in ("bg", "panel", "panel-2"):
        assert ratio(T["line-strong"], T[surface]) >= 3.0, surface
    for surface in SURFACES:
        assert ratio(T["accent"], T[surface]) >= 3.0, surface


def test_the_landmark_stage_stays_dark_with_readable_text():
    assert luminance(T["stage"]) < 0.02
    assert ratio(T["on-stage"], T["stage"]) >= 7.0


def test_the_page_declares_a_light_colour_scheme():
    html = (Path(__file__).resolve().parents[2] / "frontend" / "index.html").read_text(encoding="utf-8")
    assert 'content="light"' in html and "color-scheme: light" in CSS
