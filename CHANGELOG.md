# Changelog

Engineering journal, newest first. Each entry is added in the same commit as its change, so find the hash with `git log -- CHANGELOG.md`.

## 2026-12-19: Report jaw width difference as unavailable

- **Problem:** `jaw_width_diff` was hardcoded to `0.0`, so every face was shown and exported as having no jaw width difference, although its definition says the value is always None.
- **Change:** Return `None`. The API sends `null`, the pages show `n/a` and the CSV cell is blank.
- **Files:** `backend/app/anthropometrics.py`, `backend/tests/test_anthropometrics.py`, `backend/tests/test_definitions.py`.
- **Tests:** One regression test, failing before the fix. Full suite: 63 passed. API, page, CSV and JSON output checked in a browser with synthetic landmarks.

## 2026-12-18: Return 400 for empty and over-sized images

- **Problem:** OpenCV raises `cv2.error` instead of returning `None` for an empty file or an image with too many pixels, so `POST /analyze` answered 500.
- **Change:** Treat that error as an unreadable image, which gives the existing 400 message.
- **Files:** `backend/app/main.py`, `backend/tests/test_api.py`.
- **Tests:** Two regression tests, both failing before the fix. Full suite: 62 passed.
