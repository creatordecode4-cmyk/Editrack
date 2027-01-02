# Sneaker ad VFX: rules for every step

Role: senior VFX artist editing a sneaker ad with Blender and code.

## Rules
- Final video: 1080x1920, 30 fps, 1433 frames, about 47.8 s.
- **This is a Reel. Keep ALL text inside x 80-960, y 270-1250.** The app's buttons and caption cover the rest.
- Timeline, output frames <- source seconds:

| Part | Output frames | Source | Notes |
|---|---|---|---|
| A | 0-120 | first frame of the approved phone shot, held 4 s | Mia's messages as glass notifications |
| B | 120-225 | 0.0-3.5 | normal speed, no cards, no text |
| C | 225-375 | freeze at 3.5 | Sam's introduction, comic-book style, 5 s |
| D | 375-516 | 3.5-8.2 | |
| E | 516-816 | freeze at 8.2 | 3D shoe sequence |
| F | 816-1373 | 8.2-26.77 | |
| G | 1373-1433 | last frame held | |

- **No added sound effects anywhere in this ad** (user's rule): no buzz, pop, whoosh, hits, rips or paper sounds. Only the original video's own sound; voice and music come later.
- No Apple, WhatsApp or other brand logos.
- Accent colour: shoe blue, sampled from `assets/shoe_sheet.png`: **#1A5194** (lightning bolt).
- Render one still first, look at it, fix it, then animate.
- Tell the user the render time before any long render.
- Never say something is finished without opening the rendered frames.

## Files
- `assets/ad.mp4`: 718x1280, 30 fps, 803 frames (0-802), 26.77 s, AAC stereo 44.1 kHz
- `assets/phone_sheet.png`, `assets/shoe_sheet.png`: 1344x756 reference sheets
- `frames/source/`: source frames at 0.0 s (0), 3.5 s (105), 8.2 s (246)
- `models/phone.blend`, `models/phone.glb`: finished phone, 71 x 147 x 8 mm body, real-world scale, upright, screen facing -Y
- `models/shoe.blend`: the sneaker, 300 mm long, seven separate layers; final images in `renders/shoe/final/`
- **Never push the video, images, frames, models or renders to GitHub** (user's decision, the repo is public). `assets/`, `frames/`, `models/`, `renders/` and `.venv/` are git-ignored. Only code and rules go to git.

## Tools
- Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Blender: `bpy` through `.venv/bin/python`, Cycles CPU, low samples + OpenImageDenoise
- OpenCV for tracking (optical flow works; CSRT and KCF are not in this build), ffmpeg for editing and sound
- Checks: `scripts/check_blender.py OUT.png`, `scripts/check_tracking.py`

## Technical notes
- Frame ranges are end-exclusive: A is frames 0-119, B starts at 120. Lengths 120+105+150+141+300+557+60 = 1433. No slow motion anywhere.
- Source 0.0-4.9 s always comes from the approved phone shot, full 1080x1920 version (`renders/table/####.png`), not the raw video and not the zoomed crop. Output 120-184 uses `renders/wake/` instead (same shot, even motion).
- Source frame = seconds x 30. Last source frame is 802.
- 718x1280 is not exactly 9:16. Scale to cover and crop, do not stretch:
  `scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920`
- Both sheets have a sparkle watermark at bottom right. Keep it out of textures.

## Phone
- Rebuild: `scripts/phone_textures.py`, then `scripts/build_phone.py`. Sheet: `scripts/render_phone_sheet.py renders/phone 1 64`, then `scripts/compose_phone_sheet.py renders/phone OUT.png`
- Change the screen: replace the image in the node `SCREEN_IMAGE` of `MAT_Screen_Emission` (1290x2812). It is packed in the .blend.
- Link the `PHONE` collection or move `PHONE_ROOT` to animate. Real scale is small: set camera clip start to 0.01 or less.
- Use 64+ samples: glass and lenses speckle below about 24. View transform: Standard.
- CPU render time at 64 samples: about 70-80 s for a 1350x1000 glass view.

## Phone on the bedside table (source frames 0-147, the shot cuts at 148)
- **Status: approved by the user (full 1080x1920 version).**
- Order: `track_table.py`, `solve_camera.py`, `smooth_camera.py` (-> `frames/a/camera.npz`), `refine_slide.py` (-> `offset.npy`), then `render_table_phone.py 48 FRAMES`, `comp_table_phone.py FRAMES` (-> `renders/table/####.png`), `clip_table_phone.py` (-> both MP4s in `renders/`). The render skips finished frames, so rerun it to resume. Needs source frames in `frames/a/%04d.png`.
- World: metres, origin at the table's front-right corner, X right, Y back, Z up. Scale from the 11 cm clock.
- Frames 0-67 step unevenly (2, 1, 1, .5, .5). The camera is smoothed in that rhythm so the phone does not slide.
- Two render layers, room light and sun. Sun amount comes from the wood's brightness each frame, because sun patches move and the table is in shade by 4.8 s.
- Keep `use_persistent_data` off in `render_table_phone.py`: with it on, the phone reflects an older frame (a glint crept along its edge).
- Check the phone against the clock dial and the wood, never the shiny table edge: its highlight moves with the view.
- Render time: about 29 s at frame 0 down to 1.3 s at frame 144, about 20 min for all 148 frames.

## Parts A, B, C (output frames 0-374)
- **Status: v2 APPROVED by the user. Locked, never change it again. The final film uses `part_ABC_0-375_v2`.**
- **Locked versions: `renders/approved/part_ABC_0-375_v1/` and `_v2/`** (MP4, all 375 PNG frames, WAV, SHA256SUMS; immutable). Never change or overwrite them. Use the newest approved one for the final film. A new version gets a new folder (`_v3`).
- Order: `smooth_wake.py` (-> `renders/wake/`), `notify.py`, `comic_art.py` (artwork), `render_abc.py 4` (-> `renders/abc_v2/####.png`, skips finished frames, so rerun it to resume; about 3 min), `sound_abc.py` (-> `renders/abc.wav`), `clip_abc.py` (-> `renders/abc_0-375_v2.mp4`). After a change, delete the affected frames first.
- Checks: `check_abc.py 1 2 3 4 5 6` (sections can run at the same time: joins, notifications, wake-up motion, face/edge/halo, flashing, sound), `check_notify.py`, `check_part_c.py LOCAL_FRAMES` (safe area, face, boxes clear of each other, the title and the strip's words). Then look at the frames.
- Sound: A and C are digital silence, B is the ad's own sound with a 15 ms fade at each end. Nothing else.
- Part A: no bounce, no spring, nothing flies out of the phone, never more than two pills. The old pill starts to rise 3 frames before the next one, so the texts never cross. "You're late." starts at 84, is fully visible to 112, gone by 119; 84 px bold. Reflection: mirrored, wider than the glass, no outline, no readable text, faint.
- Part B: the footage moves 1, 1, .5, .5, 2 in every 5 frames up to source frame 65. `smooth_wake.py` plays 4 originals and makes 1 new frame (half way between two originals). Where the flow is not sure (fast hand, behind the clock) the spot comes whole from one original, never a mix: mixing gives a ghost hand.
- Part C: local frame = output - 225. Spread 0-16, letters 16/24/32, panels 38/44/50, strip 54-72, boxes 70/82/94, hold 106-130, page turn 130-148. Graphics on twos; Sam, camera, spread, yellow paper and page turn on ones. `cam(l)` holds all camera moves (Sam 1.30 -> 1.37; fixed point AX, AY).
- Sam keeps the photo look: ink outline and light dots in the shadows only. Ink lines wobble (3 drawings, every 2 frames, about 1 px) only in the hold; the cutout edge itself never moves. The yellow paper hides his lower edge.
- Page turn: ONE sheet, left to right. Where it has gone, show the real picture at the same scale and never the cutout: that is what prevents a halo. First and last frame equal `renders/table/0105.png`, which is also the first frame of part D.
- Cutout of Sam: `cut_sam.py` -> `frames/c/sam.npy`, `clean.png`.
- SVG artwork goes through `svg.py` (Chromium). Fonts: Inter (system), Anton and Bangers (OFL, npm `@fontsource/...`, converted to `assets/fonts/*.ttf` with fontTools). Caption boxes: Bangers 79, capitals 57 px high.

## Shoe (`models/shoe.blend`)
- **Status: model built, waiting for the user's approval. Model only, no animation yet.** Do not start part E until told.
- Order: `shoe_refs.py` (crops of the sheet -> `frames/shoe/`), `shoe_trace.py` (outlines), `build_shoe.py` (-> `models/shoe.blend`, about 35 s), `render_shoe.py BLEND OUTDIR SAMPLES SCALE THREADS VIEWS`, `compose_shoe.py RENDERDIR OUTDIR`. Checks: `shoe_pass1.py OUTDIR` (outline over the sheet), `check_shoe.py OUT.png` (layers, size, outline of the finished file).
- Where things are: `shoe_geo.py` base surfaces (table K = shape of the upper), `shoe_fit.py` fits K to seams seen in both the side and the top view, `shoe_parts.py` every piece, `shoe_tread.py` outsole pattern, `shoe_mats.py` textures and materials, `shoe_bl.py` cameras and lights.
- Real scale: 300 mm long. X 0 = toe, Y- = the side in the sheet's side view, Z up, ground 0. Toe-left view: camera looks along +Y.
- Layers: collections `SHOE_laces, _tongue, _upper, _insole, _midsole, _strip, _outsole`, each with an empty `PART_...`. Move the empties to open the shoe; `SHOE_ROOT` moves all of it. Heights that read well apart (mm): laces 124, tongue 84, upper 42, insole 2, midsole -44, strip -71, outsole -98.
- Blender's mesh check deletes faces with a doubled corner: never write a triangle as a quad.
- phi jumps from 1 to 0 at the toe tip: average differences, never phi itself.
- Shadow: rendered apart (shoe as holdout), so the background stays pure white.
- The sheet draws the outsole as the other foot's. The tread follows this shoe's real outline; mirror the render to compare it with the sheet.
- White leather on pure white needs the shadow and a darker label; keep the top light low.
