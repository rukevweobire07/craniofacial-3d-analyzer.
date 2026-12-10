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
        return {
            "vertices": v.tolist(),
            "landmarks_2d": np.full((478, 2), 5.0).tolist(),
            "image_size": [w, h],
            "ipd_pixels": 12.5,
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
    assert len(body["points"]) == 11
    assert {"name", "index", "x", "y"} <= set(body["points"][0])
    assert body["notes"]


def test_rejects_wrong_content_type():
    response = post(make_client(StubExtractor()), b"hello", "text/plain")
    assert response.status_code == 415


def test_rejects_corrupt_image():
    response = post(make_client(StubExtractor()), b"not an image")
    assert response.status_code == 400


def test_no_face_gives_422_with_message():
    client = make_client(StubExtractor(error=RuntimeError("No face detected in the input image.")))
    response = post(client, png_bytes())

    assert response.status_code == 422
    assert "No face detected" in response.json()["detail"]


def test_rejects_oversized_upload(monkeypatch):
    monkeypatch.setattr(main, "MAX_UPLOAD_BYTES", 10)
    response = post(make_client(StubExtractor()), png_bytes())
    assert response.status_code == 413


def test_home_page_is_served():
    response = make_client(StubExtractor()).get("/")

    assert response.status_code == 200
    assert "Craniofacial" in response.text