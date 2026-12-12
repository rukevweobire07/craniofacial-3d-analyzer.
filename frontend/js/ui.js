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

export function statusChip(key, labels) {
  const label = labels && labels[key] ? labels[key].label : key;
  return h('span', { class: `chip ${key}` }, label);
}

const QUALITY_TEXT = { ok: 'OK', warn: 'Check', info: 'Info' };

export function qualityChip(status) {
  return h('span', { class: `chip ${status}` }, QUALITY_TEXT[status] || status);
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
  if (!unit) return String(value);
  return unit === '%' || unit === '°' ? `${value}${unit}` : `${value} ${unit}`;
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
