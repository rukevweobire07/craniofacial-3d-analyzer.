# Craniofacial 3D Analyzer

A computer-vision project that finds 478 facial landmarks in a single photograph, removes head rotation, and calculates a documented set of craniofacial measurements. A multi-page web app shows the landmarks, the measurements and an experimental, entertainment-only index.

> **Research and educational use only.** This is not a medical device and is not clinically validated. **No accuracy validation against reference measurements has been done.** The test suite checks the code, not the science. Distances are estimates: the image is scaled by assuming a 63 mm distance between the pupils. Ratios and angles do not depend on that scale.

**Status: parked at v0.1.** The core pipeline, the web app and the experimental Looksmax Lab work. The planned pages (Facial Intelligence Map, Comparison, PDF reports) and the validation study are not built.

## What it does, and what it does not
- **Does:** detect one face in a JPEG or PNG, take MediaPipe's 478 landmarks, undo head rotation using MediaPipe's face transformation matrix, scale by the pupil distance, and calculate 36 documented measurements (distances, ratios, angles, left/right differences), each with a definition, formula, status and note.
- **Does:** check photo quality (face in frame, head turn, brightness, sharpness, size) and show warnings next to the results.
- **Does not:** reconstruct a 3D model of the head. The "3D" is MediaPipe's per-landmark depth estimate from one 2D photo, shown on a 2D canvas. Depth from a single photo is approximate.
- **Does not:** store photos. Uploads are decoded in memory. The web framework may hold an upload larger than 1 MB in a temporary file while it is received.
- **Does not:** infer race, sex or age, or recommend any procedure.

## How it works
1. `backend/app/landmark_extractor.py` runs MediaPipe Face Landmarker, removes head rotation (`remove_head_rotation` in `geometry.py`; an unusable or mirrored matrix is ignored, not applied), centres on landmark 1 and scales by the pupil distance. The detector is created once at server start-up.
2. `backend/app/anthropometrics.py` calculates the measurements. Missing values are `None`, never zero. `backend/app/definitions.py` is the single source of truth for what each one means.
3. `backend/app/quality.py` checks the photo.
4. `backend/app/psl.py` turns eligible measurements into the experimental index (see below).
5. `backend/app/main.py` (FastAPI) serves the app and the API.
6. `frontend/` is plain HTML, CSS and JavaScript modules with no build step and no dependencies, one file per page in `frontend/js/pages/`.

## Pages
| Page | State |
|---|---|
| Start here, Face Analyzer, Landmark Studio, Measurements, Settings and Methodology | Built |
| Looksmax Lab (experimental index) | Built, entertainment only |
| Reports | JSON and CSV export built, PDF planned |
| Facial Intelligence Map, Comparison | Planned, not built |

## The experimental index (Looksmax Lab)
A score from 0 to 100 and one of six display tiers (Normie to Chad), shown only as entertainment: it is not a percentile and says nothing about a person's worth.
- It reuses the analysis already made. No second detection runs and nothing is stored.
- Only four measurements qualify: mean canthal tilt, canthal tilt symmetry, eye level symmetry and the mid-to-lower third ratio. Measurements flagged as needing verification or unreliable, duplicates, and the calibration constant are listed but never scored.
- No score is produced with fewer than 4 metrics or 3 categories, or when the face is not fully in frame. The page then says why.
- Confidence in the measurements is reported separately and never changes the score.
- Every target is labelled as a community convention or a classical canon, and every curve as a design choice. No target is presented as a study result.
- Method, formulas and limits: [PSL_AUDIT_AND_METHODOLOGY.md](PSL_AUDIT_AND_METHODOLOGY.md). The same description is served live at `GET /api/psl/profile`.

## Run it
Windows PowerShell, from the repo root:
```powershell
python -m venv backend\venv
backend\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app
```
Open http://127.0.0.1:8000. If Windows blocks MediaPipe with `WinError 4551`, see [docs/TROUBLESHOOTING-WINDOWS.md](docs/TROUBLESHOOTING-WINDOWS.md). The model file `backend/models/face_landmarker.task` is Google's MediaPipe Face Landmarker model and is kept in the repository so the app runs offline; check its licence before redistributing it.

## API
| Endpoint | Returns |
|---|---|
| `POST /analyze` (multipart `file`, JPEG or PNG, at most 10 MB) | `analysis_id`, `analyzed_at`, `measurements` (distances, proportions, angles_deg, symmetry, metadata), `points`, `all_landmarks`, `image_size`, `ipd_pixels`, `calibration`, `head_pose_deg`, `quality`, `psl`, `notes` |
| `GET /api/definitions` | Every measurement and landmark definition |
| `GET /api/methodology` | Software versions and assumptions |
| `GET /api/psl/profile` | The scoring profile: metrics, targets, provenance, method steps and the eligibility of all 36 measurements |

Errors are plain JSON: 400 unreadable image, 413 too large, 415 wrong type, 422 no usable face.

## Tests
```powershell
python -m pytest -q
```
About 700 tests in `backend/tests/`. The API tests use a stub detector, so they need no photo. The tests of the frontend run the real JavaScript modules in Node (Node 22 was used) against a small fake DOM. **They skip silently if Node is not installed**, so install Node to run the full suite. Property tests use fixed seeds, so they are reproducible.

**Last verified: 2026-12-30.** 725 passed on Linux with Python 3.13 and Node 22, including under a non-UTF-8 locale. On the author's Windows machine 710 passed on 2026-12-29, one commit earlier. `CHANGELOG.md` records every change.

## Known limitations
The full account, with the scale-error arithmetic and the validation study that has not been done, is in [docs/LIMITATIONS-AND-VALIDATION.md](docs/LIMITATIONS-AND-VALIDATION.md).

- **No validation.** Nothing has been compared with ground-truth measurements. The planned study (error against reference measurements, repeatability across photos, agreement analysis) has not been done.
- **One photo, one face, frontal pose.** Head-rotation removal is tested on synthetic points only, and the sign convention of yaw, pitch and roll is unvalidated against real photos at known angles.
- **Scale is assumed.** Every distance in millimetres rests on a 63 mm pupil distance, which varies between people. The pupil distance itself always reads 63 mm for that reason.
- **The top of the face mesh is not the hairline.** The upper third and the width-to-height ratio built on it are flagged unreliable.
- **Duplicate names.** Several outputs are one calculation under two names (`nasal_width` and `alar_base_width`, `chin_projection` and `lower_third_height`, `midface_ratio` and `chin_projection_ratio`); the index counts each once.
- **The five "facial fifths" segments are not the classical fifths** and do not sum to the pupil distance, so they are shown for reference only.
- **The index uses four approximate measurements,** with design-choice curves. It is a demonstration of transparent scoring, not a rating of anyone.
- **Looksmax engine:** `backend/app/looksmax.py` is deprecated and unused; `psl.py` replaced it.

## Repository map
`backend/app/` engine and API · `backend/tests/` tests (and `js/` fake DOM) · `backend/models/` landmark model · `frontend/` app · `docs/` troubleshooting, limitations and validation plan · `CHANGELOG.md` history · `PSL_AUDIT_AND_METHODOLOGY.md` index method
