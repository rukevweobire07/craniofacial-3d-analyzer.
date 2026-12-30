// Plain-language grouping for the Analyzer summary.
//
// Display text only. Measurement ids, API paths and exports keep their technical
// names; this file never changes what is measured or stored.

export const SUMMARY_GROUPS = [
  { title: 'Height of the face',
    blurb: 'How the face divides from hairline to chin.',
    categories: ['Facial thirds'] },
  { title: 'Width of the face',
    blurb: 'Distances across the face, from eye to eye and cheek to cheek.',
    categories: ['PSL: Facial Fifths', 'PSL: FWHR'] },
  { title: 'Eyes',
    blurb: 'Eye spacing, tilt and how open the eyes are.',
    categories: ['Periocular', 'PSL: Orbital'] },
  { title: 'Nose',
    blurb: 'Nose width compared with the eyes.',
    categories: ['Nasal'] },
  { title: 'Jaw and lower face',
    blurb: 'Jaw width and angle, and the lower face compared with the middle.',
    categories: ['PSL: Jaw & Chin', 'PSL: Midface'] },
  { title: 'Left and right balance',
    blurb: 'How far the two sides of the face differ. A difference is not a flaw: every face has some.',
    categories: ['PSL: Symmetry'] },
];

const OTHER = { title: 'Other', blurb: 'Measurements that do not fit the groups above.', categories: [] };

// Names that read as jargon. The audited names (for example the "Lower-to-middle
// facial height ratio") are deliberately left as they are.
export const PLAIN_NAMES = {
  interpupillary_width: 'Distance between the pupils (scale reference)',
  intercanthal_width: 'Distance between the inner eye corners',
  outer_intercanthal_width: 'Distance between the outer eye corners',
  bizygomatic_width: 'Cheekbone width',
  fifths: 'Face width in five parts',
  fifths_pct: 'Face width in five parts (% of pupil distance)',
  fwh_ratio: 'Face width to height ratio (experimental)',
  alar_base_width: 'Nose width at the base',
  intercanthal_to_alar_ratio: 'Eye spacing compared with nose width',
  right_canthal_tilt: 'Right eye tilt',
  left_canthal_tilt: 'Left eye tilt',
  mean_palpebral_fissure_ratio: 'Eye opening, height to width (average)',
  right_palpebral_fissure_ratio: 'Eye opening, height to width (right)',
  left_palpebral_fissure_ratio: 'Eye opening, height to width (left)',
};

// The same number is stored twice under two ids. The summary shows it once, in
// the group where it is easiest to find. The full list still has both.
export const SHOWN_UNDER = { canthal_tilt_diff: 'symmetry_canthal_tilt_diff' };

export function plainName(m) {
  return PLAIN_NAMES[m.id] || m.name;
}

/**
 * Splits the measurements into the plain groups for the summary.
 * Returns { groups, left_out }: each measurement appears at most once, only
 * measurements that have a value are listed, and left_out counts the rest
 * (aliases, repeats and measurements with no value). Nothing is dropped from
 * the full list.
 */
export function summaryGroups(defs, valueOf) {
  const byCategory = new Map();
  for (const g of SUMMARY_GROUPS) for (const c of g.categories) byCategory.set(c, g);

  const groups = new Map();
  let leftOut = 0;
  for (const m of defs.measurements) {
    const value = valueOf(m);
    const empty = value === null || value === undefined;
    if (m.duplicate_of || SHOWN_UNDER[m.id] || empty) { leftOut += 1; continue; }
    const g = byCategory.get(m.category) || OTHER;
    if (!groups.has(g)) groups.set(g, []);
    groups.get(g).push(m);
  }
  const ordered = [...SUMMARY_GROUPS, OTHER]
    .filter((g) => groups.has(g))
    .map((g) => ({ title: g.title, blurb: g.blurb, items: groups.get(g) }));
  return { groups: ordered, left_out: leftOut };
}
