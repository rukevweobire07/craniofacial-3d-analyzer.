import { h, qualityChip, notice } from '../ui.js';
import * as store from '../store.js';
import { getMethodology } from '../api.js';
import { startFromFile } from '../session.js';

// Pages that exist, in the order a new user needs them.
const AVAILABLE = [
  ['analyzer', 'Face Analyzer', 'Upload a photo and get landmarks and measurements.'],
  ['studio', 'Landmark Studio', 'Inspect every landmark on the photo.'],
  ['measurements', 'Measurements', 'What each measurement means, its formula and how far to trust it.'],
  ['reports', 'Reports', 'Export JSON and CSV (partly built: PDF is planned).'],
  ['methodology', 'Settings and Methodology', 'Assumptions, software versions and the landmark model.'],
];
const NOT_BUILT = ['Facial Intelligence Map', 'Comparison', 'Looksmax Lab'];

const STEPS = [
  ['Choose a front-facing photo.', 'JPEG or PNG, up to 10 MB. It is analysed on this computer and not saved.'],
  ['Check the dots.', 'They should sit on the eyes, nose, mouth and jaw. If they do not, the numbers mean nothing.'],
  ['Read the results.', 'Start with the short summary. The label beside each number says how far to trust it.'],
];

export default async function render(root) {
  const { analysis, fileName } = store.get();

  // Software versions and the model file are on the Methodology page. Here we only
  // speak up if the server cannot be reached, because nothing else will work then.
  let serverError = null;
  try {
    await getMethodology();
  } catch (error) {
    serverError = error;
  }

  root.append(
    h('h1', {}, 'Start here'),
    h('p', { class: 'lead' }, 'Estimate face measurements from a photo. This is a research tool, so read the limits first.'),
    ...(serverError ? [notice(serverError.message, 'bad')] : []),
    disclaimer(),
    h('section', { class: 'card first-steps', 'aria-label': 'What to do first' },
      h('h2', {}, 'What to do first'),
      h('ol', { class: 'steps' }, STEPS.map(([title, text]) =>
        h('li', {}, h('strong', {}, title), ' ', h('span', { class: 'muted' }, text)))),
      photoPicker(),
      analysis && h('a', { class: 'btn secondary', href: '#/analyzer' }, 'Open your results')));

  if (analysis) {
    const counts = { ok: 0, warn: 0, info: 0 };
    analysis.quality.forEach((c) => { counts[c.status] += 1; });
    root.append(h('section', { class: 'card', 'aria-label': 'Current session' },
      h('h2', {}, 'Your last analysis in this tab'),
      h('table', {},
        row('Photo', fileName || 'unnamed'),
        row('Analyzed at', analysis.analyzed_at.replace('T', ' ').replace('+00:00', ' UTC')),
        row('Analysis ID', analysis.analysis_id.slice(0, 12))),
      h('p', {}, 'Quality checks: ',
        h('span', {}, `${counts.ok} `, qualityChip('ok'), '  '),
        h('span', {}, `${counts.warn} `, qualityChip('warn'), '  '),
        h('span', {}, `${counts.info} `, qualityChip('info'))),
      h('p', { class: 'muted' }, 'Results live only in this browser tab and are gone after a refresh.')));
  }

  root.append(h('section', { class: 'card', 'aria-label': 'Other pages' },
    h('h2', {}, 'Other pages'),
    h('ul', { class: 'plain pages' }, AVAILABLE.map(([route, title, text]) =>
      h('li', {}, h('a', { href: `#/${route}` }, title), h('span', { class: 'muted' }, text)))),
    h('p', { class: 'muted' },
      `Not built yet: ${NOT_BUILT.join(', ')}. They need saved sessions, which do not exist yet, so ` +
      'an analysis is kept only in this browser tab.')));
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

// Choose (or drop) a photo here and the analysis starts at once; the results open on the Analyzer.
export function photoPicker() {
  const status = h('p', { class: 'status', role: 'status', 'aria-live': 'polite' });
  const input = h('input', { type: 'file', accept: 'image/jpeg,image/png', class: 'sr-only', 'aria-label': 'Choose a face photo' });
  const zone = h('label', { class: 'dropzone' },
    input,
    h('strong', {}, 'Choose a photo'),
    h('span', { class: 'muted' }, 'or drop it here. JPEG or PNG, up to 10 MB.'));

  async function go(file) {
    zone.classList.add('busy');
    status.className = 'status';
    status.textContent = 'Uploading and analysing...';
    const result = await startFromFile(file);
    zone.classList.remove('busy');
    if (result.ok) {
      location.hash = '#/analyzer';
    } else {
      status.className = 'status error';
      status.textContent = result.message;
    }
  }

  input.addEventListener('change', () => { if (input.files[0]) go(input.files[0]); });
  zone.addEventListener('dragover', (event) => { event.preventDefault(); zone.classList.add('over'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('over'));
  zone.addEventListener('drop', (event) => {
    event.preventDefault();
    zone.classList.remove('over');
    const file = event.dataTransfer && event.dataTransfer.files[0];
    if (file) go(file);
  });
  return h('div', { class: 'picker' }, zone, status);
}

function row(label, value) {
  return h('tr', {}, h('th', { scope: 'row' }, label), h('td', { class: 'num' }, String(value)));
}
