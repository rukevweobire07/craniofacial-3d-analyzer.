// The Looksmax Lab score ring: an SVG circle that fills while the number counts
// up from zero to the real result.
//
// It only ever receives a finished, valid index (the Lab view-model hands over
// `overall` for the `scored` state and nothing else), so there is no path that
// animates a made-up number. The animation is decoration:
//  - the text alternative holds the FINAL value from the first frame, and the
//    animated digits are hidden from screen readers, so nothing is announced
//    for every frame;
//  - with reduced motion the final state is drawn at once, with no frames.

const SVG_NS = 'http://www.w3.org/2000/svg';
export const RADIUS = 52;
export const CIRCUMFERENCE = 2 * Math.PI * RADIUS;
export const DURATION_MS = 1100;

/** Stroke offset that leaves `index` percent of the circle drawn. */
export function dashOffset(index) {
  const clamped = Math.min(100, Math.max(0, index));
  return CIRCUMFERENCE * (1 - clamped / 100);
}

const easeOut = (t) => 1 - (1 - t) ** 3;

/** Index shown `elapsed` ms into the animation. Starts at 0, ends exactly at target. */
export function valueAt(target, elapsed, duration = DURATION_MS) {
  if (!(elapsed > 0)) return 0;
  if (elapsed >= duration) return target;
  return target * easeOut(elapsed / duration);
}

function svgEl(tag, attrs) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
  return el;
}

export function ringLabel(overall) {
  return `Experimental index ${overall.rounded} out of 100, tier ${overall.tier}. Entertainment only, not a percentile.`;
}

/**
 * @param overall {index, rounded, tier} from the view-model's scored state
 * @param opts.reducedMotion draw the final state at once
 * @param opts.requestFrame / opts.cancelFrame / opts.now injectable for tests
 * @returns an element with a `cancel()` method that stops the animation
 */
export function scoreRing(overall, opts = {}) {
  const reduced = Boolean(opts.reducedMotion);
  const request = opts.requestFrame || ((fn) => requestAnimationFrame(fn));
  const cancelFrame = opts.cancelFrame || ((id) => cancelAnimationFrame(id));
  const now = opts.now || (() => performance.now());

  const arc = svgEl('circle', {
    class: 'ring-arc', cx: 70, cy: 70, r: RADIUS, fill: 'none', 'stroke-width': 12,
    'stroke-linecap': 'round', transform: 'rotate(-90 70 70)',
    'stroke-dasharray': CIRCUMFERENCE.toFixed(3),
    'stroke-dashoffset': (reduced ? dashOffset(overall.index) : CIRCUMFERENCE).toFixed(3),
  });
  const svg = svgEl('svg', { viewBox: '0 0 140 140', 'aria-hidden': 'true', focusable: 'false', class: 'ring-svg' });
  svg.append(svgEl('circle', { class: 'ring-track', cx: 70, cy: 70, r: RADIUS, fill: 'none', 'stroke-width': 12 }), arc);

  const digits = document.createElement('span');
  digits.className = 'ring-number';
  digits.setAttribute('aria-hidden', 'true');
  digits.append(String(reduced ? overall.rounded : 0));

  const box = document.createElement('div');
  box.className = 'ring';
  box.setAttribute('role', 'img');
  box.setAttribute('aria-label', ringLabel(overall));
  const centre = document.createElement('div');
  centre.className = 'ring-centre';
  const small = document.createElement('span');
  small.className = 'ring-small';
  small.setAttribute('aria-hidden', 'true');
  small.append('of 100');
  centre.append(digits, small);
  box.append(svg, centre);

  let frame = null;
  let start = null;
  const draw = (value) => {
    arc.setAttribute('stroke-dashoffset', dashOffset(value).toFixed(3));
    digits.replaceChildren(String(Math.round(value)));
  };
  // The end state always shows the exact rounded result the view-model gave.
  const settle = () => {
    arc.setAttribute('stroke-dashoffset', dashOffset(overall.index).toFixed(3));
    digits.replaceChildren(String(overall.rounded));
  };
  const step = () => {
    const t = now();
    if (start === null) start = t;
    const elapsed = t - start;
    if (elapsed >= DURATION_MS) {
      frame = null;
      settle();
      return;
    }
    draw(valueAt(overall.index, elapsed));
    frame = request(step);
  };
  box.cancel = () => {
    if (frame !== null) cancelFrame(frame);
    frame = null;
    settle();
  };
  if (!reduced) frame = request(step);
  return box;
}
