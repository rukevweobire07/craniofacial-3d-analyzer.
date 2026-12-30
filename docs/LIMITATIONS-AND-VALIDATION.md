# Limitations and validation

This page says what the project has established, what it has not, and what a validation study would need. It is written so that a reviewer can find the weak points without searching for them.

## Summary for reviewers

What the project demonstrates:
- **A documented measurement schema.** 36 measurements, each with a definition, landmarks, formula, calibration note, status (approximate, needs verification or unreliable) and a plain-language explanation (`backend/app/definitions.py`, served at `GET /api/definitions`).
- **Explicit failure handling.** A measurement that cannot be calculated is `None`, never zero, NaN or infinity. If the pupil distance cannot be established, analysis stops with an error instead of returning unscaled numbers. Photo problems (face out of frame, head turn, brightness, sharpness, size) are reported next to the results. The experimental index returns "not enough data" with reasons, not a guess.
- **Tests that state what they do not prove.** About 700 tests: hand-calculated examples, seeded property tests (moving or resizing a face must change numbers the way geometry says), synthetic head-rotation tests, API and frontend tests, and a test that fails if the methodology document and the scoring engine disagree.

What it does not demonstrate: **that any measurement is accurate on real people.** Nothing has been compared with ground truth.

## What the tests establish, and what they do not

| Established | Not established |
|---|---|
| The arithmetic is right on hand-made faces. | The numbers are right on real faces. |
| The measurements behave consistently under translation, scaling and mirroring (property tests). | MediaPipe's landmark positions are accurate enough for any of these measurements. |
| Head-rotation removal returns an upright face from synthetically rotated points. | It works on real photos at known angles, or that the sign convention of yaw, pitch and roll matches reality. |
| The API, frontend states and index calculation behave as documented. | Anything about attractiveness or any clinical use. The index is entertainment. |

## Known limits, with numbers

- **Scale assumption.** Distances in millimetres assume the pupils are 63 mm apart. If a person's true pupil distance is P mm, every millimetre value is off by a factor of 63 / P. At P = 58 mm all distances read 8.6% too large; at P = 68 mm they read 7.4% too small. Ratios and angles are not affected by this, which is why the experimental index uses only ratios and angles or divides by the assumed distance itself.
- **The pupil distance always reads 63.0 mm.** That is by construction, so it is a calibration constant, not a measurement.
- **Depth from one photo is approximate.** MediaPipe estimates per-landmark depth from a 2D image. Nothing here is a 3D reconstruction.
- **No hairline.** The top of the face mesh is used as the top of the face, so the upper third and any ratio built on it are flagged unreliable.
- **Frontal, single face.** Quality checks warn about head turn beyond about 10 degrees, but the effect of residual rotation on each measurement has not been measured.
- **The five "facial fifths" segments are not the classical fifths** and do not add up to the pupil distance, so they are for reference only.
- **Some measurements share one calculation** under two names. The index counts each once.

## The validation that has not been done

`backend/app/validation.py` already provides the agreement statistics for it (mean absolute error, root mean squared error, bias and Bland-Altman limits of agreement, in `agreement_report`). What is missing is the study itself:

1. **Reference data.** Photos of the same people with the same measurements taken by an independent method, for example calipers on a frontal photo with a ruler in frame. This needs a sample size chosen in advance and consent for the photos.
2. **Accuracy.** Run the analyzer, then compute the error and bias per measurement with `agreement_report`.
3. **Repeatability.** Several photos of the same face under different lighting, distance and small pose changes, and the spread of each measurement. An intraclass correlation is not implemented yet.
4. **Rotation.** Photos of the same face at known yaw, pitch and roll, to check the rotation removal and its sign convention.
5. **Scale sensitivity.** Compare measured pupil distances with the 63 mm assumption on the same sample, to quantify the error in section "Known limits".

Until these exist, the project should be described as a tested measurement pipeline, not a validated one.

## The landmark model

`backend/models/face_landmarker.task` is Google's MediaPipe Face Landmarker model (3,758,596 bytes, SHA-256 `64184e229b263107bc2b804c6625db1341ff2bb731874b0bcc2fe6544e0bc9ff`). It is kept in the repository so the app runs offline. Its licence has not been checked here, so check it before redistributing the repository or the model.

## Privacy

Uploaded photos are decoded in memory and not saved. Exports never contain the photo. The repository history contains an early `sample_mesh.json` (landmark coordinates from one photograph) that was later removed from the current files and is now ignored by `.gitignore`.

## Reproducing the checks

```powershell
python -m pytest -q
```

Node is needed for the frontend tests (they skip silently without it). `CHANGELOG.md` records every change with its test results.
