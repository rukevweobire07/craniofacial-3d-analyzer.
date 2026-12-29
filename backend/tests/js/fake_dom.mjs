// A very small stand-in for the browser's document, just enough to build
// the page elements in frontend/js/ui.js without a browser. Test helper only.

class El {
  constructor(tag) {
    this.tag = tag;
    this.attrs = {};
    this.children = [];
    this.className = '';
  }
  setAttribute(key, value) { this.attrs[key] = String(value); }
  getAttribute(key) { return key in this.attrs ? this.attrs[key] : null; }
  addEventListener(type, handler) { (this.listeners ||= {})[type] = handler; }
  click() { if (this.listeners && this.listeners.click) this.listeners.click(); }
  remove() {}
  append(...kids) { this.children.push(...kids); }
  replaceChildren(...kids) { this.children = []; this.append(...kids); }
  get classList() {
    const el = this;
    const names = () => el.className.split(/\s+/).filter(Boolean);
    return {
      contains: (name) => names().includes(name),
      add: (name) => { if (!names().includes(name)) el.className = [...names(), name].join(' '); },
      remove: (name) => { el.className = names().filter((n) => n !== name).join(' '); },
    };
  }
}

export function installFakeDom() {
  globalThis.document = {
    createElement: (tag) => new El(tag),
    // Elements made here remember their namespace, so tests can tell real SVG from HTML.
    createElementNS: (ns, tag) => Object.assign(new El(tag), { ns }),
    body: new El('body'),
  };
}

export function findAll(el, predicate, found = []) {
  if (typeof el === 'string') return found;
  if (predicate(el)) found.push(el);
  el.children.forEach((child) => findAll(child, predicate, found));
  return found;
}

// Text a sighted person sees: everything except visually hidden text.
export function visibleText(el) {
  if (typeof el === 'string') return el;
  if (el.classList.contains('sr-only')) return '';
  return el.children.map(visibleText).join('');
}

// Text a screen reader announces: everything except aria-hidden parts.
export function spokenText(el) {
  if (typeof el === 'string') return el;
  if (el.getAttribute('aria-hidden') === 'true') return '';
  return el.children.map(spokenText).join('');
}
