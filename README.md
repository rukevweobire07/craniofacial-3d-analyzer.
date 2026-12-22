# Craniofacial 3D Analyzer

A computer-vision project that finds facial landmarks in a photograph and calculates a small set of craniofacial measurements, with a multi-page web interface.

> **Research and educational use only.** This is not a medical device and is not clinically validated. Distances are estimates: the image is scaled by assuming a 63 mm distance between the pupils. Ratios and angles do not depend on that scale. The upper third is measured from the top of the face mesh, not the hairline, and is flagged unreliable.

## How it works
1. `backend/app/landmark_extractor.py` runs MediaPipe Face Landmarker (478 landmarks), removes head rotation using the face transformation matrix (`remove_head_rotation` in `geometry.py`; an unusable or mirrored matrix is ignored, not applied), centres on landmark 1 and scales by the pupil distance.
2. `backend/app/anthropometrics.py` calculates the measurements: the original set plus the experimental PSL set (facial fifths, face width-to-height ratio, jaw and chin, eye opening, left/right differences).
3. `backend/app/main.py` (FastAPI) serves the web app and `POST /analyze`. Reference data is served from `GET /api/definitions` and `GET /api/methodology`.
4. `frontend/` is plain HTML, CSS and JavaScript (no build step), with one file per page in `frontend/js/pages/`.

The app does not save uploaded photos and decodes them in memory. The web framework may hold an upload larger than 1 MB in a temporary file while it is received.

## Run it (Windows PowerShell, from the repo root, venv active)
```powershell
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app
```
Open http://127.0.0.1:8000. Run the tests with `python -m pytest`. If Windows blocks MediaPipe with `WinError 4551`, see [docs/TROUBLESHOOTING-WINDOWS.md](docs/TROUBLESHOOTING-WINDOWS.md).

## Pages
Dashboard, Face Analyzer, Landmark Studio, Measurements and Settings and Methodology work now. Reports exports JSON and CSV (PDF is planned). Comparison, Facial Intelligence Map and Looksmax Lab are planned. The Lab page still only lists which metrics are available and which are missing. A rating engine exists in `backend/app/looksmax.py` (entertainment only, tier names from Normie to Chad, no tier unless at least 4 metrics were calculated), but it is not connected to the app yet and its ranges are unsourced placeholders.

## Status
Mathematical tests check the code, not the science. No accuracy validation against reference measurements has been done yet.

## Known limitations
- Several PSL outputs are the same calculation under two names: `nasal_width` and `alar_base_width`, `chin_projection` and `lower_third_height`, and `midface_ratio` and `chin_projection_ratio`. Any rating built on them must count each calculation once.
- The face width-to-height ratio divides by the distance from the top of the face mesh to the base of the nose. The top of the mesh is not the hairline, so treat that ratio as unverified.
- Head-rotation removal is tested on synthetic points only. It has not been checked against real photos of the same face at known angles, and the sign convention of the yaw, pitch and roll values is unvalidated.
- The alar width and every landmark marked "needs verification" are still being checked against photos.
- The test suite checks the arithmetic on hand-made faces. It does not check accuracy on real photos. See `CHANGELOG.md` for the history of changes.
