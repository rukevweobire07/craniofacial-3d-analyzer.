import { h, getPath, statusChip, qualityChip, valueText, shortUnit, notice, skeletonCards } from '../ui.js';
import * as store from '../store.js';
import { analyzePhoto, getDefinitions } from '../api.js';
import { drawScene, canvasLabel } from '../overlay.js';
import { summaryGroups, plainName } from '../plain.js';

const MAX_BYTES = 10 * 1024 * 1024;
const TYPES = ['image/jpeg', 'image/png'];

export default async function render(root) {
  const defs = await getDefinitions();
  let img = null;

  const fileInput = h('input', { type: 'file', accept: 'image/jpeg,image/png', 'aria-label': 'Choose a face photo' });
  const goBtn = h('button', { type: 'button', disabled: true }, 'Analyze');
  const progress = h('div', { class: 'progress hidden', 'aria-hidden': 'true' });
  const status = h('p', { class: 'status', role: 'status', 'aria-live': 'polite' });
  const canvas = h('canvas', { role: 'img', 'aria-label': canvasLabel(store.get().analysis) });
  const stage = h('div', { class: 'stage hidden' }, canvas);
  const legend = h('div', { class: 'legend hidden' },
    Object.values(defs.groups).map((g) =>
      h('span', {}, h('span', { class: 'dot', style: `background:${g.color}` }), g.label)));
  const results = h('div', { class: 'stack' });

  function say(text, isError) {
    status.textContent = text;
    status.className = isError ? 'status error' : 'status';
  }

  function paint() {
    if (!img) return;
    canvas.setAttribute('aria-label', canvasLabel(store.get().analysis));
    drawScene(canvas, img, store.get().analysis, defs, {});
  }

  function loadPhoto(url) {
    img = new Image();
    img.onload = () => {
      stage.classList.remove('hidden');
      paint();
      goBtn.disabled = false;
    };
    img.onerror = () => {
      img = null;
      goBtn.disabled = true;
      say('That file could not be shown as an image.', true);
    };
    img.src = url;
  }

  function showResults() {
    const { analysis } = store.get();
    results.replaceChildren();
    if (!analysis) {
      results.append(h('div', { class: 'card' },
        h('h2', {}, 'Results'),
        h('p', { class: 'muted' }, 'Choose a photo and press Analyze. Quality checks and measurements appear here.')));
      return;
    }

    legend.classList.remove('hidden');
    const warnings = analysis.quality.filter((c) => c.status === 'warn').length;

    if (analysis.sizeMismatch) {
      const [bw, bh] = analysis.browserSize || [];
      const browserText = bw ? `${bw} x ${bh} px` : 'a different size';
      results.append(notice(
        `The server read this photo at ${analysis.image_size[0]} x ${analysis.image_size[1]} px, but the browser shows it at ` +
        `${browserText}. This usually means a rotation flag. The dots may be misplaced, so do not trust the numbers.`,
        'bad'));
    }

    results.append(
      h('div', { class: 'card' },
        h('h2', {}, 'Photo quality'),
        h('p', { class: 'muted' }, warnings
          ? `${warnings} check${warnings === 1 ? '' : 's'} flagged. Flagged checks do not stop the analysis, but they make the numbers less trustworthy.`
          : 'No check flagged. These are heuristics, not a guarantee.'),
        h('ul', { class: 'plain quality' }, analysis.quality.map((c) =>
          h('li', {},
            h('span', {}, c.label, ': ', h('strong', {}, valueText(c.value, c.unit))),
            qualityChip(c.status),
            h('span', { class: 'note' }, c.note))))),

      measurementsCard(defs, analysis),

      h('div', { class: 'card' },
        h('h2', {}, 'Read this first'),
        h('ul', { class: 'bullets muted' }, analysis.notes.map((n) => h('li', {}, n)))));
  }

  fileInput.addEventListener('change', () => {
    const file = fileInput.files[0];
    if (!file) return;
    if (!TYPES.includes(file.type)) return say('Please choose a JPEG or PNG photo.', true);
    if (file.size > MAX_BYTES) return say('That photo is larger than 10 MB.', true);

    const old = store.get().photoUrl;
    if (old) URL.revokeObjectURL(old);
    const url = URL.createObjectURL(file);
    store.set({ photoUrl: url, photoFile: file, fileName: file.name, analysis: null });
    goBtn.disabled = true;
    say('Photo loaded. Press Analyze.');
    showResults();
    loadPhoto(url);
  });

  goBtn.addEventListener('click', async () => {
    const { photoFile } = store.get();
    if (!photoFile || !img) return;
    goBtn.disabled = true;
    progress.classList.remove('hidden');
    say('Uploading and analysing...');
    results.setAttribute('aria-busy', 'true');
    results.replaceChildren(...skeletonCards());
    try {
      const analysis = await analyzePhoto(photoFile);
      // Kept on the analysis, so the warning can be shown later without the image.
      analysis.browserSize = [img.naturalWidth, img.naturalHeight];
      analysis.sizeMismatch =
        analysis.image_size[0] !== analysis.browserSize[0] || analysis.image_size[1] !== analysis.browserSize[1];
      store.set({ analysis });
      paint();
      showResults();
      say('Done. Check that the dots sit on the right facial features before trusting the numbers.');
    } catch (error) {
      showResults();
      say(error.message, true);
    } finally {
      results.removeAttribute('aria-busy');
      progress.classList.add('hidden');
      goBtn.disabled = false;
    }
  });

  root.append(
    h('h1', {}, 'Face Analyzer'),
    h('p', { class: 'lead' }, 'Upload a front-facing photo. The app analyses it on this computer and does not save it. A photo over 1 MB may be held in a temporary file by the web framework while it uploads.'),
    h('div', { class: 'grid split' },
      h('section', { class: 'card', 'aria-label': 'Photo' },
        h('h2', {}, 'Photo'),
        h('div', { class: 'row' }, fileInput, goBtn),
        progress, status, stage, legend),
      h('section', { 'aria-label': 'Results' }, results)));

  const { photoUrl, analysis } = store.get();
  showResults();
  if (photoUrl) {
    say(analysis ? 'Showing your last analysis.' : 'Photo loaded. Press Analyze.');
    loadPhoto(photoUrl);
  }
}

function valueCell(value, m) {
  return h('td', { class: Array.isArray(value) ? 'num multi' : 'num' }, valueText(value, shortUnit(m.unit)));
}

// The full list: every measurement, technical names, grouped by category.
function summaryRows(defs, analysis) {
  const rows = [];
  let category = null;
  for (const m of defs.measurements) {
    if (m.category !== category) {
      category = m.category;
      rows.push(h('tr', { class: 'table-title' }, h('th', { colspan: 3 }, category)));
    }
    const value = getPath(analysis.measurements, m.value_path);
    rows.push(h('tr', {},
      h('th', { scope: 'row' }, m.name),
      valueCell(value, m),
      h('td', {}, statusChip(m.status, defs.status_labels))));
  }
  return rows;
}

// The short view: each measurement once, under a plain heading, with its warning chip.
function measurementsCard(defs, analysis) {
  const valueOf = (m) => getPath(analysis.measurements, m.value_path);
  const { groups, left_out } = summaryGroups(defs, valueOf);
  return h('div', { class: 'card' },
    h('h2', {}, 'Measurements'),
    h('p', { class: 'muted' },
      'Rough estimates from one photo, not medical results. The label beside each number says how far to trust it.'),
    groups.map((g) => h('section', { class: 'mgroup', 'aria-label': g.title },
      h('h3', {}, g.title),
      h('p', { class: 'muted' }, g.blurb),
      h('div', { class: 'scroll-x' },
        h('table', {}, g.items.map((m) => h('tr', {},
          h('th', { scope: 'row' }, plainName(m)),
          valueCell(valueOf(m), m),
          h('td', {}, statusChip(m.status, defs.status_labels)))))))),
    h('details', { class: 'all-measurements' },
      h('summary', {}, `Show all ${defs.measurements.length} measurements with their technical names`),
      h('p', { class: 'muted' },
        `This list includes the ${left_out} that are repeats, old names or have no value in this photo.`),
      h('div', { class: 'scroll-x' }, h('table', {}, summaryRows(defs, analysis)))),
    h('p', { class: 'muted' }, 'Definitions, formulas and landmark details are on the ',
      h('a', { href: '#/measurements' }, 'Measurements page'), '.'));
}
