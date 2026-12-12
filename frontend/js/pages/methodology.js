import { h, statusChip } from '../ui.js';
import { getMethodology } from '../api.js';

export default async function render(root) {
  const m = await getMethodology();

  const list = (items) => h('ul', { class: 'bullets' }, items.map((t) => h('li', {}, t)));
  const versions = Object.entries(m.software).map(([name, version]) =>
    h('tr', {}, h('th', { scope: 'row' }, name), h('td', { class: 'num' }, version || 'not installed')));

  root.append(
    h('h1', {}, 'Settings and Methodology'),
    h('p', { class: 'lead' }, 'How the numbers are produced and what they do and do not mean. This page is generated from the server, so it always describes the code that is actually running.'),
    h('div', { class: 'grid cols-2' },
      h('div', { class: 'card' }, h('h2', {}, 'Coordinate conventions'), list(m.coordinate_conventions)),
      h('div', { class: 'card' }, h('h2', {}, 'Calibration assumptions'), list(m.calibration))),
    h('div', { class: 'grid cols-2', style: 'margin-top:18px' },
      h('div', { class: 'card' }, h('h2', {}, 'Image handling and privacy'), list(m.privacy)),
      h('div', { class: 'card' }, h('h2', {}, 'Limitations'), list(m.limitations))),
    h('div', { class: 'grid cols-2', style: 'margin-top:18px' },
      h('div', { class: 'card' },
        h('h2', {}, 'Software versions'),
        h('table', {}, versions)),
      h('div', { class: 'card' },
        h('h2', {}, 'Landmark model'),
        h('table', {},
          h('tr', {}, h('th', { scope: 'row' }, 'File'), h('td', { class: 'num' }, m.model.file)),
          h('tr', {}, h('th', { scope: 'row' }, 'Size'), h('td', { class: 'num' }, m.model.size_bytes ? `${(m.model.size_bytes / 1e6).toFixed(2)} MB` : 'not found'))),
        h('p', { class: 'muted', style: 'word-break:break-all;margin-bottom:0' }, 'SHA-256: ', h('span', { class: 'mono' }, m.model.sha256 || 'not found')))),
    h('div', { class: 'card', style: 'margin-top:18px' },
      h('h2', {}, 'Status labels'),
      h('ul', { class: 'plain' }, Object.entries(m.status_labels).map(([key, s]) =>
        h('li', {}, statusChip(key, m.status_labels), ' ', s.meaning)))));
}
