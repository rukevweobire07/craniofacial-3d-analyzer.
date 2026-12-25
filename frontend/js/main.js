// The router: shows the page that matches the address after "#/".

import { h } from './ui.js';

const ROUTES = {
  dashboard: { title: 'Start here', load: () => import('./pages/dashboard.js') },
  analyzer: { title: 'Face Analyzer', load: () => import('./pages/analyzer.js') },
  studio: { title: 'Landmark Studio', load: () => import('./pages/studio.js') },
  measurements: { title: 'Measurements', load: () => import('./pages/measurements.js') },
  map: { title: 'Facial Intelligence Map', load: () => import('./pages/map.js') },
  comparison: { title: 'Comparison', load: () => import('./pages/comparison.js') },
  reports: { title: 'Reports', load: () => import('./pages/reports.js') },
  lab: { title: 'Looksmax Lab', load: () => import('./pages/lab.js') },
  methodology: { title: 'Settings and Methodology', load: () => import('./pages/methodology.js') },
};

const view = document.getElementById('view');
let visit = 0; // lets a slow page notice that the user has already moved on

function currentRoute() {
  const name = location.hash.replace(/^#\/?/, '');
  return ROUTES[name] ? name : 'dashboard';
}

function markNav(name) {
  for (const link of document.querySelectorAll('#nav a')) {
    if (link.dataset.route === name) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
}

function closeMenu() {
  document.body.classList.remove('nav-open');
  document.getElementById('menu-btn').setAttribute('aria-expanded', 'false');
}

async function show() {
  const name = currentRoute();
  const route = ROUTES[name];
  const thisVisit = ++visit;

  markNav(name);
  closeMenu();
  document.title = `${route.title} | Craniofacial 3D Analyzer`;

  const page = h('div', { class: 'page' });
  try {
    const module = await route.load();
    await module.default(page);
  } catch (error) {
    page.replaceChildren(
      h('h1', {}, route.title),
      h('div', { class: 'notice bad', role: 'alert' },
        `This page could not be shown: ${error.message}`));
  }

  if (thisVisit !== visit) return;
  view.replaceChildren(page);
  view.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

document.getElementById('menu-btn').addEventListener('click', () => {
  const open = document.body.classList.toggle('nav-open');
  document.getElementById('menu-btn').setAttribute('aria-expanded', String(open));
});
document.getElementById('scrim').addEventListener('click', closeMenu);
window.addEventListener('hashchange', show);
show();
