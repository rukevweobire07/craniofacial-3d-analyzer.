# Craniofacial 3D Analyzer

A computer-vision project that finds facial landmarks in a photograph and calculates a small set of craniofacial measurements, with a multi-page web interface.

> **Research and educational use only.** This is not a medical device and is not clinically validated. Distances are estimates: the image is scaled by assuming a 63 mm distance between the pupils. Ratios and angles do not depend on that scale. The upper third is measured from the top of the face mesh, not the hairline, and is flagged unreliable.

## How it works
1. `backend/app/landmark_extractor.py` runs MediaPipe Face Landmarker (478 landmarks), removes head rotation using the face transformation matrix, centres on landmark 1 and scales by the pupil distance.
2. `backend/app/anthropometrics.py` calculates the measurements.
3. `backend/app/main.py` (FastAPI) serves the web app and `POST /analyze`. Reference data is served from `GET /api/definitions` and `GET /api/methodology`.
4. `frontend/` is plain HTML, CSS and JavaScript (no build step), with one file per page in `frontend/js/pages/`.

The app does not save uploaded photos and decodes them in memory. The web framework may hold an upload larger than 1 MB in a temporary file while it is received.

## Run it (Windows PowerShell, from the repo root, venv active)
```powershell
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app
```
Open http://127.0.0.1:8000. Run the tests with `python -m pytest`.

## Pages
Dashboard, Face Analyzer, Landmark Studio, Measurements and Settings and Methodology work now. Reports exports JSON and CSV (PDF is planned). Comparison, Facial Intelligence Map and Looksmax Lab are planned; the Lab shows which metrics are available and which are missing, with no scores yet.

## Status
Mathematical tests check the code, not the science. No accuracy validation against reference measurements has been done yet.
