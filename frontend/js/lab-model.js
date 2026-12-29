// Turns the `psl` part of an analysis into what the Looksmax Lab page shows.
//
// No DOM and no network here: plain data in, plain data out, so every state
// can be tested without a browser. Nothing is calculated here. The index, the
// tiers and the reasons all come from the server's `psl` result; this file only
// decides which state to show and how to word a number.
//
// A score is shown only when the server says `scored` AND every number needed
// to draw it is a real number. Anything else becomes a state with no score, so
// a half-formed result can never show as 0, NaN or an old value.

const PROVENANCE_SHORT = {
  community_convention: 'Community convention',
  classical_canon: 'Classical canon',
  literature: 'Published study',
};

const CONFIDENCE_LABEL = { moderate: 'Moderate', low: 'Low', insufficient: 'Not available' };

const isIndex = (v) => typeof v === 'number' && Number.isFinite(v) && v >= 0 && v <= 100;
const round = (v, places) => {
  const f = 10 ** places;
  return Math.round(v * f) / f;
};

/** "5.5", "0.03", "12". Trailing zeros are dropped so 6.50 reads 6.5. */
function num(v, places = 2) {
  return String(round(v, places));
}

export function formatValue(value, unit) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return 'not available';
  if (unit === 'degrees') return `${num(value)}\u00b0`;
  if (unit === 'ratio') return num(value);
  if (unit === 'fraction of pupil distance') return `${num(value, 3)} of the pupil distance`;
  return `${num(value)} ${unit}`;
}

function edge(v, unit) {
  if (unit === 'degrees') return `${num(v)}\u00b0`;
  return num(v);
}

/** The target in words, from the published reference. */
export function targetText(reference, unit) {
  const [low, high] = reference.band;
  if (reference.direction === 'lower_is_better') return 'Target: no difference. Lower is better.';
  if (low === high) return `Target: ${edge(low, unit)}`;
  return `Target: ${edge(low, unit)} to ${edge(high, unit)}`;
}

export function falloffText(reference, unit) {
  const far = unit === 'degrees' ? `${num(reference.falloff)}\u00b0`
    : unit === 'fraction of pupil distance' ? `${num(reference.falloff, 3)} of the pupil distance`
      : num(reference.falloff);
  return `The index falls to 0 when the value is ${far} away from the target.`;
}

function metricView(m) {
  const provenance = m.reference && m.reference.provenance ? m.reference.provenance : {};
  return {
    id: m.id,
    label: m.label,
    state: m.state,                                   // scored, missing or ineligible
    valueText: m.state === 'scored' ? formatValue(m.value, m.unit) : 'not available',
    index: isIndex(m.index) ? m.index : null,
    indexText: isIndex(m.index) ? num(m.index, 1) : null,
    targetText: m.reference ? targetText(m.reference, m.unit) : '',
    falloffText: m.reference ? falloffText(m.reference, m.unit) : '',
    source: PROVENANCE_SHORT[provenance.target] || 'Unspecified',
    sourceNote: provenance.target_note || '',
    curveNote: provenance.curve === 'design_choice'
      ? 'How fast the index falls is a design choice of this profile, not a published figure.' : '',
    reason: m.reason || null,
  };
}

function base(analysis, kind) {
  return {
    kind,
    analysisId: analysis && analysis.analysis_id ? analysis.analysis_id : null,
    analyzedAt: analysis && analysis.analyzed_at ? analysis.analyzed_at : null,
  };
}

/**
 * @param analysis the stored analysis (or null)
 * @returns one of: none, old, unavailable, insufficient, scored
 */
export function labModel(analysis) {
  if (!analysis) return { kind: 'none', analysisId: null, analyzedAt: null };
  const psl = analysis.psl;
  if (!psl || typeof psl !== 'object') return base(analysis, 'old');

  const common = {
    ...base(analysis, 'unavailable'),
    disclaimer: typeof psl.disclaimer === 'string' ? psl.disclaimer : '',
    profile: psl.profile || null,
    reasons: Array.isArray(psl.insufficient_reasons) ? psl.insufficient_reasons : [],
  };

  if (psl.status === 'insufficient_data') {
    const metrics = Array.isArray(psl.metrics) ? psl.metrics.map(metricView) : [];
    return {
      ...common,
      kind: 'insufficient',
      coverage: psl.coverage || null,
      // The raw values are shown so the person can see what was and was not measured.
      metrics: metrics.map((m) => ({ ...m, index: null, indexText: null })),
      flagged: flaggedFrom(psl),
    };
  }

  const complete = psl.status === 'scored'
    && psl.overall && isIndex(psl.overall.index) && typeof psl.overall.tier === 'string'
    && Array.isArray(psl.categories) && Array.isArray(psl.metrics)
    && psl.categories.every((c) => c.index === null || isIndex(c.index));
  if (!complete) {
    return {
      ...common,
      reasons: common.reasons.length ? common.reasons
        : ['The experimental index could not be shown for this analysis.'],
    };
  }

  const metrics = psl.metrics.map(metricView);
  const confidence = psl.confidence || {};
  return {
    ...common,
    kind: 'scored',
    overall: { index: psl.overall.index, rounded: Math.round(psl.overall.index), tier: psl.overall.tier },
    confidence: {
      level: confidence.level || 'low',
      label: CONFIDENCE_LABEL[confidence.level] || 'Low',
      reasons: Array.isArray(confidence.reasons) ? confidence.reasons : [],
      warnings: confidence.quality_warnings || 0,
    },
    coverage: psl.coverage || null,
    categories: psl.categories.map((c) => ({
      id: c.id,
      label: c.label,
      index: c.index,
      indexText: c.index === null ? null : num(c.index, 1),
      used: c.metrics_used,
      total: c.metrics_total,
      metrics: metrics.filter((m) => psl.metrics.find((x) => x.id === m.id).category === c.id),
    })),
    flagged: flaggedFrom(psl),
    notScored: notScoredFrom(psl),
  };
}

function flaggedFrom(psl) {
  return (psl.measurements || []).filter((r) => r.role === 'flagged')
    .map((r) => ({ id: r.id, name: r.name, reason: r.reason }));
}

/** Excluded for a reason a reader should know (calibration constant, no valid target). */
function notScoredFrom(psl) {
  const worth = new Set(['calibration_constant', 'no_valid_target']);
  return (psl.measurements || []).filter((r) => r.role === 'excluded' && worth.has(r.code))
    .map((r) => ({ id: r.id, name: r.name, reason: r.reason }));
}
