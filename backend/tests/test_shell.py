"""
The application shell (sidebar, header, shared buttons and chips) in the light
theme. These read the real CSS and HTML so a later edit cannot quietly undo a
decision about target size, focus visibility or the dark landmark stage.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "frontend"
CSS = (ROOT / "css" / "app.css").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def rule(selector):
    """Every declaration block whose selector list is exactly `selector`, joined."""
    blocks = re.findall(r"(?m)^" + re.escape(selector) + r"\s*\{(.*?)\}", CSS, re.S)
    assert blocks, f"no rule for {selector}"
    return "\n".join(blocks)


def test_the_old_blue_accent_is_gone_from_the_css_and_the_page_icon():
    for old in ("4f8cff", "79, 140, 255", "07101f"):
        assert old not in CSS.lower() and old not in HTML.lower(), old
    assert "%23176B4D" in HTML  # the tab icon matches the brand mark


def test_menu_links_are_a_comfortable_target_size():
    assert int(re.search(r"min-height:\s*(\d+)px", rule(".nav a")).group(1)) >= 40


def test_a_focused_menu_link_keeps_its_ring_inside_the_scrolling_sidebar():
    assert "outline-offset: -2px" in rule(".nav a:focus-visible")


def test_the_current_page_is_not_shown_by_colour_alone():
    current = rule('.nav a[aria-current="page"]')
    assert "font-weight" in current and "box-shadow: inset 3px 0 0" in current


def test_the_header_keeps_a_stable_height_on_the_page_background():
    top = rule(".topbar")
    assert "min-height: 56px" in top and "246, 248, 246" in top


def test_the_mobile_menu_button_is_a_secondary_button_not_a_green_slab():
    menu = rule(".menu-btn")
    assert "var(--panel)" in menu and "var(--line-strong)" in menu


def test_buttons_have_hover_pressed_and_disabled_states():
    assert "button:hover" in CSS and "button:active" in CSS and "button:disabled" in CSS


def test_the_landmark_stage_and_its_tooltip_stay_dark():
    assert "background: var(--stage)" in rule(".stage")
    tip = rule(".tip")
    assert "var(--on-stage)" in tip and "rgba(5, 8, 15" in tip


def test_the_brand_mark_is_drawn_in_css_with_the_theme_colours():
    mark = rule(".brand-mark")
    assert "var(--accent)" in mark
    assert "var(--on-accent)" in rule(".brand-mark::after")
