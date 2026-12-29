import { h, notice, emptyState } from '../ui.js';
import * as store from '../store.js';
import { getPslProfile } from '../api.js';
import { labModel } from '../lab-model.js';
import { scoreRing } from '../score-ring.js';

// The Looksmax Lab shows the experimental index the server already calculated
// for the current analysis. Nothing is calculated here and no second detection
// runs. The page is drawn from the analysis in the store at the moment it opens,
// so a newly chosen photo (which clears the store) can never show an old score.

const reducedMotion = () => {
  try {
    return typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch {
    return false;
  }
};

// Browsers print `null` and arrays as text, so only real elements are appended.
const put = (root, ...items) => root.append(...items.flat(Infinity).filter(Boolean));

function metricDetails(m) {
  const rows = [
    ['Your value', m.valueText],
    ['Metric index', m.indexText === null ? 'not scored' : `${m.indexText} out of 100`],
    ['Target', m.targetText.replace(/^Target: /, '')],
    ['How it scores', m.falloffText],
    ['Where the target comes from', `${m.source}. ${m.sourceNote}`.trim()],
  ];
  if (m.curveNote) rows.push(['The curve', m.curveNote]);
  if (m.reason) rows.push(['Why not scored', m.reason]);
  return h('dl', {}, rows.flatMap(([k, v]) => [h('dt', {}, k), h('dd', {}, v)]));
}

function categoryCard(c) {
  const known = c.index !== null;
  return h('details', { class: 'mcard lab-cat' },
    h('summary', {},
      h('span', {}, c.label),
      h('span', { class: 'value' }, known ? `${c.indexText} / 100` : 'not scored'),
      h('span', { class: 'muted' }, `${c.used} of ${c.total} ${c.total === 1 ? 'metric' : 'metrics'}`)),
    h('div', { class: 'body' },
      known ? h('div', { class: 'bar', 'aria-hidden': 'true' },
        h('span', { style: `width:${Math.min(100, Math.max(0, c.index))}%` })) : null,
      c.metrics.map((m) => h('section', { class: 'lab-metric' },
        h('h3', {}, m.label, ' ', h('span', { class: 'muted' }, `(${m.state})`)),
        metricDetails(m)))));
}

function reasonList(reasons) {
  return h('ul', { class: 'plain' }, reasons.map((r) => h('li', {}, r)));
}

// Long lists stay closed until asked for, so the score and categories stay on top.
function listCard(title, intro, items) {
  if (!items.length) return null;
  return h('details', { class: 'card lab-list' },
    h('summary', {}, `${title} (${items.length})`),
    h('p', { class: 'muted' }, intro),
    h('ul', { class: 'plain' }, items.map((x) => h('li', {}, h('strong', {}, x.name), ': ', x.reason))));
}

function scoredView(m) {
  const ring = scoreRing(m.overall, { reducedMotion: reducedMotion() });
  return [
    h('section', { class: 'card lab-hero', 'aria-label': 'Experimental index' },
      ring,
      h('div', { class: 'lab-hero-text' },
        h('h2', {}, `Tier: ${m.overall.tier}`),
        h('p', { class: 'muted' }, m.disclaimer),
        h('p', {}, h('strong', {}, `Confidence in the measurements: ${m.confidence.label}`),
          ' This is separate from the score and never changes it.'),
        m.confidence.reasons.length ? reasonList(m.confidence.reasons) : null,
        m.coverage ? h('p', { class: 'muted' },
          `Built from ${m.coverage.metrics_used} metrics in ${m.coverage.categories_used} categories.`) : null)),
    h('h2', { style: 'margin:26px 0 12px;font-size:17px' }, 'Categories'),
    m.categories.map(categoryCard),
    listCard('Measured, but not in the score',
      'These are flagged as needing verification or unreliable, so they do not influence the index.', m.flagged),
    listCard('Left out on purpose',
      'These cannot be scored in a meaningful way.', m.notScored),
  ];
}

function insufficientView(m) {
  return [
    h('section', { class: 'card', 'aria-label': 'Not enough data' },
      h('h2', {}, 'Not enough data for an index'),
      h('p', {}, 'No score or tier is shown, because making one from too little would be a guess.'),
      reasonList(m.reasons)),
    m.metrics.length ? h('section', { class: 'card', style: 'margin-top:18px' },
      h('h2', {}, 'What was measured'),
      m.metrics.map((x) => h('section', { class: 'lab-metric' }, h('h3', {}, x.label), metricDetails(x)))) : null,
    listCard('Measured, but not in the score', 'Flagged measurements never influence the index.', m.flagged),
  ];
}

/** "How this score works", from the same profile the server scores with. */
export function methodPanel(profile) {
  const eligible = profile.eligibility || [];
  const left = eligible.filter((r) => r.role !== 'scored');
  return h('details', { class: 'mcard lab-method' },
    h('summary', {}, h('span', {}, 'How this score works'),
      h('span', { class: 'muted' }, `Profile ${profile.id} ${profile.version}`)),
    h('div', { class: 'body' },
      h('p', { style: 'margin:0' }, profile.disclaimer),
      h('h3', {}, 'Steps'),
      h('ol', { class: 'steps' }, profile.method.map((step) => h('li', {}, step))),
      h('h3', {}, 'When there is no score'),
      h('p', {}, `At least ${profile.gates.min_metrics} metrics in ${profile.gates.min_categories} categories are needed, and the photo check for landmarks inside the frame must pass.`),
      h('h3', {}, 'Tiers'),
      h('p', {}, `${profile.tiers.names.join(', ')}. These are six equal slices of 0 to 100, chosen for display. They are not percentiles and not population data.`),
      h('h3', {}, 'Where targets come from'),
      h('dl', {}, Object.values(profile.provenance_labels).map((label) => {
        const [name, ...rest] = label.split('. ');
        return [h('dt', {}, name), h('dd', {}, rest.join('. '))];
      }).flat()),
      h('details', { class: 'lab-list' },
        h('summary', {}, `All measurements not in the score (${left.length} of ${eligible.length})`),
        h('ul', { class: 'plain' }, left.map((r) => h('li', {}, h('strong', {}, r.name), ': ', r.reason))))));
}

async function methodSlot() {
  try {
    return methodPanel(await getPslProfile());
  } catch {
    // The score above does not depend on this panel, so a failure only hides it.
    return h('p', { class: 'muted' }, 'The method description could not be loaded. The server may have stopped.');
  }
}

export default async function render(root) {
  const model = labModel(store.get().analysis);
  put(root,
    h('h1', {}, 'Looksmax Lab'),
    h('p', { class: 'lead' }, 'An experimental, entertainment-only index built from the measurements of your last analysis.'));

  if (model.kind === 'none') {
    put(root, emptyState('No analysis yet',
      'Analyze a photo first. The Lab reuses that analysis and does not look at the photo again.',
      '#/analyzer', 'Analyze a photo'));
  } else if (model.kind === 'old') {
    put(root, notice('This analysis was made before the experimental index existed. Analyze the photo again to see it.', 'warn'));
  } else if (model.kind === 'unavailable') {
    put(root, notice('The experimental index could not be shown for this analysis.', 'warn'), reasonList(model.reasons));
  } else if (model.kind === 'insufficient') {
    put(root, insufficientView(model));
  } else {
    put(root, scoredView(model));
  }
  put(root, h('div', { style: 'margin-top:26px' }, await methodSlot()));
}
