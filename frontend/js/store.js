// The app's shared memory. It lives as long as the browser tab stays open
// and is not written anywhere, so a refresh starts from a clean slate.

const state = {
  analysis: null,     // the last result from /analyze
  photoUrl: null,     // browser address of the chosen photo
  photoFile: null,    // the chosen photo, kept so Analyze can be pressed again
  fileName: null,
  definitions: null,  // landmark and measurement definitions (cached)
  methodology: null,  // software versions and assumptions (cached)
  pslProfile: null,   // how the experimental index is worked out (cached)
};

export function get() {
  return state;
}

export function set(patch) {
  Object.assign(state, patch);
}
