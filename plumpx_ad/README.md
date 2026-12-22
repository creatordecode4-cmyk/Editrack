# PlumpX Serum 3D ad (Blender, headless bpy)

BE CLINICAL "PlumpX Serum" product commercial, built only with Python scripts. Brief: `ref/PlumpX_3D_ad_prompt.md`. Reference photo: `ref/plumpx_reference.png`.

## Run

```bash
pip install bpy pillow            # bpy 5.3.1 used here (Python 3.13)
python3 scripts/01_model.py       # label texture + bottle  -> blend/01_model.blend
python3 scripts/02_scene.py       # set, props, lights, cameras -> blend/02_scene.blend
scripts/render_lookdev.sh         # phase A stills -> stills/
python3 scripts/03_anim.py        # all nine shots animated -> blend/03_anim.blend

# phase B animatic (about 35 min on 4 CPU cores)
python3 scripts/04_render.py shots --tag animatic --res 480 270 --samples 8
python3 scripts/05_overlay.py overlays --tag animatic --res 960 540
python3 scripts/05_overlay.py build --tag animatic --res 960 540 --crf 20 --out "$PWD/out/plumpx_animatic.mp4"

# phase C final (960x540 at 24 samples, upscaled to 1920x1080; about 30 s a frame, 7 h on 4 CPU cores)
python3 scripts/04_render.py shots --tag final --res 960 540 --samples 24
python3 scripts/05_overlay.py overlays --tag final --res 1920 1080
python3 scripts/05_overlay.py build --tag final --res 1920 1080 --crf 16 --sharpen --out "$PWD/out/plumpx_final.mp4"
```

A render that stops can be started again with the same command: frames already on disk are skipped.

Swap the bottle top with one word: `BOTTLE_TOP = "dropper"` or `"pump"` at the top of `scripts/01_model.py`.

## Layout

| Path | What |
|---|---|
| `scripts/common.py` | paths, 10x scale constant, lathe/sweep mesh helpers, clear-material helpers |
| `scripts/01_model.py` | 4096 px label (Pillow) and the bottle, dropper and pump variants |
| `scripts/02_scene.py` | podium, wet floor, glass slab with serum, gel spheres, ingredients, lights, cameras |
| `scripts/03_anim.py` | the 864-frame timeline: bottle, dropper, cameras, drop and crown splash, ribbon, ripples, bouncing spheres |
| `scripts/04_render.py` | still renders, per-shot frame renders into `frames/<tag>/s1..s9/`, single-frame probes |
| `scripts/05_overlay.py` | animated 2D text (Pillow), grade, grain and H.264 encode (ffmpeg), contact sheet |
| `stills/` | phase A look-dev stills, phase B contact sheet |
| `animatic/` | phase B animatic MP4 |
| `fonts/` | Cormorant Garamond and Playfair Display (Google Fonts, OFL licence files included) |

`blend/`, `frames/` and `out/` are not committed: the scripts rebuild them.

## Shots (24 fps)

| Shot | Frames | Seconds | Content | Text |
|---|---|---|---|---|
| 1 | 1-96 | 0-4 | fade in, bottle on podium, push-in | none |
| 2 | 97-168 | 4-7 | bottle rises and tilts 12 degrees, ring ripple, spheres start to move | Skin loses volume with time. |
| 3 | 169-264 | 7-11 | macro glide: shoulder, BE CLINICAL, PlumpX Serum | 1.3% Hyaluronic Acid |
| 4 | 265-360 | 11-15 | spheres drop and bounce, one swells, rice and licorice pass the lens | 12% Pro-Xylane · Licorice Root · Purple Rice |
| 5 | 361-456 | 15-19 | dropper unscrews and lifts, one drop falls, crown splash | Instant plump. 24-hour hydration. |
| 6 | 457-552 | 19-23 | serum ribbon around the spinning bottle, dropper screws back, white flash | none |
| 7 | 553-672 | 23-28 | clean backdrop, bottle on the right third | 24.3% / 31.3% / in 4 weeks* and the footnote |
| 8 | 673-816 | 28-34 | bottle lands on the podium, ripple | end card |
| 9 | 817-864 | 34-36 | fade to black | BE CLINICAL |

## Status

Phase A (look-dev), phase B (animatic) and phase C (final) are done.

- **Final picture (silent):** `final/plumpx_serum_ad_1080p.mp4`: 1920x1080, H.264, yuv420p, 24 fps, 864 frames, 36.0 s, CRF 21 (17 MB).
- **Master:** the build step writes `out/plumpx_final.mp4` at CRF 16 (about 235 MB because of the film grain). It is larger than GitHub's 100 MB file limit, so it is not in the repo; rebuild it with the phase C commands above.
- **Sound:** `SFX_cue_sheet.md` lists every cue with its time and frame.
- **Checks run on the final file:** `ffprobe` (size, frame count, duration), one frame per shot in `stills/C1_final_contact_sheet.jpg`, a filmstrip of every 12th frame read for spelling and for text over the bottle, and a per-frame brightness scan (jumps only at the fades, the cuts and the white flash; no flicker inside a shot).

### Known weak points

- Rendered at 960x540 with 24 samples and upscaled 2x: fine label text and the pipette are softer than a native 1080p render would be.
- Shot 4: the rice and licorice pass out of focus in the foreground, so their surface detail hardly reads; the props thin out in the last second of the shot.
- Shot 6: the serum ribbon still reads a little like glass rather than a thick gel.
- Shot 5: the crown splash is a shaped mesh, not a fluid simulation; it holds up at speed, less so frame by frame.
- Caustics are faked with a light texture; there is no volumetric haze.

### Deviations from the brief

- The gel spheres swing in arcs instead of a full orbit (the glass slab is in the way).
- Shot 5: the dropper swings out to the left so the drop falls over clean backdrop.
- Shot 4 copy is on two lines: `12% Pro-Xylane ·` / `Licorice Root · Purple Rice`.
- Hero shots are at f/5.6 to f/8 instead of f/2.8 to f/4, to keep the whole label sharp.
- The macro shot is at f/14 (brief: f/4 to f/5.6) for the same reason. Shot 4 uses a 40 mm lens and shots 5 and 6 a 65 mm lens (brief: 85 to 100 mm), to fit the floor action and the splash in frame.
- The pump variant of the bottle is built (`BOTTLE_TOP = "pump"`) but was never rendered.
- The CRF 16 master is delivered as a rebuildable file; the copy in the repo is CRF 21.

## Sound (stage 6)

```bash
pip install numpy scipy soundfile pyloudnorm
python3 scripts/06_sound.py fetch     # downloads the Mixkit effects and music into audio/mixkit (not in git)
python3 scripts/06_sound.py build     # stems and mixes in out/, two MP4s in final/, SFX_cue_sheet_built.md
```

| File | What |
|---|---|
| `final/plumpx_serum_ad_1080p_sound.mp4` | picture + voice + effects + music: -14.0 LUFS, peak -1.9 dBFS (measured on the MP4) |
| `final/plumpx_serum_ad_1080p_sfx_music.mp4` | picture + effects + music, no voice: -18.0 LUFS, peak -2.0 dBFS |
| `final/plumpx_serum_ad_1080p.mp4` | silent picture (unchanged; the two files above copy its video stream bit for bit) |
| `VO_script.md` | the voice-over script and how it was produced |
| `SFX_cue_sheet_built.md` | every sound as placed: time, level, Mixkit id and title |
| `SFX_cue_sheet.md` | the original plan the sound was built from |
| `audio/vo/` | the eight generated voice lines |

- Effects: 22 Mixkit sounds, 81 placements (water, glass, soft air; no synth). Each is aligned by its peak
  or onset to the animation frame. Music: Mixkit "Forest Mist Whispers" (Alejandro Magaña), ducked 8 dB under the voice.
- Levels: voice -16 LUFS, effects stem about 12 LU under it, music about 11.5 LU under it, limiter 1.6 dB at most.
- Checked by measurement only (loudness, peaks, cue timing, voice gaps). Nobody has listened to the mix yet:
  the sounds were chosen from titles and waveform measurements, so a listen on headphones and a phone is the next check.
- The spoken words were not verified by a reliable speech recogniser (the offline one available here is too
  rough to confirm the brand name and the numbers).
- Licence: the Mixkit files are used under Mixkit's free licences and are not redistributed here as files.
  Read the licence on each item's Mixkit page before running this as a paid ad.
