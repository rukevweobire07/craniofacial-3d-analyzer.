import json
import sys
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class CraniofacialLandmarkExtractor:
    def __init__(self, model_path: str = "models/face_landmarker.task"):
        base_options = python.BaseOptions(model_asset_path=model_path)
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
        bgr = cv2.imread(image_path)
        if bgr is None:
            raise ValueError(f"Could not read image at {image_path}")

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

        if result.facial_transformation_matrixes:
            transform = np.array(result.facial_transformation_matrixes[0], dtype=np.float64)
            rotation = transform[:3, :3]
            u, _, vt = np.linalg.svd(rotation)
            pure_rot = u @ vt
            vertices = vertices @ pure_rot

        vertices -= vertices[1].copy()
        ipd = np.linalg.norm(vertices[468] - vertices[473])
        if ipd > 1e-6:
            vertices = (vertices / ipd) * 63.0

        return {
            "num_landmarks": len(vertices),
            "estimated_scale_unit": "mm (IPD-normalized to 63.0mm)",
            "ipd_pixels": float(ipd),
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