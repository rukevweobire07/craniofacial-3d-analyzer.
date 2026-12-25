// Small helpers for building page elements safely.
// Text is always added as text (never as HTML), so nothing from the server
// or from a file name can inject markup into the page.

export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key === 'class') el.className = value;
    else if (key.startsWith('on') && typeof value === 'function') {
      el.addEventListener(key.slice(2).toLowerCase(), value);
    } else el.setAttribute(key, value === true ? '' : value);
  }
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === false) continue;
    el.append(typeof child === 'object' ? child : String(child));
  }
  return el;
}

export function getPath(object, path) {
  return path.reduce((node, key) => (node == null ? undefined : node[key]), object);
}

// The coloured dot is decoration, and the visible word alone ("Check", "OK")
// means little when read out of context. So the visible word is hidden from
// screen readers and replaced by a fuller phrase that only they hear.
function chip(key, visible, spoken) {
  return h('span', { class: `chip ${key}` },
    h('span', { 'aria-hidden': 'true' }, visible),
    h('span', { class: 'sr-only' }, spoken));
}

export function statusChip(key, labels) {
  const label = labels && labels[key] ? labels[key].label : key;
  return chip(key, label, `Status: ${label}`);
}

const QUALITY_TEXT = { ok: 'OK', warn: 'Check', info: 'Info' };
const QUALITY_SPOKEN = { ok: 'Check passed', warn: 'Check flagged', info: 'For information only' };

export function qualityChip(status) {
  const visible = QUALITY_TEXT[status] || status;
  return chip(status, visible, QUALITY_SPOKEN[status] || visible);
}

// "mm (estimated)" -> "mm", "% of total height" -> "%", "degrees" -> "°", "ratio" -> "".
export function shortUnit(unit) {
  if (unit.startsWith('mm')) return 'mm';
  if (unit.startsWith('%')) return '%';
  if (unit === 'degrees') return '°';
  return '';
}

export function valueText(value, unit) {
  if (value === null || value === undefined) return 'n/a';
  // Several numbers (the facial fifths): separate values, so they can wrap on a narrow screen.
  if (Array.isArray(value)) {
    const mark = unit === '%' || unit === '°';
    const parts = value.map((v) => (mark ? `${v}${unit}` : String(v)));
    return parts.join('\u00a0\u00b7 ') + (!mark && unit ? ` ${unit}` : '');
  }
  if (!unit) return String(value);
  return unit === '%' || unit === '°' ? `${value}${unit}` : `${value} ${unit}`;
}

// Grey placeholder cards shown while a result is on its way. They are hidden
// from screen readers (the status message and aria-busy say what is happening).
export function skeletonCards(count = 2) {
  return Array.from({ length: count }, () =>
    h('div', { class: 'card', 'aria-hidden': 'true' },
      h('div', { class: 'skeleton title' }),
      h('div', { class: 'skeleton line' }),
      h('div', { class: 'skeleton line' }),
      h('div', { class: 'skeleton line short' })));
}

export function emptyState(title, text, href, linkText) {
  return h('div', { class: 'card empty' },
    h('h2', {}, title),
    h('p', {}, text),
    href ? h('a', { class: 'btn', href }, linkText) : null);
}

export function notice(text, kind) {
  return h('div', { class: `notice ${kind || ''}`, role: kind === 'bad' ? 'alert' : null }, text);
}

export function download(filename, text, mime) {
  const url = URL.createObjectURL(new Blob([text], { type: mime }));
  const link = h('a', { href: url, download: filename });
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
