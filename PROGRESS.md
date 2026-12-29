# One Bottle, One Sunset: progress

| Phase | Status |
|---|---|
| Setup check | done |
| 1. Bottle | v2 built (plate, flower, tube fixed), label words confirmed by client, accepted |
| 2. Grey animatic | built, waiting for client OK |
| 3-6 | not started |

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

## Spec changes (Phase 2, all tested in the grey animatic)
| Item | Brief | Now | Why |
|---|---|---|---|
| Crocus | (-.48,-.20) | (-.42,-.18) | left the 9:16 crop in S9 |
| Neroli | (.42,-.35) | (.27,-.40) | hid the cedar, left the 9:16 crop |
| Cedar | (.52,-.05) | (.42,-.04) | centre was at x=1263 in S7 |
| Shadow end angle S4-S6 | 50 deg | 34 deg | follows the new neroli position (sundial) |
| S2 end camera z | 1.35 | 1.25 | horizon ran through the text |
| Text 1 centre | y about 150 | y about 120 | same reason |
| S3 lens and target z | 85 mm, .15 | 105 mm, .17 | saffron was only about 110 px tall |
| S3 thread | rests on a diagonal | falls in front of the scene, frames 205-252 | drift and angle carry into the falling neroli stem |
| S4 target | (.15,-.15,.35) | (.03,-.15,.21) | new neroli position |
| S5 camera z | .30 to .72 | .30 to .345 by frame 388, then speeds up to .464 | .72 shows only cap and collar; the glass ends at .586 |
| S7 sun disc | y=540 | y=415, sinks to 540 in S8 | at 540 it had nowhere to sink |
| Depth of field | f-numbers as given | aperture scaled x4 | H is 1 m for Blender, about 12 cm in reality |

Open: in S5 the plate lettering spans x=541-1364, so a 9:16 crop cuts it. Caused by the 100 mm macro.
S1 plate edge is 11 px outside, its lettering is inside. All other shots are inside 660-1260.
Not in the grey version: colour, glass, motion blur in S7, sound.

## Phase 1 results
- Run order: `label_masks.py`, `trace_cap.py`, `match.py WIDTH SAMPLES save`, `check_cap.py` (in `saffron_dusk/scripts`).
- Ze (top front glass edge) = 0.586. Glass 0.428 wide, 0.330 deep (depth is an estimate).
- Cap lift 0 to 0.22 in 0.01 steps: no overlap with pump, collar or glass. Glass, liquid and cap meshes are closed.
- OCR: plate read correctly. The name block is misread (stylised "ff", glass lines behind "Parfum | 50ml"); by eye it matches the photo.
- v2: domed plate in a glass recess, ink printed against the back glass, spray tube runs along the printed stem.
  Bloom hidden behind the plate comes from photo 05, because the low S5 camera shows it.
- `bottle.blend` holds brand artwork, so it is not in git. The scripts rebuild it from the photos.

## Phase 2 results
- Run order: `check_layout.py`, `check_motion.py`, `check_safe.py`, `film.py OUT THREADS part/of`, `hero_mask.py`, `post.py`.
- `shots.py` holds all choreography as functions of the frame number.
- `check_motion.py`, all 720 frames: bottle parts never move, cap returns to 0, no overlaps.
  It first found cedar slabs 2 and 3 crossing in frames 483-489; fixed.
- Render: 656 unique frames, 640x360, 5 samples, about 1.9 s per frame overall. Frames 657-720 hold frame 656.
- `post.py`: MP4 has 720 frames, 24 fps, 30.0 s. Frames 1-7 have mean luma below 8 (S1 opens from dark, min 1.1);
  shadow dive passes. Outside the cuts the only brightness spike is frame 166, the planned dive.
- To fix with real lighting in Phase 3: lift frames 1-7 above luma 8. The thread is faint against the cap in frames 240-252.
