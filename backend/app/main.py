"""
Web server for the Craniofacial 3D Analyzer.

Run from the repository root (the folder that contains backend/ and frontend/):

    python -m uvicorn backend.app.main:app

then open http://127.0.0.1:8000 in a browser.

Privacy: the app never saves an uploaded photo and decodes it in memory.
However, the web framework (Starlette) writes uploads larger than 1 MB to a
temporary file while they are received. Its clean-up is not verified here.
The server listens on this computer only (127.0.0.1) unless you change that.
"""

import hashlib
import platform
import threading
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from functools import lru_cache
from importlib import metadata
from pathlib import Path

import cv2
import numpy as np
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app import definitions
from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics
from backend.app.landmark_extractor import (
    DEFAULT_MODEL_PATH,
    CraniofacialLandmarkExtractor,
)
from backend.app.quality import build_quality_checks

FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_TYPES = {"image/jpeg", "image/png"}

NOTES = [
    "Experimental research output. Not a medical device and not clinically validated.",
    "Distances are estimated millimetres: the image is scaled so the distance "
    "between the pupils is assumed to be 63 mm. Real pupil distance varies, so "
    "absolute distances can be off. Ratios and angles are not affected by this scale.",
    "The upper third is measured from the top of the face mesh, not the real "
    "hairline, so treat it as unreliable.",
]

_extractor = None
_extractor_lock = threading.Lock()  # one detector, so one photo at a time


def get_extractor():
    """Create the MediaPipe detector once and reuse it for every request."""
    global _extractor
    with _extractor_lock:
        if _extractor is None:
            _extractor = CraniofacialLandmarkExtractor()
        return _extractor


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_extractor()  # load the model at start-up, not on the first upload
    yield


app = FastAPI(title="Craniofacial 3D Analyzer", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


def _package_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


@lru_cache(maxsize=1)
def _model_info():
    path = Path(DEFAULT_MODEL_PATH)
    if not path.is_file():
        return {"file": path.name, "sha256": None, "size_bytes": None}
    data = path.read_bytes()
    return {
        "file": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "size_bytes": len(data),
    }


@app.get("/api/definitions")
def get_definitions():
    """What every landmark and measurement means (see definitions.py)."""
    return {
        "measurements": definitions.MEASUREMENTS,
        "landmarks": definitions.landmark_table(),
        "groups": definitions.GROUPS,
        "status_labels": definitions.STATUS_LABELS,
    }


@app.get("/api/methodology")
def get_methodology():
    """Software versions, model file and the written assumptions."""
    return {
        "software": {
            "python": platform.python_version(),
            "mediapipe": _package_version("mediapipe"),
            "numpy": np.__version__,
            "opencv": cv2.__version__,
            "fastapi": _package_version("fastapi"),
            "uvicorn": _package_version("uvicorn"),
        },
        "model": _model_info(),
        "coordinate_conventions": definitions.COORDINATE_CONVENTIONS,
        "calibration": definitions.CALIBRATION_NOTES,
        "calibration_model": definitions.calibration_metadata(),
        "privacy": definitions.PRIVACY_NOTES,
        "limitations": definitions.LIMITATIONS,
        "status_labels": definitions.STATUS_LABELS,
    }


@app.post("/analyze")
def analyze(
    file: UploadFile = File(...),
    extractor=Depends(get_extractor),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Please upload a JPEG or PNG image.")

    data = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image is larger than 10 MB.")

    try:
        bgr = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:  # raised, not None, for empty files and too many pixels
        bgr = None
    if bgr is None:
        raise HTTPException(400, "The file could not be read as an image.")

    try:
        with _extractor_lock:
            extracted = extractor.extract_from_bgr(bgr)
        measurements = compute_anthropometrics(extracted["vertices"])
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(422, str(exc))

    landmarks_2d = extracted["landmarks_2d"]
    head_pose = extracted.get("head_pose_deg")

    points = []
    for name, idx in LANDMARKS.items():
        info = definitions.LANDMARK_INFO[name]
        points.append({
            "name": name, "index": idx,
            "x": landmarks_2d[idx][0], "y": landmarks_2d[idx][1],
            "group": info["group"], "status": info["status"],
        })

    return {
        "analysis_id": uuid.uuid4().hex,
        "analyzed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "measurements": measurements,
        "points": points,
        "all_landmarks": landmarks_2d,
        "image_size": extracted["image_size"],
        "ipd_pixels": extracted["ipd_pixels"],
        "calibration": definitions.calibration_metadata(extracted["ipd_pixels"]),
        "head_pose_deg": head_pose,
        "quality": build_quality_checks(bgr, landmarks_2d, head_pose),
        "notes": NOTES,
    }
