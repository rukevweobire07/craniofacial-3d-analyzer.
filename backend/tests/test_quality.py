import numpy as np

from backend.app.quality import build_quality_checks, summarise

FRONTAL = {"yaw": 1.0, "pitch": -2.0, "roll": 0.5}


def photo(width=800, height=600, value=128):
    return np.full((height, width, 3), value, dtype=np.uint8)


def landmarks(x0=200, x1=500, y0=100, y1=450, n=478):
    xs = np.linspace(x0, x1, n)
    ys = np.linspace(y0, y1, n)
    return np.stack([xs, ys], axis=1).tolist()


def by_id(checks):
    return {c["id"]: c for c in checks}


def test_good_photo_has_no_warnings():
    checks = build_quality_checks(photo(), landmarks(), FRONTAL)
    assert summarise(checks)["warn"] == 0


def test_small_photo_is_flagged():
    checks = by_id(build_quality_checks(photo(300, 200), landmarks(50, 250, 20, 180), FRONTAL))
    assert checks["resolution"]["status"] == "warn"


def test_small_face_is_flagged():
    checks = by_id(build_quality_checks(photo(), landmarks(380, 440, 250, 330), FRONTAL))
    assert checks["face_size"]["status"] == "warn"


def test_cropped_face_is_flagged():
    checks = by_id(build_quality_checks(photo(), landmarks(-40, 400, 100, 450), FRONTAL))
    assert checks["face_in_frame"]["status"] == "warn"
    assert checks["face_in_frame"]["value"] > 0


def test_turned_head_is_flagged():
    turned = {"yaw": -18.0, "pitch": 0.0, "roll": 0.0}
    checks = by_id(build_quality_checks(photo(), landmarks(), turned))
    assert checks["yaw"]["status"] == "warn"
    assert checks["yaw"]["value"] == 18.0  # size only, no sign
    assert checks["pitch"]["status"] == "ok"


def test_missing_pose_is_reported_not_guessed():
    checks = by_id(build_quality_checks(photo(), landmarks(), None))
    assert checks["head_pose"]["status"] == "info"
    assert checks["head_pose"]["value"] is None
    # The user must be told that the rotation was left in, not only that it is missing.
    assert "not removed" in checks["head_pose"]["note"]


def test_dark_and_bright_faces_are_flagged():
    dark = by_id(build_quality_checks(photo(value=20), landmarks(), FRONTAL))
    bright = by_id(build_quality_checks(photo(value=250), landmarks(), FRONTAL))
    assert dark["brightness"]["status"] == "warn"
    assert bright["brightness"]["status"] == "warn"


def test_sharpness_never_claims_pass_or_fail():
    checks = by_id(build_quality_checks(photo(), landmarks(), FRONTAL))
    assert checks["sharpness"]["status"] == "info"


def test_sharp_image_scores_higher_than_flat_image():
    rng = np.random.default_rng(0)
    noisy = rng.integers(0, 255, size=(600, 800, 3), dtype=np.uint8)
    flat = by_id(build_quality_checks(photo(), landmarks(), FRONTAL))["sharpness"]["value"]
    busy = by_id(build_quality_checks(noisy, landmarks(), FRONTAL))["sharpness"]["value"]
    assert busy > flat
