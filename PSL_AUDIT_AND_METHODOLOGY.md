# Experimental PSL index: methodology

This document describes how the Looksmax Lab index is calculated, what it is built from, and what it cannot claim. It describes profile `psl-experimental` version `1.0.0`. The same information is served live at `GET /api/psl/profile`, and `backend/tests/test_methodology_doc.py` fails if this page and the engine disagree.

> Experimental entertainment index. It is not a percentile, not a measure of attractiveness or worth, and not clinically validated. Targets are community or classical conventions, and the scale is a design choice. It does not infer race, sex or age and it does not recommend any procedure.

## 1. What this is, and is not

The index is a **transparent, reproducible demonstration of how to turn measurements into a score**, shown for entertainment. It is not a measure of attractiveness, it is not a percentile, and it was not compared with any population or any human ratings. Its targets are conventions, and the way a measurement becomes a number is a design choice made for this project.

## 2. Rules the engine follows

These were set on 2026-12-27 and each one is enforced by tests.

1. **One photo, one analysis.** The index reuses the measurements already calculated for the photo. No second detection runs and nothing is stored.
2. **Each calculation counts once.** Aliases and duplicate measurements are excluded, so no measurement is double counted.
3. **Only approximate, independent measurements score.** Anything flagged as needing verification or unreliable is shown but never scored.
4. **Missing means excluded, never zero.** A metric that cannot be calculated drops out of the average.
5. **No uncertainty penalty.** Confidence is reported beside the score and never changes it.
6. **No invented targets.** Every target carries a source label (section 4). No target is labelled as a study result, because none is.
7. **No demographic inference.** The profile has one set of targets for everyone, and the output never carries sex, gender, race, ethnicity, age or percentile fields.
8. **No score from too little data.** Below the gates (section 6) there is no score, no tier and no per-metric index, only the reasons.
9. **Reproducible.** Everything is calculated from the published profile. A test re-scores 25 random analyses from the published numbers alone and gets the same overall index.

## 3. The metrics

| Metric | Category | Inputs (how combined) | Unit | Target | Falloff | Weight | Where the target comes from |
|---|---|---|---|---|---|---|---|
| `mean_canthal_tilt` | Eyes | `right_canthal_tilt`, `left_canthal_tilt` (mean) | degrees | 5 to 8 | 10 | 1 | Community convention |
| `canthal_tilt_symmetry` | Symmetry | `canthal_tilt_diff` (identity) | degrees | no difference (lower is better) | 10 | 1 | Classical canon |
| `eye_level_symmetry` | Symmetry | `eye_height_diff` (over_ipd) | fraction of pupil distance | no difference (lower is better) | 0.05 | 1 | Classical canon |
| `mid_to_lower_third_ratio` | Proportions | `mid_third_height`, `lower_third_height` (ratio) | ratio | 1 | 0.5 | 1 | Classical canon |

Where the targets come from:

- `mean_canthal_tilt`: Positive tilt of about +5 to +8 degrees is the usual community target. Not from a cited study; population averages differ.
- `canthal_tilt_symmetry`: Perfect left-right symmetry (no difference) as the target. Every real face differs somewhat.
- `eye_level_symmetry`: Both outer eye corners at the same height as the target. Divided by the assumed pupil distance so the unit does not depend on the 63 mm assumption.
- `mid_to_lower_third_ratio`: The classical canon of equal facial thirds. The upper third is left out because it is measured to the mesh top, not the hairline.

"Falloff" is the distance from the target at which a metric's index reaches 0. Weights are all equal.

## 4. What the source labels mean

- **Community convention.** Widely repeated, not from a cited study.
- **Classical canon.** An art and anatomy convention, not population data.
- **Published study.** Must come with a citation.
- **Design choice of this profile.** No study fixes it.

All curve parameters (the falloffs, the shape of the line from 100 to 0, the equal weights) are design choices. No study fixes them.

## 5. The calculation

1. Read the measurements named under each metric's inputs. A metric is used only when every input is currently approximate, is not an alias and has a number.
2. Combine the inputs as the metric's derive field says: identity, mean, ratio (first over second), or over_ipd (millimetres divided by 63, the assumed pupil distance).
3. Distance d is 0 when the value is inside the band [low, high], otherwise the gap to the nearest edge. For lower_is_better the band is [0, 0].
4. Metric index = 100 x max(0, 1 - d / falloff).
5. Category index = weighted mean of its used metrics' indices (weights as listed).
6. Overall index = weighted mean of the category indices that have a score. Both are worked out from unrounded numbers and rounded to one decimal only for display.
7. Tier = one of six evenly spaced bins of 0 to 100 (bin = floor(index / (100 / 6))).
8. If fewer than min_metrics metrics or min_categories categories are used, or a blocking photo check fails, there is no index, no tier and no per-metric index, only the reasons.
9. Confidence is reported separately and never changes any index. It is never high.

### A worked example

Mean canthal tilt 2 degrees, canthal tilt difference 5 degrees, eye corner height difference 1.89 mm, middle third 12 and lower third 10 (any common unit):

| Metric | Value | Distance from target | Index |
|---|---|---|---|
| `mean_canthal_tilt` | 2 degrees | 3 below the 5 to 8 band | 100 x (1 - 3/10) = 70 |
| `canthal_tilt_symmetry` | 5 degrees | 5 | 100 x (1 - 5/10) = 50 |
| `eye_level_symmetry` | 1.89 / 63 = 0.03 | 0.03 | 100 x (1 - 0.03/0.05) = 40 |
| `mid_to_lower_third_ratio` | 12 / 10 = 1.2 | 0.2 | 100 x (1 - 0.2/0.5) = 60 |

Categories: Eyes 70, Symmetry (50 + 40) / 2 = 45, Proportions 60. Overall (70 + 45 + 60) / 3 = **58.3**, which falls in bin 4 of 6, tier **HTN**. `test_psl.py` checks this exact example.

## 6. When there is no score

The index needs at least **4 metrics** in **3 categories**, and the photo check `face_in_frame` (face fully in frame) must pass. Because only four measurements qualify, a real photo needs all four every time. A missing one gives the "not enough data" state.

## 7. Confidence

Confidence is `moderate` or `low`, and it is never `high`: every input is an approximate value from one photo, scaled by an assumed 63 mm pupil distance. It is `low` when any metric is missing or the photo check raised a warning. It is reported separately and changes no index.

## 8. Tiers

The tiers are `Normie, LTN, MTN, HTN, Chadlite, Chad`: six equal slices of 0 to 100 (bin = floor(index / 16.67)). The slicing is for display. It is not based on any population, so a tier does not mean a rank.

## 9. What happens to each of the 36 measurements

Six measurements feed the index. The rest are shown elsewhere in the app but are kept out of the score for the reasons below.

### Used in the index (6)

| Measurement | Reason |
|---|---|
| `mid_third_height` | Read by the metric mid_to_lower_third_ratio. |
| `lower_third_height` | Read by the metric mid_to_lower_third_ratio. |
| `right_canthal_tilt` | Read by the metric mean_canthal_tilt. |
| `left_canthal_tilt` | Read by the metric mean_canthal_tilt. |
| `canthal_tilt_diff` | Read by the metric canthal_tilt_symmetry. |
| `eye_height_diff` | Read by the metric eye_level_symmetry. |
### Shown, never scored (21)

| Measurement | Reason |
|---|---|
| `upper_third_height` | Shown for information. It is unreliable, so it does not affect the index. |
| `upper_third_pct` | Shown for information. It is unreliable, so it does not affect the index. |
| `mid_third_pct` | Shown for information. It is unreliable, so it does not affect the index. |
| `lower_third_pct` | Shown for information. It is unreliable, so it does not affect the index. |
| `alar_base_width` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `intercanthal_to_alar_ratio` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `bizygomatic_width` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `fwh_ratio` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `jaw_width` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `chin_projection_ratio` | Shown for information. It is unreliable, so it does not affect the index. |
| `mean_jaw_angle` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `mean_palpebral_fissure_ratio` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `right_palpebral_fissure_ratio` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `left_palpebral_fissure_ratio` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `mouth_corner_height_diff` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `zygion_height_diff` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `gonion_height_diff` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `upper_face_height` | Shown for information. It is unreliable, so it does not affect the index. |
| `right_jaw_angle` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `left_jaw_angle` | Shown for information. Its landmarks are not verified, so it does not affect the index. |
| `symmetry_jaw_width_diff` | Shown for information. It is unreliable, so it does not affect the index. |
### Left out (9)

| Measurement | Reason |
|---|---|
| `intercanthal_width` | No documented reference target in this profile, so it is not scored. |
| `interpupillary_width` | This is the distance the whole face is scaled to (63 mm), so it is the same for every photo and says nothing about the face. |
| `outer_intercanthal_width` | No documented reference target in this profile, so it is not scored. |
| `fifths` | These five segments are measured across the eyes and divided by the pupil distance. They are not the classical facial fifths, and five equal parts cannot each be 20 percent of a length that they together exceed. |
| `fifths_pct` | The classical 20 percent target does not apply when the denominator is the pupil distance, because the five segments together span more than that distance. |
| `chin_projection` | Same value as lower_third_height, counted once through that measurement. |
| `symmetry_canthal_tilt_diff` | Same value as canthal_tilt_diff, counted once through that measurement. |
| `midface_ratio` | Same value as chin_projection_ratio, counted once through that measurement. |
| `nasal_width` | Same value as alar_base_width, counted once through that measurement. |

## 10. History

The repository audit done at the start of this work (2026-12-27) found that the first rating engine (`backend/app/looksmax.py`) could never produce a tier, because its cut-offs were placeholders, and that the Lab page was a static table. The plan then proposed a status-weight penalty and sex-specific width-to-height ranges. Both were **dropped on 2026-12-27**, because uncertainty must not lower a score and the engine must not depend on sex. `looksmax.py` is deprecated and unused; `psl.py` replaced it.

## 11. Limits, and what a research-grade score would need

- No validation against any reference measurement or population exists.
- Every input comes from one photo and an assumed pupil distance.
- Only four measurements qualify, so the index describes eyes, symmetry and one proportion and nothing else.
- To move beyond a demonstration it would need: measured agreement between photo-based and ground-truth measurements, repeatability across photos of the same face, and targets taken from cited population studies with their uncertainty.
