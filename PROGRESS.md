# One Bottle, One Sunset: progress

| Phase | Status |
|---|---|
| Setup check | done |
| 1. Bottle | BLOCKED: `product_ref` (real bottle photo) not supplied |
| 2-6 | not started |

## Setup (measured 2026-12-28)
- Blender: not installed as an app. `bpy` 5.3.1 from PyPI (Python 3.13 venv) works headless.
- ffmpeg 6.1.1. 4 CPU cores, 15 GB RAM, about 59 GB disk free, no GPU.
- Test: default scene with one glass cube, 1920x1080, max 96 samples, threshold 0.02, OIDN: 21.7 s.
  This is not an estimate for the film. The real estimate comes in Phase 3.
- Poly Haven and ambientCG answer. OFL fonts are available through npm (`@fontsource`).
- tesseract (label OCR in QC) is not installed yet.

## Files received
- 3 images, 1344x756, all with the Gemini watermark: mood, light and composition only.
- Missing: `product_ref`. Optional and not supplied: `ref_perfume`, `ref_can`.

## Spec changes
None yet.
