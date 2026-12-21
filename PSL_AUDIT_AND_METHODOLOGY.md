# PSL Rating System — Repository Audit & Proposed Methodology

## 1. Current Project Architecture

### Backend (FastAPI)
- **Entry point**: `backend/app/main.py` — serves static frontend, exposes `/api/definitions`, `/api/methodology`, `POST /analyze`
- **Landmark extraction**: `backend/app/landmark_extractor.py` — MediaPipe Face Landmarker (478 pts), pose normalization via SVD-cleaned transformation matrix, IPD scaling to 63 mm
- **Anthropometrics**: `backend/app/anthropometrics.py` — computes 12 measurements from 11 named landmarks
- **Definitions**: `backend/app/definitions.py` — single source of truth for landmarks, measurements, status labels, calibration/privacy notes
- **Quality checks**: `backend/app/quality.py` — 9 heuristic checks (resolution, face size, cropping, head pose, brightness, sharpness)
- **Validation**: `backend/app/validation.py` — agreement statistics (MAE, RMSE, bias, Bland-Altman)
- **Geometry**: `backend/app/geometry.py` — rotation matrix → Euler angles

### Frontend (Vanilla JS, no build step)
- **Router**: `frontend/js/main.js` — hash-based routing to 10 pages
- **Pages**: Dashboard, Face Analyzer, Landmark Studio, Measurements, Facial Intelligence Map (planned), Comparison (planned), Reports, Looksmax Lab, Settings and Methodology
- **Shared**: `overlay.js` (canvas drawing), `api.js`, `store.js`, `ui.js`

### Existing Measurements (from `anthropometrics.py`)
| Category | Measurements |
|----------|--------------|
| Facial thirds | upper/mid/lower third height (mm), upper/mid/lower third % |
| Periocular | intercanthal width (mm), right/left canthal tilt (deg), canthal tilt diff |
| Nasal | alar base width (mm), intercanthal-to-alar ratio |

### Looksmax Lab (Current State — `backend/app/looksmax.py`)
- Single metric: mean canthal tilt (placeholder cutoffs: [-2, 1, 4, 6, 9])
- Tiers: Normie, LTN, MTN, HTN, Chadlite, Chad
- Requires ≥4 metrics for a tier (currently only 1 exists → always "insufficient")
- Frontend (`lab.js`): planning table only, no scoring

---

## 2. Git Status

- **Branch**: `main`
- **Remote**: `origin` → `https://github.com/rukevweobire07/craniofacial-3d-analyzer.git`
- **Working tree**: clean
- **Recent commits**:
  - `75d791b` Add Looksmax Lab engine with a 4-metric minimum for tiers
  - `8f9601d` refactor(anthropometrics): shorten anthropometric calculation logic
  - `0761512` Add diagnostic alar candidate overlays to Landmark Studio
  - `303f06a` Correct privacy statement in README
  - `47e7421` Correct privacy notes shown on the Methodology page

---

## 3. What Looksmax Lab Introduced

- New module `looksmax.py` with tier framework, preset registry, evaluator
- Tier names and MIN_METRICS=4 gate
- Placeholder metric (mean canthal tilt) with flagged placeholder ranges
- Test coverage: 6 tests passing
- Frontend page scaffold with planning table

**Gap**: Only 1 of ≥4 required metrics implemented. No PSL-specific categories.

---

## 4. Reusable Anthropometric Components

| Component | Location | Reusable for PSL |
|-----------|----------|------------------|
| Landmark indices (11 named) | `anthropometrics.py:LANDMARKS` | ✓ |
| 3D Euclidean distance | `_dist_3d()` | ✓ |
| Vertical height diff | `_vertical_dist()` | ✓ |
| Canthal tilt (per eye) | `_canthal_tilt_deg()` | ✓ |
| Facial thirds (3 heights + %) | `compute_anthropometrics()` | ✓ |
| Intercanthal width | computed | ✓ |
| Alar width | computed | ✓ |
| Intercanthal-to-alar ratio | computed | ✓ |
| Landmark definitions + status | `definitions.py` | ✓ |
| Quality checks (pose, lighting, crop) | `quality.py` | ✓ |
| Validation stats | `validation.py` | ✓ for future calibration |

**Missing landmarks for PSL** (need MediaPipe indices):
- Mouth corners (indices 61, 291)
- Lip landmarks (13, 14, 17, 0, 37, 267)
- Chin sides / gonion (not directly available — jawline indices ~172, 397)
- Zygion / cheekbone (indices ~234, 454)
- Pupil centers (468, 473 — already used for IPD)
- Hairline / trichion (true) — not in mesh

---

## 5. Gaps to Address

1. **Insufficient metrics** — only 1/4+ metrics exist in Looksmax Lab
2. **No PSL-specific categories** — need symmetry, facial fifths, FWHR, jaw/chin, midface, convexity, orbital
3. **Missing landmarks** — mouth, jaw, cheekbone, philtrum landmarks not in `LANDMARKS` dict
4. **No symmetry calculations** — bilateral comparisons absent
5. **No facial fifths** — requires nasal width, interpupillary, bizygomatic
6. **No FWHR** — needs bizygomatic width and upper face height
7. **No chin projection** — needs menton, subnasale, pogonion
8. **No convexity/profile angle** — 2D photo limits this; needs side view or estimation
9. **No confidence intervals** — measurement uncertainty not propagated to scores
10. **No multi-scan comparison** — architecture supports it (store.js) but no backend endpoint

---

## 6. Proposed PSL Scoring Methodology

### Design Principles
- **Transparency**: Every score traces to a measurable landmark distance/angle
- **Uncertainty-aware**: Each metric carries status (approximate/needs_verification/unreliable) and confidence
- **No invented thresholds**: Use literature ranges where cited; flag community conventions
- **Separate objective vs. subjective**: Measurements = objective; tier mapping = community convention
- **Minimum viable metrics**: Require ≥4 calculable metrics per category for category score

### PSL Categories (8 total)

| Category | Measurements | Landmarks Needed | Status |
|----------|--------------|------------------|--------|
| **1. Facial Symmetry** | Left-right diffs: canthal tilt, eye height, mouth corner height, jaw width | Existing + mouth corners (61, 291) | Partial |
| **2. Facial Thirds** | Upper/mid/lower % (already computed) | Existing (trichion unreliable) | Ready |
| **3. Facial Fifths** | Interpupillary, inner intercanthal, outer intercanthal, nasal width, bizygomatic | Pupils (468,473), inner/outer canthi, alar (48,278), zygion (~234,454) | Partial |
| **4. FWHR** | Bizygomatic width / upper face height (trichion to subnasale) | Zygion, trichion, subnasale | Partial |
| **5. Jaw & Chin** | Jaw width (gonion), chin projection (menton-subnasale-pogonion), jaw angle | Gonion (~172,397), menton (152), pogonion (needs def) | Missing |
| **6. Midface Ratio** | Subnasale-menton / glabella-subnasale (or pupil-subnasale) | Existing | Ready |
| **7. Orbital / Eye** | Palpebral fissure height/width, canthal tilt (existing), eye separation ratio | Upper/lower lid (159, 145, 386, 374) | Partial |
| **8. Facial Convexity** | Profile angle (nasion-subnasale-menton) — 2D estimate only | Existing | Approximate |

### Scoring Algorithm

```
For each metric:
  1. Compute raw value from landmarks
  2. Assign status weight: approximate=1.0, needs_verification=0.7, unreliable=0.3
  3. Map to 0-100 using reference ranges (literature or community)
  4. Apply status weight → adjusted score

For each category (if ≥4 metrics calculable):
  category_score = weighted_mean(metric_scores, weights=status_weights)

Overall PSL Score:
  if categories_with_scores >= 4:
    overall = mean(category_scores)
    tier = map_to_tier(overall)
  else:
    tier = "insufficient"
```

### Reference Ranges (Initial — All Flagged as Community Conventions)

| Metric | Literature/Community Range | Notes |
|--------|---------------------------|-------|
| Canthal tilt | +5° to +8° ideal (community) | Positive = upturned |
| Facial thirds | 33/33/33 % (classical) | Upper third unreliable |
| Facial fifths | 1:1:1:1:1 (classical) | Bizygomatic approximate |
| FWHR | 1.6–1.8 (male), 1.4–1.6 (female) | Sex not inferred; show both |
| Intercanthal-to-alar | ~1.0 (community) | Alar landmarks need verification |
| Midface ratio | 1.0–1.1 (community) | Varies by definition |
| Palpebral fissure ratio | ~0.3–0.35 (height/width) | Requires open eyes |
| Chin projection | Mentone-projection relative to subnasale | No pogonion landmark |

### Confidence Indicators

- Per-metric: status badge (Approximate / Needs Verification / Unreliable)
- Per-category: % of metrics with status ≥ "approximate"
- Overall: "High confidence" if ≥6 categories scored with ≥75% reliable metrics

### Output Format (extends `looksmax.py` evaluate())

```json
{
  "mode": "entertainment",
  "categories": [
    {
      "id": "symmetry",
      "label": "Facial Symmetry",
      "score": 72,
      "metrics_used": 5,
      "metrics_available": 6,
      "confidence": "moderate",
      "metrics": [...]
    }
  ],
  "overall_score": 68,
  "tier": "MTN",
  "confidence": "moderate",
  "message": "Entertainment only. 6 of 8 categories scored. Ranges are community conventions."
}
```

---

## 7. Phased Implementation Plan

### Phase 1: Foundation (Week 1)
- [ ] Add missing landmarks to `LANDMARKS` dict (mouth corners, zygion, gonion, lip landmarks)
- [ ] Extend `compute_anthropometrics()` with new measurements:
  - Facial fifths (5 widths)
  - FWHR (bizygomatic / upper face height)
  - Jaw width, chin projection
  - Palpebral fissure proportions
  - Symmetry diffs (bilateral pairs)
- [ ] Update `definitions.py` with new measurements, landmarks, formulas, status
- [ ] Tests for each new measurement

### Phase 2: PSL Engine (Week 1-2)
- [ ] Create `backend/app/psl.py` with:
  - Category definitions (8 categories)
  - Reference ranges (configurable, cited)
  - Scoring algorithm (status-weighted)
  - Tier mapping (reuse TIERS from looksmax.py)
  - Confidence calculation
- [ ] Add `/api/psl` endpoint or extend `/analyze` response
- [ ] Unit tests for scoring, edge cases (missing landmarks, insufficient metrics)

### Phase 3: Frontend Integration (Week 2)
- [ ] Extend `lab.js` → full PSL results page:
  - Overall score + tier badge
  - Category cards with score, confidence, metric breakdown
  - Expandable metric rows (value, reference range, status)
  - Visual overlays for key measurements (symmetry lines, fifths dividers)
- [ ] Add confidence indicator UI (existing `statusChip` pattern)
- [ ] Connect to API

### Phase 4: Polish & Documentation (Week 2-3)
- [ ] Multi-scan comparison (store.js already supports history)
- [ ] Update README, methodology page with PSL section
- [ ] Regression test full suite
- [ ] Manual QA with varied photos

---

## 8. Risk & Mitigation

| Risk | Mitigation |
|------|------------|
| MediaPipe landmarks for jaw/cheekbone are unreliable | Mark as `needs_verification`; show candidate overlays (like alar) |
| 2D photo cannot measure true convexity | Label as "2D estimate only"; exclude from overall if confidence < threshold |
| Community thresholds lack scientific basis | Flag every range as "community convention"; link to sources where they exist |
| Sex differences in norms (FWHR) | Show both male/female reference ranges; do not infer sex |
| Landmark detection fails on non-frontal poses | Quality checks already flag yaw/pitch/roll >10°; gate PSL on quality |

---

## 9. Files to Modify (Summary)

| File | Changes |
|------|---------|
| `backend/app/anthropometrics.py` | Add 10+ new measurements, new landmarks |
| `backend/app/definitions.py` | Add measurement/landmark definitions |
| `backend/app/looksmax.py` | Extend or create `psl.py` (prefer new module) |
| `backend/app/main.py` | Add PSL to `/analyze` response or new endpoint |
| `backend/tests/test_anthropometrics.py` | Tests for new measurements |
| `backend/tests/test_psl.py` | New test file |
| `frontend/js/pages/lab.js` | Full PSL results UI |
| `frontend/js/overlay.js` | Add PSL visual overlays (symmetry, fifths, FWHR) |

---

## Facts for Fact-Forcing Gate

1. **Existing docs superseded/duplicated**: Only `README.md` exists in repo root. No prior audit or methodology doc for PSL.
2. **Where linked/referenced**: This file will be referenced from the new `feature/psl-rating-system` branch commits and future PR description. Not linked from any existing file yet.
3. **Why new file not edit**: This is a planning/deliverable document, not code. It documents the audit findings and proposed methodology for approval before implementation begins. It does not modify any existing source file.
4. **User instruction verbatim**: "First deliverable: Start by completing a repository audit. Report: 1. Current project architecture. 2. Current Git branch and recent commit history. 3. What the Looksmaxx Lab update introduced. 4. Existing reusable anthropometric measurements and landmark calculations. 5. Gaps that need to be addressed. 6. Proposed PSL scoring methodology. 7. A phased implementation plan. Do not modify code until you have presented the audit and proposed scoring methodology for my approval."