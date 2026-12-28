import { h, getPath, notice, download, shortUnit } from '../ui.js';
import * as store from '../store.js';
import { getDefinitions, getMethodology } from '../api.js';

function csvCell(value) {
  const text = value === null || value === undefined ? '' : String(value);
  return `"${text.replace(/"/g, '""')}"`;
}

export default async function render(root) {
  const { analysis } = store.get();

  root.append(
    h('h1', {}, 'Reports'),
    h('p', { class: 'lead' }, 'Export the current analysis. Every export carries the analysis ID, units, calibration status and software versions, so a number can be traced back to how it was produced.'));

  if (!analysis) {
    root.append(h('div', { class: 'card empty' },
      h('h2', {}, 'Nothing to export yet'),
      h('p', {}, 'Analyze a photo first. Exports are built from the analysis in this tab.'),
      h('a', { class: 'btn', href: '#/analyzer' }, 'Go to Face Analyzer')));
    return;
  }

  const [defs, method] = await Promise.all([getDefinitions(), getMethodology()]);
  const stem = `craniofacial-analysis-${analysis.analysis_id.slice(0, 8)}`;

  const rows = defs.measurements.map((m) => ({
    id: m.id, name: m.name, category: m.category,
    value: getPath(analysis.measurements, m.value_path) ?? null,
    unit: m.unit, status: m.status, calibration: m.calibration,
  }));

  const includeMesh = h('input', { type: 'checkbox' });

  const exportJson = () => {
    const data = {
      export_format: 'craniofacial-analysis/1',
      analysis_id: analysis.analysis_id,
      analyzed_at: analysis.analyzed_at,
      disclaimer: analysis.notes,
      software: method.software,
      model: method.model,
      calibration_status: analysis.measurements.metadata.calibration_status,
      // How the scale was set and what it does not guarantee (null for an older analysis without it).
      calibration: analysis.calibration ?? null,
      image_size_px: analysis.image_size,
      head_pose_deg: analysis.head_pose_deg,
      quality_checks: analysis.quality,
      // The experimental index with its profile version and disclaimer (null for an older analysis without it).
      experimental_psl_index: analysis.psl ?? null,
      measurements: rows,
      landmarks_used: analysis.points,
    };
    if (includeMesh.checked) data.all_landmarks_px = analysis.all_landmarks;
    download(`${stem}.json`, JSON.stringify(data, null, 2), 'application/json');
  };

  const exportCsv = () => {
    const header = ['analysis_id', 'analyzed_at', 'measurement_id', 'name', 'category', 'value', 'unit', 'status', 'calibration'];
    const lines = rows.map((r) => [analysis.analysis_id, analysis.analyzed_at, r.id, r.name, r.category, r.value, r.unit, r.status, r.calibration]
      .map(csvCell).join(','));
    download(`${stem}.csv`, [header.map(csvCell).join(','), ...lines].join('\n') + '\n', 'text/csv');
  };

  root.append(
    h('div', { class: 'grid cols-2' },
      h('div', { class: 'card' },
        h('h2', {}, 'JSON'),
        h('p', { class: 'muted', style: 'margin-top:0' }, 'Full structured record of this analysis.'),
        h('label', { class: 'check' }, includeMesh, 'Include all 478 landmark positions (this is face geometry)'),
        h('div', { style: 'margin-top:12px' }, h('button', { type: 'button', onclick: exportJson }, 'Download JSON'))),
      h('div', { class: 'card' },
        h('h2', {}, 'CSV'),
        h('p', { class: 'muted', style: 'margin-top:0' }, 'One row per measurement, ready for a spreadsheet.'),
        h('div', { style: 'margin-top:12px' }, h('button', { type: 'button', onclick: exportCsv }, 'Download CSV')))),
    h('div', { style: 'margin-top:18px' },
      notice('PDF reports are planned. The photo itself is never included in an export.')));
}
