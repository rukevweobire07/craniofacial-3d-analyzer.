# Changelog

Engineering journal, newest first. Each entry is added in the same commit as its change, so find the hash with `git log -- CHANGELOG.md`.

## 2026-12-18: Return 400 for empty and over-sized images

- **Problem:** OpenCV raises `cv2.error` instead of returning `None` for an empty file or an image with too many pixels, so `POST /analyze` answered 500.
- **Change:** Treat that error as an unreadable image, which gives the existing 400 message.
- **Files:** `backend/app/main.py`, `backend/tests/test_api.py`.
- **Tests:** Two regression tests, both failing before the fix. Full suite: 62 passed.
