import { h, notice } from '../ui.js';
import * as store from '../store.js';
import { getMethodology } from '../api.js';
import { startFromFile } from '../session.js';

// Other pages that work. The Analyzer is reached through the photo chooser above.
const MORE = [
  ['studio', 'Landmark Studio', 'Inspect every landmark on the photo.'],
  ['measurements', 'Measurements', 'What each measurement means, its formula and how far to trust it.'],
  ['reports', 'Reports', 'Export JSON and CSV (partly built: PDF is planned).'],
  ['lab', 'Looksmax Lab', 'An experimental, entertainment-only index built from your last analysis.'],
  ['methodology', 'Settings and Methodology', 'Assumptions, software versions and the landmark model.'],
];
const NOT_BUILT = ['Facial Intelligence Map', 'Comparison'];

const STEPS = [
  ['Choose a front-facing photo.', 'It is analysed on this computer and not saved.'],
  ['Check the dots.', 'They should sit on the eyes, nose, mouth and jaw. If they do not, the numbers mean nothing.'],
  ['Read the results.', 'Start with the short summary. The label beside each number says how far to trust it.'],
];

export default async function render(root) {
  // Redrawn after a failed upload, because starting an upload clears the old analysis.
  const summarySlot = h('div', {});
  const grid = h('div', { class: 'start-grid' });
  const drawSummary = () => {
    const has = Boolean(store.get().analysis);
    summarySlot.replaceChildren(...(has ? [lastAnalysisCard(store.get())] : []));
    if (has) grid.classList.add('two'); else grid.classList.remove('two');
  };
  drawSummary();

  const serverSlot = h('div', {});
  const picker = photoPicker({ onFail: drawSummary });

  root.append(
    h('h1', {}, 'Start here'),
    h('p', { class: 'lead' }, 'Estimate face measurements from a photo. This is a research tool, so read the limits first.'),
    serverSlot,
    disclaimer(),
    grid,
    h('p', { class: 'more' }, 'Also: ',
      MORE.flatMap(([route, title, text], i) =>
        [i ? ' \u00b7 ' : '', h('a', { href: `#/${route}`, title: text }, title)]),
      `. Not built yet: ${NOT_BUILT.join(', ')}. An analysis is kept only in this browser tab.`));
  grid.append(
    h('section', { class: 'card first-steps', 'aria-label': 'What to do first' },
      h('h2', {}, 'What to do first'),
      picker.element,
      h('ol', { class: 'steps' }, STEPS.map(([title, text]) =>
        h('li', {}, h('strong', {}, title), ' ', h('span', { class: 'muted' }, text)))),
      h('p', { class: 'muted' }, 'Prefer the full page? ', h('a', { href: '#/analyzer' }, 'Open the Face Analyzer'), '.')),
    summarySlot);

  // The page is already on screen. The server check runs afterwards and only speaks up
  // if it fails, because then nothing can be analysed. Software versions and the model
  // file are on the Methodology page.
  getMethodology().catch((error) => {
    serverSlot.replaceChildren(notice(
      `${error.message} Photo upload is switched off. Start the server, then reload this page.`, 'bad'));
    picker.lock();
  });
}

// Shown first, before anything else on the page, so nobody meets a number
// before they meet its limits.
export function disclaimer() {
  return h('section', { class: 'card disclaimer', 'aria-label': 'Read this first' },
    h('h2', {}, 'Experimental research tool'),
    h('ul', { class: 'bullets' },
      h('li', {}, 'Not a medical device and not clinically validated.'),
      h('li', {}, 'Distances are estimates in millimetres and assume the pupils are 63 mm apart, so a different real distance shifts every distance. Ratios and angles are not affected.'),
      h('li', {}, 'Nothing has been checked against reference measurements, and some landmark positions are still being verified.'),
      h('li', {}, 'Your photo is analysed on this computer and the app does not save it.')));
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

  // Used when the server cannot be reached: choosing a photo could only fail.
  function lock() {
    input.setAttribute('disabled', '');
    zone.classList.add('disabled');
    status.textContent = 'Photo upload is off because the server cannot be reached.';
  }

  return { element: h('div', { class: 'picker' }, zone, status), lock };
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
