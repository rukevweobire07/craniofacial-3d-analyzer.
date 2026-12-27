"""
Page-level styling in the light theme: no stray colours, the photo staying in
view beside long results, and chips that wrap cleanly inside table cells.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "frontend"
CSS = (ROOT / "css" / "app.css").read_text(encoding="utf-8")
ANALYZER = (ROOT / "js" / "pages" / "analyzer.js").read_text(encoding="utf-8")

# Colour literals allowed outside :root, each with its reason.
ALLOWED_LITERALS = {
    "rgba(246, 248, 246, 0.88)",  # translucent page colour behind the sticky header
    "rgba(5, 8, 15, 0.94)",       # dark tooltip over the dark stage
    "#233250",                     # that tooltip's border
    "rgba(0, 0, 0, 0.55)",        # scrim behind the mobile menu
}


def outside_root():
    return re.sub(r":root\s*\{.*?\n\}\n", "", CSS, count=1, flags=re.S)


def test_every_colour_outside_root_is_a_token_or_a_documented_exception():
    found = set(re.findall(r"#[0-9A-Fa-f]{3,8}\b|rgba?\([^)]*\)", outside_root()))
    assert found <= ALLOWED_LITERALS, sorted(found - ALLOWED_LITERALS)


def test_pages_set_no_inline_colours_except_the_group_legend_dots():
    pages = list((ROOT / "js" / "pages").glob("*.js")) + [ROOT / "js" / "ui.js"]
    for path in pages:
        for line in path.read_text(encoding="utf-8").splitlines():
            if "color" in line and "style" in line:
                assert "background:${" in line, f"{path.name}: {line.strip()}"


def test_the_photo_card_is_marked_so_it_can_stay_in_view():
    assert "card photo-col" in ANALYZER
    assert re.search(r"@media \(min-width: 981px\)\s*\{[^}]*\.photo-col\s*\{\s*position: sticky", CSS, re.S)


def test_the_sticky_photo_cannot_outgrow_the_window_or_be_stretched():
    m = re.search(r"\.photo-col \.stage canvas\s*\{([^}]*)\}", CSS)
    assert m and "max-height: max(240px, calc(100vh - 340px))" in m.group(1) and "object-fit: contain" in m.group(1)


def test_stacked_layouts_do_not_stick():
    # The sticky rule only exists inside the wide-screen media query.
    assert len(re.findall(r"\.photo-col\s*\{[^}]*position: sticky", CSS)) == 1
    before_query = CSS.split("@media (min-width: 981px)")[0]
    assert "position: sticky; top: 72px" not in before_query


def test_legend_dots_have_an_edge_so_pale_colours_show_on_white():
    assert re.search(r"\.dot\s*\{[^}]*border: 1px solid var\(--line-strong\)", CSS, re.S)


def test_status_chips_in_table_cells_wrap_as_rounded_boxes_not_ovals():
    assert re.search(r"td \.chip\s*\{[^}]*border-radius: 14px", CSS)


def test_landmark_studio_shows_the_photo_before_the_controls_when_stacked():
    studio = (ROOT / "js" / "pages" / "studio.js").read_text(encoding="utf-8")
    assert "stack studio-controls" in studio and "stack studio-main" in studio
    query = re.search(r"@media \(max-width: 980px\)\s*\{(.*?)\n\}", CSS, re.S).group(1)
    assert ".studio-main { display: contents; }" in query
    assert re.search(r"\.studio-main > \.stage\s*\{\s*order: -2", query)
    assert re.search(r"\.studio-controls\s*\{\s*order: -1", query)


def test_quality_chips_keep_their_height_when_the_label_wraps():
    assert re.search(r"\.quality li\s*\{[^}]*align-items: start", CSS)
