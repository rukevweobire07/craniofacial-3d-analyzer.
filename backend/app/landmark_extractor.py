import json
import sys
from pathlib import Path

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# Works both as "python -m uvicorn backend.app.main:app" (from the repository
# root) and as "python app/landmark_extractor.py photo.jpg" (from backend/).
try:
    from backend.app.geometry import rotation_to_euler_deg
except ModuleNotFoundError:
    from geometry import rotation_to_euler_deg

# Built from this file's location, so it works from any folder
# (the old default "models/face_landmarker.task" only worked from backend/).
DEFAULT_MODEL_PATH = (
    Path(__file__).resolve().parents[1] / "models" / "face_landmarker.task"
)


class CraniofacialLandmarkExtractor:
    def __init__(self, model_path: str = str(DEFAULT_MODEL_PATH)):
        base_options = python.BaseOptions(model_asset_path=str(model_path))
        options = vision.FaceLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.6,
            min_face_presence_confidence=0.6,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=True,
        )
        self.detector = vision.FaceLandmarker.create_from_options(options)

    def extract(self, image_path: str) -> dict:
        """Read an image file from disk, then process it."""
        bgr = cv2.imread(image_path)
        if bgr is None:
            raise ValueError(f"Could not read image at {image_path}")
        return self.extract_from_bgr(bgr)

    def extract_from_bgr(self, bgr: np.ndarray) -> dict:
        """
        Process an image that is already in memory (OpenCV BGR array).
        The web server uses this, because uploaded photos arrive as
        bytes and never need to be saved to disk.
        """
        if bgr.ndim != 3 or bgr.shape[2] != 3:
            raise ValueError("Expected a 3-channel colour image.")

        h, w, _ = bgr.shape
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        result = self.detector.detect(mp_image)
        if not result.face_landmarks:
            raise RuntimeError("No face detected in the input image.")

        raw_landmarks = result.face_landmarks[0]

        vertices = np.array(
            [[lm.x * w, -lm.y * h, -lm.z * w] for lm in raw_landmarks],
            dtype=np.float64,
        )

        # New: the untouched 2D positions in image pixels, so a viewer
        # can draw the landmarks on top of the original photo.
        landmarks_2d = np.array(
            [[lm.x * w, lm.y * h] for lm in raw_landmarks],
            dtype=np.float64,
        )

        # --- the maths below is unchanged from your original code ---
        head_pose = None
        if result.facial_transformation_matrixes:
            transform = np.array(result.facial_transformation_matrixes[0], dtype=np.float64)
            rotation = transform[:3, :3]
            u, _, vt = np.linalg.svd(rotation)
            pure_rot = u @ vt
            # New: report how far the head is turned, for the quality checks.
            if np.linalg.det(pure_rot) > 0:
                head_pose = rotation_to_euler_deg(pure_rot)
            vertices = vertices @ pure_rot

        vertices -= vertices[1].copy()
        ipd = np.linalg.norm(vertices[468] - vertices[473])
        if ipd > 1e-6:
            vertices = (vertices / ipd) * 63.0

        return {
            "num_landmarks": len(vertices),
            "estimated_scale_unit": "mm (IPD-normalized to 63.0mm)",
            "ipd_pixels": float(ipd),
            "head_pose_deg": head_pose,
            "image_size": [int(w), int(h)],
            "landmarks_2d": np.round(landmarks_2d, 1).tolist(),
            "vertices": np.round(vertices, 4).tolist(),
        }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python app/landmark_extractor.py <path_to_face_image>")
        sys.exit(1)

    extractor = CraniofacialLandmarkExtractor()
    data = extractor.extract(sys.argv[1])
    with open("sample_mesh.json", "w") as f:
        json.dump(data, f, indent=2)
    print(f"Extracted {data['num_landmarks']} pose-normalized 3D landmarks -> sample_mesh.json")
