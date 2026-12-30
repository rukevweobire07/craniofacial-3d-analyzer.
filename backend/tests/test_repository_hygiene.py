"""
Housekeeping a reviewer would check by hand, kept as tests so it stays true:
every link in the documents leads somewhere, the model file is the one the
documents describe, nothing that must stay out of git is allowed in, and the
dependencies are pinned.
"""

import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md")), ROOT / "PSL_AUDIT_AND_METHODOLOGY.md"]


def read(path):
    return path.read_text(encoding="utf-8")


def test_every_relative_link_in_the_documents_points_at_a_real_file():
    broken = []
    for doc in DOCS:
        for target in re.findall(r"\]\(([^)]+)\)", read(doc)):
            if re.match(r"[a-z]+://|#|mailto:", target):
                continue
            if not (doc.parent / target.split("#")[0]).exists():
                broken.append(f"{doc.name} -> {target}")
    assert broken == []


def test_the_model_file_is_the_one_the_documentation_describes():
    model = ROOT / "backend" / "models" / "face_landmarker.task"
    text = read(ROOT / "docs" / "LIMITATIONS-AND-VALIDATION.md")
    assert hashlib.sha256(model.read_bytes()).hexdigest() in text
    assert f"{model.stat().st_size:,} bytes" in text


def test_the_empty_reconstruction_module_is_gone_and_nothing_refers_to_it():
    assert not (ROOT / "backend" / "app" / "reconstruction.py").exists()
    # Only the project's own code: backend/venv holds other people's libraries.
    for folder in ("app", "tests"):
        for py in (ROOT / "backend" / folder).rglob("*.py"):
            if py.name != Path(__file__).name:
                assert "reconstruction" not in read(py), py


def test_git_is_told_to_ignore_environments_secrets_and_face_geometry():
    ignored = read(ROOT / ".gitignore").splitlines()
    for line in ("backend/venv/", ".env", "sample_mesh.json", "__pycache__/"):
        assert line in ignored, line


def test_nothing_that_must_stay_out_of_git_is_tracked():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, encoding="utf-8")
    if out.returncode != 0:  # not a git checkout (for example an exported archive)
        return
    bad = [f for f in out.stdout.splitlines()
           if "venv/" in f or f.endswith(".env") or "sample_mesh" in f or f.endswith((".jpg", ".jpeg", ".png"))]
    assert bad == []


def test_every_runtime_dependency_is_pinned_to_an_exact_version():
    lines = [l.strip() for l in read(ROOT / "requirements.txt").splitlines()]
    packages = [l for l in lines if l and not l.startswith("#") and l != "pytest"]
    assert packages and all("==" in p for p in packages)
    assert {p.split("==")[0] for p in packages} >= {"mediapipe", "numpy", "fastapi", "uvicorn", "httpx"}
