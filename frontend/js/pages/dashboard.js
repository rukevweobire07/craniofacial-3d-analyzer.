import { h, notice } from '../ui.js';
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
  // Redrawn after a failed upload, because starting an upload clears the old analysis.
  const summarySlot = h('div', {});
  const drawSummary = () => summarySlot.replaceChildren(...(store.get().analysis ? [lastAnalysisCard(store.get())] : []));
  drawSummary();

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
      photoPicker({ onFail: drawSummary })));

  root.append(summarySlot);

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
export function photoPicker({ onFail } = {}) {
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
      if (onFail) onFail();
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


const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** "22 Dec 2026, 14:05 UTC" from an ISO time; the original text if it cannot be read. */
export function friendlyTime(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  const two = (n) => String(n).padStart(2, '0');
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}, ${two(d.getUTCHours())}:${two(d.getUTCMinutes())} UTC`;
}

/**
 * The photo-quality checks in a sentence. "For information" checks are not
 * problems, so they are not counted; a failed check is named, never hidden.
 */
export function qualitySentence(quality) {
  const checked = quality.filter((c) => c.status !== 'info');
  const flagged = checked.filter((c) => c.status === 'warn');
  if (!checked.length) return 'No photo checks were run.';
  if (!flagged.length) return `All ${checked.length} photo checks passed.`;
  return `${checked.length - flagged.length} of ${checked.length} photo checks passed. To look at: ` +
    `${flagged.map((c) => c.label.toLowerCase()).join('; ')}.`;
}

export function lastAnalysisCard({ analysis, fileName, photoUrl }) {
  const flagged = analysis.quality.some((c) => c.status === 'warn');
  return h('section', { class: 'card last-analysis', 'aria-label': 'Your last analysis' },
    h('h2', {}, 'Your last analysis'),
    h('div', { class: 'last-row' },
      photoUrl && h('img', { class: 'thumb', src: photoUrl, alt: `The photo you analysed${fileName ? `: ${fileName}` : ''}` }),
      h('div', {},
        h('p', { class: 'last-name' }, fileName || 'Your photo'),
        h('p', { class: 'muted' }, friendlyTime(analysis.analyzed_at)),
        h('p', { class: flagged ? 'quality-line flagged' : 'quality-line' }, qualitySentence(analysis.quality)))),
    h('div', { class: 'actions' },
      h('a', { class: 'btn', href: '#/analyzer' }, 'Open results'),
      h('a', { class: 'btn secondary', href: '#/studio' }, 'Landmark Studio'),
      h('a', { class: 'btn secondary', href: '#/reports' }, 'Export')),
    h('p', { class: 'muted' }, 'Kept only in this browser tab. A refresh clears it.'));
}
