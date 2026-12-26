// Choosing and analysing a photo, shared by the Start page and the Analyzer so
// the rules (file types, size limit, what is remembered) live in one place.

import * as store from './store.js';
import { analyzePhoto } from './api.js';

export const MAX_BYTES = 10 * 1024 * 1024;
export const TYPES = ['image/jpeg', 'image/png'];

/** Returns a message for the person if the file cannot be used, otherwise null. */
export function checkPhoto(file) {
  if (!TYPES.includes(file.type)) return 'Please choose a JPEG or PNG photo.';
  if (file.size > MAX_BYTES) return 'That photo is larger than 10 MB.';
  return null;
}

/** Remembers the photo for this tab and forgets any earlier analysis. */
export function rememberPhoto(file) {
  const old = store.get().photoUrl;
  if (old) URL.revokeObjectURL(old);
  const url = URL.createObjectURL(file);
  store.set({ photoUrl: url, photoFile: file, fileName: file.name, analysis: null });
  return url;
}

export function loadImage(url) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('That file could not be shown as an image.'));
    img.src = url;
  });
}

/**
 * Sends the remembered photo to the server and stores the result. The size the
 * browser shows is kept with the analysis, so a size-mismatch warning can be
 * shown later without the image.
 */
export async function runAnalysis(img) {
  const analysis = await analyzePhoto(store.get().photoFile);
  analysis.browserSize = [img.naturalWidth, img.naturalHeight];
  analysis.sizeMismatch =
    analysis.image_size[0] !== analysis.browserSize[0] || analysis.image_size[1] !== analysis.browserSize[1];
  store.set({ analysis });
  return analysis;
}

/**
 * The whole path from a chosen file to a stored analysis.
 * Resolves to { ok: true } or { ok: false, message }; it never throws.
 */
export async function startFromFile(file) {
  const problem = checkPhoto(file);
  if (problem) return { ok: false, message: problem };
  const url = rememberPhoto(file);
  try {
    const img = await loadImage(url);
    await runAnalysis(img);
    return { ok: true };
  } catch (error) {
    return { ok: false, message: error.message };
  }
}
