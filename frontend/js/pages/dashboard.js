import { h, qualityChip, notice } from '../ui.js';
import * as store from '../store.js';
import { getMethodology } from '../api.js';

const PAGES = [
  ['analyzer', 'Face Analyzer', 'Upload a photo and get landmarks and measurements.', 'Available'],
  ['studio', 'Landmark Studio', 'Inspect every landmark on the photo.', 'Available'],
  ['measurements', 'Measurements', 'Definitions, formulas and calibration.', 'Available'],
  ['methodology', 'Settings and Methodology', 'Conventions, assumptions and software versions.', 'Available'],
  ['reports', 'Reports', 'Export JSON and CSV. PDF is planned.', 'Partial'],
  ['map', 'Facial Intelligence Map', 'Interactive regions and measurements.', 'Planned'],
  ['comparison', 'Comparison', 'Compare saved sessions.', 'Planned'],
  ['lab', 'Looksmax Lab', 'Separate entertainment mode.', 'Planned'],
];

export default async function render(root) {
  const { analysis, fileName } = store.get();

  root.append(
    h('h1', {}, 'Dashboard'),
    h('p', { class: 'lead' }, 'Research tool for estimating craniofacial measurements from a photo.'),
    disclaimer());

  const system = h('div', { class: 'card' }, h('h2', {}, 'System status'));
  try {
    const m = await getMethodology();
    system.append(
      h('p', { style: 'margin-top:0' }, h('span', { class: 'chip ok' }, 'Server running')),
      h('table', {},
        row('Landmark model', m.model.file),
        row('Model fingerprint', m.model.sha256 ? m.model.sha256.slice(0, 16) : 'not found'),
        row('MediaPipe', m.software.mediapipe || 'not found'),
        row('Python', m.software.python)));
  } catch (error) {
    system.append(h('p', {}, h('span', { class: 'chip bad' }, 'Server not reachable')),
      h('p', { class: 'muted' }, error.message));
  }

  const session = h('div', { class: 'card' }, h('h2', {}, 'Current session'));
  if (analysis) {
    const counts = { ok: 0, warn: 0, info: 0 };
    analysis.quality.forEach((c) => { counts[c.status] += 1; });
    session.append(
      h('table', {},
        row('Photo', fileName || 'unnamed'),
        row('Analyzed at', analysis.analyzed_at.replace('T', ' ').replace('+00:00', ' UTC')),
        row('Analysis ID', analysis.analysis_id.slice(0, 12))),
      h('p', {}, 'Quality checks: ',
        h('span', {}, `${counts.ok} `, qualityChip('ok'), '  '),
        h('span', {}, `${counts.warn} `, qualityChip('warn'), '  '),
        h('span', {}, `${counts.info} `, qualityChip('info'))),
      h('a', { class: 'btn', href: '#/analyzer' }, 'Open results'));
  } else {
    session.append(
      h('p', { class: 'muted', style: 'margin-top:0' }, 'No photo has been analyzed in this tab yet.'),
      h('a', { class: 'btn', href: '#/analyzer' }, 'Analyze a photo'));
  }

  root.append(
    h('div', { class: 'grid cols-2' }, system, session),
    notice('Saved sessions are not built yet. An analysis lives only in this browser tab and is gone after a refresh. Recent sessions, Comparison and PDF reports depend on saving, so they come after it.'),
    h('div', { class: 'grid cols-3' }, PAGES.map(([route, title, text, state]) =>
      h('a', { class: 'card', href: `#/${route}` },
        h('strong', {}, title, h('span', { class: 'tag' }, state)),
        h('span', { class: 'muted' }, text)))));
}

// Shown first, before anything else on the page, so nobody meets a number
// before they meet its limits.
export function disclaimer() {
  return h('section', { class: 'card disclaimer', 'aria-label': 'Read this first' },
    h('h2', {}, 'Experimental research tool'),
    h('ul', { class: 'bullets' },
      h('li', {}, 'Not a medical device and not clinically validated.'),
      h('li', {}, 'Distances are estimates in millimetres. They assume the distance between the pupils is 63 mm, so a different real pupil distance shifts every distance. Ratios and angles are not affected by that assumption.'),
      h('li', {}, 'No measurement has been checked against reference measurements, and some landmark positions are still being verified.'),
      h('li', {}, 'The app analyses your photo on this computer and does not save it.')));
}

function row(label, value) {
  return h('tr', {}, h('th', { scope: 'row' }, label), h('td', { class: 'num' }, String(value)));
}
