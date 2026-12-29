import * as store from './store.js';

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    throw new Error('Could not reach the server. Is it still running?');
  }

  let body = null;
  try {
    body = await response.json();
  } catch (error) {
    body = null;
  }

  if (!response.ok) {
    const detail = body && typeof body.detail === 'string' ? body.detail : null;
    throw new Error(detail || `The server answered with error ${response.status}.`);
  }
  return body;
}

export async function getDefinitions() {
  const state = store.get();
  if (!state.definitions) store.set({ definitions: await request('/api/definitions') });
  return store.get().definitions;
}

export async function getMethodology() {
  const state = store.get();
  if (!state.methodology) store.set({ methodology: await request('/api/methodology') });
  return store.get().methodology;
}

export async function getPslProfile() {
  const state = store.get();
  if (!state.pslProfile) store.set({ pslProfile: await request('/api/psl/profile') });
  return store.get().pslProfile;
}

export function analyzePhoto(file) {
  const form = new FormData();
  form.append('file', file);
  return request('/analyze', { method: 'POST', body: form });
}
