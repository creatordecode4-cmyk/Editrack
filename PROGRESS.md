# One Bottle, One Sunset: progress

| Phase | Status |
|---|---|
| Setup check | done |
| 1. Bottle | v2 built (plate, flower, tube fixed), label words confirmed by client, waiting for final OK |
| 2-6 | not started |

## Setup (measured 2026-12-28)
- Blender: not installed as an app. `bpy` 5.3.1 from PyPI (Python 3.13 venv) works headless.
- ffmpeg 6.1.1. 4 CPU cores, 15 GB RAM, about 59 GB disk free, no GPU.
- Test: default scene with one glass cube, 1920x1080, max 96 samples, threshold 0.02, OIDN: 21.7 s.
  This is not an estimate for the film. The real estimate comes in Phase 3.
- Poly Haven and ambientCG answer. OFL fonts are available through npm (`@fontsource`).
- tesseract installed with apt (needs `apt-get update` first).

## Files received
- 3 images, 1344x756, all with the Gemini watermark: mood, light and composition only.
- Size confirmed by the client: 50 ml. The photo must show the 50 ml bottle.
- `product_ref`: official photos from https://secretalchemist.com/products/saffron-dusk-clean-perfume-parfum-50ml
  (08 = main match, 11/07/05/03 = label, cap outline, flower, depth). Kept out of git: brand copyright, public repo.
- Optional and not supplied: `ref_perfume`, `ref_can`.

## Spec changes
None made yet. To test in Phase 2: cedar at x=0.52 has its centre at about 1263 px in S7, outside the 1260 px limit. Proposed x is about 0.40.
To settle in Phase 2: the S5 end camera (z=0.72, 100 mm) sees only cap and collar. The glass ends at z=0.586, so the
sunset would sit on the cap. The end height has to come down or the lens has to be wider.

## Phase 1 results
- Run order: `label_masks.py`, `trace_cap.py`, `match.py WIDTH SAMPLES save`, `check_cap.py` (in `saffron_dusk/scripts`).
- Ze (top front glass edge) = 0.586. Glass 0.428 wide, 0.330 deep (depth is an estimate).
- Cap lift 0 to 0.22 in 0.01 steps: no overlap with pump, collar or glass. Glass, liquid and cap meshes are closed.
- OCR: plate read correctly. The name block is misread (stylised "ff", glass lines behind "Parfum | 50ml"); by eye it matches the photo.
- v2: domed plate in a glass recess, ink printed against the back glass, spray tube runs along the printed stem.
  Bloom hidden behind the plate comes from photo 05, because the low S5 camera shows it.
- `bottle.blend` holds brand artwork, so it is not in git. The scripts rebuild it from the photos.
