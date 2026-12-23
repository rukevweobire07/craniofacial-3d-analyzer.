import struct
import zlib

import cv2
import numpy as np
import pytest

pytest.importorskip("httpx")  # needed by FastAPI's TestClient

from fastapi.testclient import TestClient

from backend.app import main


class StubExtractor:
    """
    Stands in for the real MediaPipe extractor, so these tests check the
    web layer (uploads, errors, response shape) without needing a photo.
    """

    def __init__(self, error=None):
        self.error = error

    def extract_from_bgr(self, bgr):
        if self.error:
            raise self.error
        v = np.zeros((478, 3))
        v[10] = [0, 30, 0]
        v[9] = [0, 20, 0]
        v[2] = [0, 10, 0]
        v[152] = [0, 0, 0]
        v[133] = [0, 0, 0]
        v[362] = [30, 0, 0]
        v[48] = [0, 0, 0]
        v[278] = [20, 0, 0]
        v[33] = [-10, 2, 0]
        v[263] = [40, 3, 0]
        h, w = bgr.shape[:2]
        xs = np.linspace(5, w - 5, 478)
        ys = np.linspace(4, h - 4, 478)
        return {
            "vertices": v.tolist(),
            "landmarks_2d": np.stack([xs, ys], axis=1).tolist(),
            "image_size": [w, h],
            "ipd_pixels": 12.5,
            "head_pose_deg": {"yaw": 2.0, "pitch": -1.0, "roll": 0.0},
        }


def png_bytes():
    ok, buf = cv2.imencode(".png", np.zeros((20, 30, 3), dtype=np.uint8))
    assert ok
    return buf.tobytes()


def make_client(extractor):
    main.app.dependency_overrides[main.get_extractor] = lambda: extractor
    return TestClient(main.app)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    main.app.dependency_overrides.clear()


def post(client, content, content_type="image/png"):
    return client.post("/analyze", files={"file": ("face.png", content, content_type)})


def test_analyze_returns_measurements_and_points():
    response = post(make_client(StubExtractor()), png_bytes())

    assert response.status_code == 200
    body = response.json()
    assert body["image_size"] == [30, 20]
    assert body["measurements"]["distances"]["intercanthal_width"] == 30.0
    assert len(body["points"]) == 23
    assert {"name", "index", "x", "y", "group", "status"} <= set(body["points"][0])
    assert len(body["all_landmarks"]) == 478
    assert len(body["analysis_id"]) == 32
    assert body["analyzed_at"].endswith("+00:00")
    assert body["head_pose_deg"]["yaw"] == 2.0
    assert body["notes"]


def test_analyze_includes_quality_checks():
    body = post(make_client(StubExtractor()), png_bytes()).json()
    ids = {c["id"] for c in body["quality"]}

    assert {"resolution", "face_size", "yaw", "pitch", "roll", "brightness", "sharpness"} <= ids
    assert all(c["status"] in {"ok", "warn", "info"} for c in body["quality"])


def test_two_analyses_get_different_ids():
    client = make_client(StubExtractor())
    first = post(client, png_bytes()).json()["analysis_id"]
    second = post(client, png_bytes()).json()["analysis_id"]

    assert first != second


def test_definitions_endpoint():
    body = make_client(StubExtractor()).get("/api/definitions").json()

    assert len(body["measurements"]) == 36
    assert len(body["landmarks"]) == 23
    assert set(body["status_labels"]) == {"approximate", "needs_verification", "unreliable"}


def test_methodology_endpoint():
    body = make_client(StubExtractor()).get("/api/methodology").json()

    assert {"python", "mediapipe", "numpy", "opencv"} <= set(body["software"])
    assert body["model"]["file"] == "face_landmarker.task"
    assert body["calibration"] and body["coordinate_conventions"] and body["limitations"]


def test_static_files_are_served():
    client = make_client(StubExtractor())
    assert client.get("/static/index.html").status_code == 200
    assert client.get("/static/does-not-exist.js").status_code == 404


def test_rejects_wrong_content_type():
    response = post(make_client(StubExtractor()), b"hello", "text/plain")
    assert response.status_code == 415


def test_rejects_corrupt_image():
    response = post(make_client(StubExtractor()), b"not an image")
    assert response.status_code == 400


def test_rejects_empty_file():
    response = post(make_client(StubExtractor()), b"")
    assert response.status_code == 400


def test_rejects_image_with_too_many_pixels():
    def chunk(kind, data):
        crc = zlib.crc32(kind + data)
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)

    # A tiny PNG whose header claims 100000 x 100000 pixels.
    header = struct.pack(">IIBBBBB", 100_000, 100_000, 8, 2, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(100)))
        + chunk(b"IEND", b"")
    )

    response = post(make_client(StubExtractor()), png)
    assert response.status_code == 400


def test_no_face_gives_422_with_message():
    client = make_client(StubExtractor(error=RuntimeError("No face detected in the input image.")))
    response = post(client, png_bytes())

    assert response.status_code == 422
    assert "No face detected" in response.json()["detail"]


def test_failed_calibration_gives_422_with_the_reason():
    from backend.app.geometry import CalibrationError

    error = CalibrationError("Cannot set the scale: the two iris centres are 0 pixels apart.")
    response = post(make_client(StubExtractor(error=error)), png_bytes())

    assert response.status_code == 422
    assert "Cannot set the scale" in response.json()["detail"]


def test_rejects_oversized_upload(monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = post(make_client(StubExtractor()), png_bytes())
    assert response.status_code == 413


def test_home_page_is_served():
    response = make_client(StubExtractor()).get("/")

    assert response.status_code == 200
    assert "Craniofacial" in response.text
