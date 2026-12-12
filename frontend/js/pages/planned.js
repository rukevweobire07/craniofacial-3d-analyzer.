// Shared layout for pages that are not built yet. They say plainly what is
// missing, and they show no numbers, so nothing looks real that is not.
import { h, notice } from '../ui.js';

export function plannedPage(root, { title, lead, will, needs, note }) {
  const list = (items) => h('ul', { class: 'bullets' }, items.map((t) => h('li', {}, t)));
  root.append(
    h('h1', {}, title),
    h('p', { class: 'lead' }, lead),
    h('p', {}, h('span', { class: 'chip needs_verification' }, 'Planned, not built yet')),
    h('div', { class: 'grid cols-2' },
      h('div', { class: 'card' }, h('h2', {}, 'What it will do'), list(will)),
      h('div', { class: 'card' }, h('h2', {}, 'What it needs first'), list(needs))),
    note ? h('div', { style: 'margin-top:18px' }, notice(note)) : null);
}
