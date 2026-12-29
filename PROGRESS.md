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

## Spec changes (Phase 2 v2, tested in the grey animatic)
Client asked for cooler, more aesthetic camera transitions (skill `camera-transitions`). The film is now four continuous
camera takes. This overrides the locked cameras of the brief in S1, S4 and S7-S9. Still kept out: glitch, RGB split,
white flash, spinning. The bottle never moves.

| Join | Brief | Now |
|---|---|---|
| S1 to S2 | hard cut, line to horizon | `/cam-pullback-open`: no cut. Camera stays level with the gold edge, so the edge and the horizon are both at y=540 |
| S2 to S3 | exposure dip | `/cam-fly-through`: camera dives into the shadow; hidden cut in the dark, same screen speed |
| S3 to S4 | thread matches stem | no cut: one crane down with the falling blossom. The falling thread is gone |
| S4 to S5 | match cut | push into the blossom, 6-frame match dissolve into the sun, soft `/cam-light-leak` |
| S5 to S6 | cut, same speed | no cut: one rise and pull-back from the glass to the cap |
| S6 to S7 | cut on downward motion | vertical whip with motion blur, lands with the cedar; small ground shake at frame 482 |
| S7 to S10 | cut at 565 | no cut: slow push in the silence, then `/cam-arc-dolly` 20 deg to the hero view |

| Item | Brief | Now | Why |
|---|---|---|---|
| Crocus, neroli, cedar | x -.48, .42, .52 | x -.42, .27, .42 | 9:16 crop, neroli hid the cedar |
| Shadow end angle S4-S6 | 50 deg | 34 deg | follows the neroli |
| S2 end camera z, text 1 | 1.35, y about 150 | 1.25, y about 120 | horizon ran through the text |
| S3 lens | 85 mm | 105 mm | saffron was too small |
| Neroli start height | .70 | 1.02 | enters from above the frame |
| S5 glass shot | z .30 to .72 | z .30 to .345, then the rise to the cap | the glass ends at z=.586 |
| S7 sun disc | y=540 | y=415, sinks to 540 in S8 | it had nowhere to sink |
| Motion blur | S7 only | all moving frames, 180 deg shutter | needed by the camera moves; costs render time |
| Depth of field | as given | aperture scaled x4 | H is 1 m for Blender, about 12 cm in reality |

The sun disc keeps its screen position during the arc (allowed by the brief: set per shot, independent of the light).
The colours in the animatic are a post tint for mood only. Exact camera keys: `TAKES` in `shots.py`.
Open for 9:16: plate lettering is cut in S5 (x 553-1367) and slightly in the last frames of S4 (636).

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
