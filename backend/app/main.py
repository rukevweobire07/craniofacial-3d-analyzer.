"""
Web server for the Craniofacial 3D Analyzer.

Run from the repository root (the folder that contains backend/ and frontend/):

    python -m uvicorn backend.app.main:app

then open http://127.0.0.1:8000 in a browser.

Privacy: uploaded photos are decoded in memory and never written to disk.
The server listens on this computer only (127.0.0.1) unless you change that.
"""

import threading
from contextlib import asynccontextmanager
from pathlib import Path

import cv2
import numpy as np
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.app.anthropometrics import LANDMARKS, compute_anthropometrics
from backend.app.landmark_extractor import CraniofacialLandmarkExtractor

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


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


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

    bgr = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise HTTPException(400, "The file could not be read as an image.")

    try:
        with _extractor_lock:
            extracted = extractor.extract_from_bgr(bgr)
        measurements = compute_anthropometrics(extracted["vertices"])
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(422, str(exc))

    landmarks_2d = extracted["landmarks_2d"]
    points = [
        {"name": name, "index": idx,
         "x": landmarks_2d[idx][0], "y": landmarks_2d[idx][1]}
        for name, idx in LANDMARKS.items()
    ]

    return {
        "measurements": measurements,
        "points": points,
        "image_size": extracted["image_size"],
        "ipd_pixels": extracted["ipd_pixels"],
        "notes": NOTES,
    }