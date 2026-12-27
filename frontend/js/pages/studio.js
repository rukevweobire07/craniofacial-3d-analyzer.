import { h, statusChip, emptyState } from '../ui.js';
import * as store from '../store.js';
import { getDefinitions } from '../api.js';
import { drawScene, findNearest, landmarkTipText, canvasLabel, defaultGroups, DEFAULT_OPTIONS, ALAR_CANDIDATES } from '../overlay.js';

export default async function render(root) {
  const defs = await getDefinitions();
  const { analysis, photoUrl } = store.get();

  root.append(
    h('h1', {}, 'Landmark Studio'),
    h('p', { class: 'lead' }, 'Inspect where each landmark falls on the photo. Wrong landmark positions are the most likely cause of wrong measurements.'));

  if (!analysis || !photoUrl) {
    root.append(emptyState('No analysis yet', 'Analyze a photo first, then come back to inspect its landmarks.', '#/analyzer', 'Go to Face Analyzer'));
    return;
  }

  const opts = { ...DEFAULT_OPTIONS, groups: defaultGroups(defs), candidates: {} };
  const img = new Image();
  const canvas = h('canvas', { role: 'img', 'aria-label': canvasLabel(analysis) });
  const stage = h('div', { class: 'stage scroll' }, canvas);
  const tip = h('div', { class: 'tip hidden' });

  const paint = () => drawScene(canvas, img, analysis, defs, opts);

  function toggle(label, get, set, extra) {
    const box = h('input', { type: 'checkbox' });
    box.checked = get();
    box.addEventListener('change', () => { set(box.checked); paint(); });
    return h('label', { class: 'check' }, box, extra || null, label);
  }

  const zoom = h('input', { type: 'range', min: '1', max: '4', step: '0.5', value: '1', 'aria-label': 'Zoom' });
  const zoomText = h('span', { class: 'muted' }, '1x');
  zoom.addEventListener('input', () => {
    canvas.style.width = `${Number(zoom.value) * 100}%`;
    zoomText.textContent = `${zoom.value}x`;
  });

  const highlight = h('select', { 'aria-label': 'Highlight one measurement' },
    h('option', { value: '' }, 'All measurements'),
    defs.measurements.filter((m) => m.lines.length).map((m) => h('option', { value: m.id }, m.name)));
  highlight.addEventListener('change', () => { opts.highlight = highlight.value; paint(); });

  const controls = h('div', { class: 'stack studio-controls' },
    h('div', { class: 'card' },
      h('h2', {}, 'Layers'),
      toggle('Photo', () => opts.showPhoto, (v) => { opts.showPhoto = v; }),
      toggle('Measurement landmarks', () => opts.showPoints, (v) => { opts.showPoints = v; }),
      toggle('Index numbers', () => opts.showLabels, (v) => { opts.showLabels = v; }),
      toggle('Measurement lines', () => opts.showLines, (v) => { opts.showLines = v; }),
      toggle('All 478 mesh points', () => opts.showMesh, (v) => { opts.showMesh = v; })),
    h('div', { class: 'card' },
      h('h2', {}, 'Groups'),
      Object.entries(defs.groups).map(([key, g]) =>
        toggle(g.label, () => opts.groups[key], (v) => { opts.groups[key] = v; },
          h('span', { class: 'dot', style: `background:${g.color}` })))),
    h('div', { class: 'card' },
      h('h2', {}, 'Alar candidates (diagnostic)'),
      h('p', { class: 'muted' }, 'Rings and lines only. These are not measurements. Zoom in and judge which pair sits on the outermost edge of each nostril wing.'),
      ALAR_CANDIDATES.map((pair) =>
        toggle(pair.label, () => Boolean(opts.candidates[pair.id]), (v) => { opts.candidates[pair.id] = v; },
          h('span', { class: 'dot', style: `background:${pair.color}` })))),
    h('div', { class: 'card' },
      h('h2', {}, 'Highlight'),
      highlight,
      h('h2', { style: 'margin-top:16px' }, 'Zoom'),
      h('div', { class: 'row' }, zoom, zoomText)));

  const table = h('div', { class: 'card' },
    h('h2', {}, 'Landmarks used by the measurements'),
    h('p', { class: 'muted' }, 'Hover over the photo to read the index number of the nearest landmark. Turn on the mesh points to inspect any of the 478.'),
    h('table', {},
      h('thead', {}, h('tr', {}, h('th', {}, 'Index'), h('th', {}, 'Landmark'), h('th', {}, 'Status'))),
      h('tbody', {}, defs.landmarks.map((l) =>
        h('tr', {},
          h('td', { class: 'mono' }, String(l.index)),
          h('td', {},
            h('span', { class: 'dot', style: `background:${defs.groups[l.group].color}` }), l.label,
            l.note ? h('div', { class: 'muted', style: 'font-size:12px' }, l.note) : null),
          h('td', {}, statusChip(l.status, defs.status_labels)))))));

  canvas.addEventListener('mousemove', (event) => {
    const near = findNearest(canvas, event, analysis, defs, opts);
    if (!near) return tip.classList.add('hidden');
    tip.textContent = landmarkTipText(near, defs);
    tip.style.left = `${event.clientX + 14}px`;
    tip.style.top = `${event.clientY + 14}px`;
    tip.classList.remove('hidden');
  });
  canvas.addEventListener('mouseleave', () => tip.classList.add('hidden'));

  root.append(
    h('div', { class: 'grid studio' }, controls,
      h('div', { class: 'stack studio-main' }, stage, table)),
    tip);

  img.onload = paint;
  img.src = photoUrl;
}
