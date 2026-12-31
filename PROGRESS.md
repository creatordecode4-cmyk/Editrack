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
| S4 to S5 | match cut | push into the blossom, 4-frame match dissolve into the sun, soft `/cam-light-leak` |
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
- v2 render: 656 unique frames, 640x360, 5 samples with motion blur, about 1.7 s per frame. Frames 657-720 hold frame 656.
- `check_flow.py` on the MP4: no single-frame glitches. The one join that still reads as a cut is 468 to 469 (whip).
- Frames 1-4 have mean luma below 8 (film opens from dark, min about 5); the shadow dive passes. Lift them in Phase 3.
- Tried and removed: a two-frame overlap in the whip. It showed two bottles at once.

## Fix pass, Step A: look (stills only)
The client's fix brief replaces the four continuous takes above with a ten-shot cut timeline (Step B). The old table is history.
Order now: Step A stills, spray test, full low-res preview with sound, timing estimate, final render. Stop after each.

- Files: `plants.py` (ingredients), `look.py SHOT WIDTH SAMPLES [out]` (lit scene), `look_sheet.sh` (quick previews),
  `look_final.sh` (1080p, resumable), `look_check.py` (next to product_ref, plus measurements).
- Glass IOR 1.45; liquid IOR 1.36 with a deeper amber absorption; dip tube IOR raised from 1.022 to 1.10 so it can be seen.
- Name lettering: less metallic (0.75 to 0.30), because pure metal mirrored the dark water and disappeared.
- Two strip lights and one dark flag on each side. Label fill is hidden from reflections (it left a square glint in the glass).
- Sun is part of the sky, so glass bends the real disc. It is weaker in water reflections: no lamp-like column.
- Rock: height field with ledges, crags and puddles, flat seat under the bottle, roughness patches; CC0 rock texture. The 8-bit height map
  drew contour lines in the macro, so the 16-bit PNG is used for the relief.
- Cedar: the all-procedural version looked like cardboard. Now the shape is built in code and the grain comes from a CC0 photo texture, recoloured to cedar.
- Textures are not in git. Get them again from Poly Haven into `tex/cc0`: `dark_rock_02` 4K (diff jpg, rough jpg, disp jpg and png), `rough_wood` 2K (diff, disp jpg).

Frames shown, and why they differ from "100, 230, 360, 570": 360 is the spray in the new timeline and has its own test step.
In its place: S5 glass (frame 276), plus S3 saffron (frame 175) and one extra cedar close-up.

| Item | Fix brief | Now | Why |
|---|---|---|---|
| Crocus | (-.48,-.20) | standing (-.60,0), open bloom (-.62,-.05), threads around (-.46,-.22) | bloom covered the threads in the macro |
| Cedar | not given | (.52,.05), .44 long | neroli hid it |
| S3 saffron light | 8 deg | 17 deg | tested at 640 px: at 8 deg a ridge shadow covers most of the threads |
| S9 sun against the 8 deg arc | sun partly behind the bottle | holds only near one camera angle | a fixed sun slides about 8 deg across the frame, the bottle is about 4 deg wide. Suggest a 2 to 3 deg arc |

Checks on the six 1080p stills (40 samples): nothing clipped (no pixel above 250), 1 to 11 percent below 8. The whole cap is in frame in S2 and S9.
OCR reads "Saffron Dusk Parfum | 50ml" in S9, "Saffron Dusk" in S2 and "CLEAN PERFUMERY" in S5. It misreads "SECRET ALCHEMIST"; by eye it is correct.
Render time per still: 160 to 300 s with 2 of 4 cores, two at a time. Not the film estimate; that has its own step.
Known weak points: threads are a little thick and even; steep rock faces are smooth; the flower ink is rough in the S5 macro;
the dip tube runs behind the printed stem and is hard to see; the pump under the cap is still the old black one (spray step).

## Spray test (S6, frames 313-420)
Approved before this: the Step A look, and a hero arc of 2-3 degrees instead of 8 (S9).
- Pump rebuilt from an official photo with the cap off (product page image 2, `ref/02_pump.jpg`, not in git): gloss black, collar, sleeve, actuator.
  The brief says "white or clear" and "follow product_ref"; the photo shows black, so it is black. The orifice is not visible in the photo, so its size and height are a guess.
- `mist.py`: 12,000 droplets, fixed seed 613, drawn with motion blur and focus blur, then added to the render in linear light. `spray.py`: scene, cap, press, notes, focus. `spray_all.sh`: all renders, restartable.
- Two versions: 1 = dark beam, 2 = violet sunset. Same droplets, camera and notes.
- `check_notes.py` found the saffron thread inside the glass from frame 381; its path was moved to the front of the bottle. Now nothing touches on any frame.

| What | Brief | Used | Why |
|---|---|---|---|
| Beam aim | x 0.18 | x 0.24 | the beam covers the cloud, and all three notes cross it |
| f-stop | 2.8 | 0.95 in scene units | the bottle is built at 1 unit = 12 cm; 2.8 would keep everything sharp |
| Background | dark wet rock | an extra rock wall behind, only in version 1 | the island has nothing tall enough behind the nozzle |
| Note size | - | thread 0.21 H, petal 0.155 H, shaving about 0.2 H | readable at this distance; larger than life |
| Notes in x 660-1260 | yes | up to about x 1355 | closer would hit the bottle |
| Focus | rack through the notes 362-392 | droplets sharp to 362, then petal, then shaving by 392 | the thread is "near, soft" in the brief; focusing on it turned the mist into a blur |
| Cap lift | leaves 317-334 | 0.68 H, last seen at 328 | the first try (0.80 H) was gone by 325 |

Results at 640x360, frames 346-370: version 1 background mean 10/255 (target below 40), brightest droplet never below 228 (target 200).
Version 2 background mean is 100/255, so it misses the dark target by design. No single-frame jumps in either. No droplet passes in front of the glass. The cap returns to exactly 0 at 414.
1080p stills, 28 samples, 2 of 4 cores each: version 1 about 260 s a frame, version 2 about 135 s.
Weak points: the petal is plain and pale; the thread is very dark in version 1; the rock wall is only in this shot; the droplets are not reflected in the glass.
DECIDED by the client: version 1 (dark beam) is final.

## Full low-res preview with sound (Step B timeline)
Run order: `movie_all.sh 640 10` (all shots, restartable; S6 is reused from `out/spray/v1_640`), `movie.py MASK 640 16`, `sound.py`, `movie_post.py 640`. Checks: `check_film.py SHOT STEP`, `tile.py`, `try.sh`.
Files: `movie.py` (cameras, lights, motion per shot), `impact.py` (cedar, chips, dust), `movie_post.py` (joins, text, line-to-horizon, end-card dim), `sound.py` (cue table, mix).

| What | Brief | Used | Why |
|---|---|---|---|
| S1 to S2 | line to horizon | S1 goes black under the line by 49, the line stands alone, then the world fades up | a plain dissolve showed two bottles at once |
| S2 end | push down to saffron | last 14 frames push toward the flowers | brief gives only the main move |
| S3 | one thread sharp | one new thread falls onto the pile, 145-188 | gives the shot an action |
| S5 end | tilt up to cap | tilt in the last 13 frames, light drops 62% | leads into the dark S6 |
| S7/S8 camera | (.3,-3.2,.18) to (.3,0,.3) | (.62,-4.25,.30) to (.27,0,.40) | the cap was cropped and the bottle sat outside x 660 |
| Cedar | settles by 462 | settled by 461; top piece thrown 0.30 H high | the break was hidden behind the neroli |
| Chips | 30-60 | 45, plus 2 that land in open water and make the rings | rings were hidden behind the rock |
| S9 arc | 8 deg | 2 deg, 4.28 to 2.28 | approved: 2-3 deg. The sun slides behind the cap |
| S8 to S9 | sun position | sun matches in x, not in height | low camera and hero camera see the horizon at different heights |
| Neroli bud | - | turned on its side | end-on it looked like a white ball |

Checks on the MP4: 720 frames, 30.0 s, 24 fps, 640x360. No single-frame jumps outside the cuts. Text inside x 660-1260. Nothing touches the bottle in S3, S4, S7; no keys on bottle parts there.
Sound: -18.5 LUFS, -2.0 dBTP. All built in code, nothing sampled; measured, not heard. Silence 480-508 is about 23 dB under the hero music. The atomizer must still be replaced by a CC0 or own recording (brief).
Open points: frames 1-3 are almost black; label is dark in S6; dust is subtle; gap in height at the S8/S9 cut; S7 cedar reaches about x 1420.
WAITING FOR: OK on the preview. Next step: time one 1080p test frame per shot type and give the total estimate.

## One-take version (client: "make the transitions cinematic, it should not feel like separate scenes")
`path.py` is now the only camera from frame 49: six flights (118-160, 186-232, 250-278, 298-326, 410-436, 500-546) join the shots. Neighbouring set-ups are both rendered on that path and mixed for about 12 frames (`BLEND`), so only the light changes. No cuts are left. This replaces the brief's hard cuts and the round-to-round cut S4/S5.
Also: the cedar block now starts higher (it hung in view before falling); one sun for S8 and S9; two CC0 recordings in the mix (spray, wood crack); soft air under each flight.
Checked: bottle not moved and not touched in S4 and S7; nothing nearer than 0.70 H to the lens in S3, S5, S7. Joined film checked: 720 frames, 30.0 s, no single-frame jump anywhere, no cuts, -18.5 LUFS, sound on its frames. S6 frames 326-409 are the approved ones.
APPROVED by the client ("go ahead, in HD, use Mixkit for the sound effects").

## Final render in HD: in progress
- `final.py [1920 SPP NOISE]`: one command that starts or resumes; chunks of 24 frames, 4 workers, broken frames are made again, progress in `out/movie/1920/progress.json`. 798 frames in all (720 + 78 for the overlaps).
- One 1920 px test frame per shot type is being timed at 48 samples; first numbers on 4 cores: S1 55 s, S2 121 s.
- `movie_post.py`: faint plum haze over the opening, because 21 frames were below the QC limit of 8/255 (darkest frame now 11).
- `qc.py FILE OUT`: format, black frames, flicker plot, loudness, label OCR, contact sheet, 9:16 crops. Tried on the 640 preview. The spike at 401 is the cap coming down, as planned.
- `sound.py`: recordings in `tex/mixkit/` named after the cue replace the built sound (names are in the file header); without them the approved mix is unchanged, sample for sample.
- Mixkit refuses automated downloads (bot check), so the client has to download the files. Not worked around. -14 LUFS needs 10 dB of limiting on the wood crack: lower the crack before the final master.
### Timing, one 1920 px frame per shot type (4 cores)
| Shot | 48 samples | 24 samples |
|---|---|---|
| S1 | 55 s | - |
| S2 | 121 s | - |
| S3 | 220 s | 103 s |
| S4 | 198 s | 105 s |
| S5 | 149 s | - |
| S6 spray | 167 s | - |
| S7 | 118 s | 66 s |
| S9 | 105 s | 59 s |

48 samples: about 31 h, over the 20 h limit. 24 samples: about 16-18 h; mean difference 0.8 to 1.8 of 255, no difference seen side by side. Chosen: 24 samples, noise threshold 0.02 (brief), OpenImageDenoise, seed 7.
STARTED: `python scripts/final.py 1920 24 .02`. The same command resumes it. Still to check on the first chunks: shimmer in motion.
CLIENT OK (30 Dec): HD clip f49-108 approved, let the render finish. No jumps found in the first chunks; 9 more frames viewed, clean.
FINAL MASTER: `LUFS=-14 CEIL=-2.5 CRACK=-6.5 python scripts/sound.py` (crack at -6: limiter 5.4 dB instead of 10.2; built sounds, measured, not heard). Set again after the Mixkit files are in.
AFTER THE LAST FRAME: `movie.py MASK 1920 16`, sound master, `movie_post.py 1920` -> `out/movie/saffron_dusk_30s_1080p.mp4`, `qc.py`, `check_film.py` for S3 S4 S6 S7.


## FINISHED (31 Dec)
All 798 frames rendered, no broken frame. `out/movie/saffron_dusk_30s_1080p.mp4`: 720 frames, 30.00 s, -14.0 LUFS, -2.4 dBTP. Results and open points: `saffron_dusk/QC_REPORT.md`.
New: `check_spray.py` (touch test for S6), `save_blend.py SHOT FRAME OUT.blend` (one shot as a .blend; S6 with `SAVE=file check_spray.py`).
Open: Mixkit sounds not received (swap = `sound.py` + `movie_post.py 1920`, no new render); a 9:16 version needs its own framing in S5 and S7.
