"""
The animated score ring, run in Node with a fake clock and fake frame loop so
every moment of the animation can be checked. Skipped without Node.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "js"
FAKE_DOM = Path(__file__).resolve().parent / "js" / "fake_dom.mjs"

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const { installFakeDom, findAll, visibleText, spokenText } = await import(domUrl);
installFakeDom();
const ring = await import(`${jsRoot}/score-ring.js`);
const overall = { index: 58.3, rounded: 58, tier: 'HTN' };

function drive(opts, times) {
  let clock = 0, queued = null, requests = 0, cancels = 0;
  const el = ring.scoreRing(overall, {
    ...opts, now: () => clock,
    requestFrame: (fn) => { requests++; queued = fn; return requests; },
    cancelFrame: () => { cancels++; queued = null; },
  });
  const arcOf = () => findAll(el, (n) => n.getAttribute('class') === 'ring-arc')[0];
  const snap = () => ({
    visible: visibleText(el), spoken: spokenText(el), label: el.getAttribute('aria-label'),
    offset: Number(arcOf().getAttribute('stroke-dashoffset')),
  });
  const out = { first: snap(), requestsAtStart: requests, frames: [] };
  for (const t of times) { clock = t; if (queued) { const f = queued; queued = null; f(); } out.frames.push({ t, ...snap() }); }
  out.requests = requests; out.pending = queued !== null;
  out.cancelled = (() => { el.cancel(); return { ...snap(), cancels, pending: queued !== null }; })();
  out.svgHidden = findAll(el, (n) => n.tag === 'svg').map((n) => n.getAttribute('aria-hidden'));
  out.ns = findAll(el, (n) => n.tag === 'svg' || n.tag === 'circle').map((n) => [n.tag, n.ns]);
  return out;
}
const out = {
  normal: drive({}, [0, 100, 300, 550, 1000, 1100, 1500]),
  reduced: drive({ reducedMotion: true }, [0, 500]),
  full: ring.CIRCUMFERENCE,
  offsets: [0, 58.3, 100, 150, -5].map((v) => ring.dashOffset(v)),
  values: [-10, 0, 1, 550, 1100, 5000].map((t) => ring.valueAt(58.3, t)),
};
console.log(JSON.stringify(out));
"""


@pytest.fixture(scope="module")
def out():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM.as_uri(), FRONTEND.as_uri()],
        capture_output=True, encoding="utf-8", timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


LABEL = "Experimental index 58 out of 100, tier HTN. Entertainment only, not a percentile."


def test_it_starts_at_zero_with_an_empty_ring(out):
    first = out["normal"]["first"]
    assert first["visible"].startswith("0")
    assert first["offset"] == pytest.approx(out["full"], abs=0.01)  # nothing drawn yet


def test_the_number_counts_up_without_ever_overshooting(out):
    shown = [int(f["visible"].replace("of 100", "")) for f in out["normal"]["frames"]]
    assert shown == sorted(shown) and shown[0] == 0
    assert max(shown) == 58 and shown[-1] == 58  # ends exactly on the real result
    assert all(0 <= s <= 58 for s in shown)
    offsets = [f["offset"] for f in out["normal"]["frames"]]
    assert offsets == sorted(offsets, reverse=True)


def test_it_ends_on_the_exact_result_and_stops_asking_for_frames(out):
    last = out["normal"]["frames"][-1]
    assert last["visible"] == "58of 100"
    assert last["offset"] == pytest.approx(out["offsets"][1], abs=0.01)
    assert out["normal"]["pending"] is False


def test_the_text_alternative_is_final_from_the_first_frame_and_digits_are_hidden(out):
    for snap in [out["normal"]["first"], *out["normal"]["frames"]]:
        assert snap["label"] == LABEL
        assert snap["spoken"] == ""  # animated digits and "of 100" are aria-hidden


def test_reduced_motion_draws_the_final_state_with_no_animation(out):
    r = out["reduced"]
    assert r["requestsAtStart"] == 0 and r["requests"] == 0
    assert r["first"]["visible"] == "58of 100"
    assert r["first"]["offset"] == pytest.approx(out["offsets"][1], abs=0.01)


def test_cancel_jumps_to_the_final_state_and_stops_the_loop(out):
    c = out["normal"]["cancelled"]
    assert c["visible"] == "58of 100" and c["pending"] is False


def test_geometry_and_clamping(out):
    full, o = out["full"], out["offsets"]
    assert o[0] == pytest.approx(full) and o[2] == pytest.approx(0, abs=1e-9)
    assert o[1] == pytest.approx(full * (1 - 0.583))
    assert o[3] == pytest.approx(0, abs=1e-9) and o[4] == pytest.approx(full)
    v = out["values"]
    assert v[0] == 0 and v[1] == 0 and 0 < v[2] < 58.3 and v[3] < 58.3 and v[4] == 58.3 and v[5] == 58.3


def test_the_ring_is_real_svg_not_html_lookalikes(out):
    ns = {tag: n for tag, n in out["normal"]["ns"]}
    assert ns == {"svg": "http://www.w3.org/2000/svg", "circle": "http://www.w3.org/2000/svg"}


def test_the_ring_module_has_no_way_to_make_up_a_number():
    src = (FRONTEND / "score-ring.js").read_text(encoding="utf-8")
    assert "Math.random" not in src and "fetch(" not in src


def test_the_drawing_is_hidden_from_screen_readers_and_the_wrapper_is_one_image(out):
    assert out["normal"]["svgHidden"] == ["true"]
