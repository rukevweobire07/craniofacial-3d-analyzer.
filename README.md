# craniofacial-3d-analyzer.
One of my more fun works since i have taken a random interest in this, feel free to explore.
# Craniofacial 3D Landmark & Symmetry Analyzer

An engineering & computer vision portfolio project exploring 3D facial landmark extraction, pose normalization, craniofacial anthropometric measurements, bilateral symmetry analysis, and interactive pre-/post-operative geometric simulation.

> **Research & Educational Disclaimer:** This project is built for computer vision, 3D geometry, and software engineering experimentation. It is **not** a medical device and must not be used for clinical diagnosis, medical advice, or surgical decision-making.

## Architecture Overview
- **Backend (`backend/app/`)**:
  - `landmark_extractor.py`: Extracts 478 3D facial landmarks via MediaPipe `FaceLandmarker`, normalizes head orientation using SVD on the facial transformation matrix, centers at the nose tip, and scales by interpupillary distance (63.0 mm baseline).
  - `anthropometrics.py`: Computes 3D distances, facial third proportions, intercanthal-to-alar ratios, and canthal tilt angles.
- **Planned Modules**:
  - `symmetry.py`: Midline estimation and bilateral 3D asymmetry scoring/heatmaps.
  - `mesh_deformer.py`: Smooth Radial Basis Function (RBF) geometric shift simulation.
  - **Frontend (`frontend/`)**: React + Three.js / React Three Fiber interactive 3D mesh and metric viewer.

## Quick Start (Backend)
1. Navigate to `backend/` and install dependencies (`mediapipe`, `opencv-python-headless`, `numpy`, `scipy`, `trimesh`, `fastapi`, `uvicorn`).
2. Place `face_landmarker.task` in `backend/models/face_landmarker.task`.
3. Extract 3D landmarks from an image:
   ```bash
   python app/landmark_extractor.py path/to/face.jpg
