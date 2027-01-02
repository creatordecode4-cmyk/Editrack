# Sneaker ad VFX: rules for every step

Role: senior VFX artist editing a sneaker ad with Blender and code.

## Rules
- Final video: 1080x1920, 30 fps, 1391 frames, about 46.4 s.
- Timeline, output frames <- source seconds:

| Part | Output frames | Source | Notes |
|---|---|---|---|
| A | 0-120 | first frame of the approved phone shot, held 4 s | Mia's messages as 3D cards |
| B | 120-225 | 0.0-3.5 | normal speed, no cards, no text |
| C | 225-333 | freeze at 3.5 | Sam's introduction |
| D | 333-474 | 3.5-8.2 | |
| E | 474-774 | freeze at 8.2 | 3D shoe sequence |
| F | 774-1331 | 8.2-26.77 | |
| G | 1331-1391 | last frame held | |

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
- **Never push the video, images, frames, models or renders to GitHub** (user's decision, the repo is public). `assets/`, `frames/`, `models/`, `renders/` and `.venv/` are git-ignored. Only code and rules go to git.

## Tools
- Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Blender: `bpy` through `.venv/bin/python`, Cycles CPU, low samples + OpenImageDenoise
- OpenCV for tracking (optical flow works; CSRT and KCF are not in this build), ffmpeg for editing and sound
- Checks: `scripts/check_blender.py OUT.png`, `scripts/check_tracking.py`

## Technical notes
- Frame ranges are end-exclusive: A is frames 0-119, B starts at 120. Lengths 120+105+108+141+300+557+60 = 1391. No slow motion anywhere.
- Source 0.0-4.9 s always comes from the approved phone shot, full 1080x1920 version (`renders/table/####.png`), not the raw video and not the zoomed crop.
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

## Parts A, B, C (output frames 0-332)
- Order: `cards.py` (textures), `render_table_phone.py 48 --passes=screen --out=frames/a/phone_screen 0`, `render_cards.py 16 --threads=2 0:120:2` and `1:120:2` side by side, `comp_part_a.py 0:120`, `cut_sam.py`, `comp_part_c.py 225:333`, `sound_part1.py`, `clip_part1.py` (-> `renders/part1_0-333.mp4`), `check_part1.py`.
- All card timing, text, sizes and paths are in `scripts/cards.py`. The cards use the camera of source frame 0; the 1.04 -> 1.00 zoom is applied to the background only.
- `render_cards.py` skips finished frames. After changing `cards.py`, delete `frames/a/cards/0*` first.
- Part C look (user asked for a slightly animated introduction): letters fly in one by one, outline draws itself, sketch lines are redrawn every 3 frames, short shake when the title lands. Shoe blue only on the line under "Professionally late."
- The clock stands in front of Sam's arm: keep it in front when he scales up.
- `frames/c/clean.png` replaces only the pixels Sam hides. A wider patch shows as a smudged rim in the first frames.
- Fonts: Inter (system) and Anton (OFL). Anton comes from the npm package `@fontsource/anton`, converted to `assets/fonts/Anton-Regular.ttf` with fontTools.
- Sound is made in code; only part B uses the sound of the ad.
