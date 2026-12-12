import { h, getPath, statusChip, valueText, shortUnit, notice } from '../ui.js';
import * as store from '../store.js';
import { getDefinitions } from '../api.js';

export default async function render(root) {
  const defs = await getDefinitions();
  const { analysis } = store.get();
  const byName = Object.fromEntries(defs.landmarks.map((l) => [l.name, l]));

  root.append(
    h('h1', {}, 'Measurements'),
    h('p', { class: 'lead' }, 'Every measurement with its definition, landmarks, formula and calibration. Open a row to see how it is calculated.'));

  root.append(analysis
    ? notice(`Showing values from your last analysis (${analysis.analyzed_at.replace('T', ' ').replace('+00:00', ' UTC')}).`)
    : h('div', { class: 'notice' }, 'No photo analyzed yet, so values show a dash. ',
        h('a', { href: '#/analyzer' }, 'Analyze a photo'), ' to fill them in.'));

  root.append(h('div', { class: 'card', style: 'margin-bottom:18px' },
    h('h2', {}, 'What the status labels mean'),
    h('ul', { class: 'plain' }, Object.entries(defs.status_labels).map(([key, s]) =>
      h('li', {}, statusChip(key, defs.status_labels), ' ', s.meaning)))));

  const categories = [...new Set(defs.measurements.map((m) => m.category))];
  for (const category of categories) {
    root.append(h('h2', { style: 'margin:26px 0 12px;font-size:17px' }, category));
    for (const m of defs.measurements.filter((x) => x.category === category)) {
      const raw = analysis ? getPath(analysis.measurements, m.value_path) : undefined;
      const shown = analysis ? valueText(raw, shortUnit(m.unit)) : '—';

      root.append(h('details', { class: 'mcard' },
        h('summary', {},
          h('span', {}, m.name),
          h('span', { class: 'value' }, shown),
          statusChip(m.status, defs.status_labels)),
        h('div', { class: 'body' },
          h('p', { style: 'margin:0' }, m.definition),
          m.note ? h('p', { class: 'muted' }, m.note) : null,
          h('dl', {},
            h('dt', {}, 'Landmarks'),
            h('dd', {}, h('ul', { class: 'plain' }, m.landmarks.map((name) => {
              const l = byName[name];
              return h('li', {}, h('span', { class: 'mono' }, `#${l.index}`), ' ', l.label, ' ',
                statusChip(l.status, defs.status_labels));
            }))),
            h('dt', {}, 'Formula'), h('dd', {}, h('span', { class: 'formula mono' }, m.formula)),
            h('dt', {}, 'Method'), h('dd', {}, m.method),
            h('dt', {}, 'Unit'), h('dd', {}, m.unit),
            h('dt', {}, 'Calibration'), h('dd', {}, m.calibration)))));
    }
  }
}
