import { h, notice } from '../ui.js';

// This table describes what could be built. No score or tier is calculated
// anywhere in the app, and none will be until each metric is defined,
// its landmarks are checked and its formula is tested.
const METRICS = [
  ['Canthal tilt', 'Calculated', 'Already measured in the scientific engine.'],
  ['Eye separation ratio', 'Can be calculated', 'Uses landmarks that are already in use.'],
  ['Mouth-to-nose ratio', 'Can be calculated', 'Needs mouth corner landmarks plus the alar width.'],
  ['Midface ratio', 'Can be calculated', 'Needs a chosen definition and a mouth landmark.'],
  ['Palpebral fissure proportions', 'Can be calculated', 'Eyes must be open. Landmark indices to check.'],
  ['Chin-to-philtrum ratio', 'Can be calculated', 'Lip and chin landmark indices to check.'],
  ['Facial width-to-height ratio', 'Approximate', 'Face-edge points are sensitive to head pose and hair.'],
  ['Jaw-to-cheekbone width ratio', 'Approximate', 'Jaw points are often hidden or hard to place.'],
  ['Facial thirds', 'Partly missing', 'The upper third needs a real hairline point.'],
  ['Jaw frontal angle', 'Approximate', 'A frontal photo only gives an apparent angle.'],
];

export default async function render(root) {
  root.append(
    h('h1', {}, 'Looksmax Lab'),
    h('p', { class: 'lead' }, 'A separate, optional entertainment mode inspired by online rating communities. It is not part of the scientific measurements.'),
    h('p', {}, h('span', { class: 'chip needs_verification' }, 'Planned, not built yet')),
    notice('Entertainment only. Community ranges are not scientific or medical standards, and no score says anything about a person\'s worth. The Lab will never infer race or gender, never recommend surgery, and will show missing metrics as missing, not as poor results.'),
    h('div', { class: 'card', style: 'margin-top:18px' },
      h('h2', {}, 'Planning table: which metrics can be built'),
      h('p', { class: 'muted', style: 'margin-top:0' }, 'This lists what is possible. No metric is calculated or scored here yet.'),
      h('table', {},
        h('thead', {}, h('tr', {}, h('th', {}, 'Metric'), h('th', {}, 'Status'), h('th', {}, 'Note'))),
        h('tbody', {}, METRICS.map(([name, status, note]) =>
          h('tr', {}, h('th', { scope: 'row' }, name), h('td', {}, status), h('td', { class: 'muted' }, note)))))));
}
