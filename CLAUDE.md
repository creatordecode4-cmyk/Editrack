# Sneaker ad VFX: rules for every step

Role: senior VFX artist editing a sneaker ad with Blender and code.

## Rules
- Final video: 1080x1920, 30 fps, 1325 frames, about 44.2 s.
- Timeline, output frames <- source seconds:

| Part | Output frames | Source | Notes |
|---|---|---|---|
| A | 0-90 | 0.0-1.2 | slowed to 0.4x |
| B | 90-159 | 1.2-3.5 | |
| C | 159-267 | freeze at 3.5 | Sam's introduction |
| D | 267-408 | 3.5-8.2 | |
| E | 408-708 | freeze at 8.2 | 3D shoe sequence |
| F | 708-1265 | 8.2-26.77 | |
| G | 1265-1325 | last frame held | |

- No Apple, WhatsApp or other brand logos.
- Accent colour: shoe blue, sampled from `assets/shoe_sheet.png`: **#1A5194** (lightning bolt).
- Render one still first, look at it, fix it, then animate.
- Tell the user the render time before any long render.
- Never say something is finished without opening the rendered frames.

## Files
- `assets/ad.mp4`: 718x1280, 30 fps, 803 frames (0-802), 26.77 s, AAC stereo 44.1 kHz
- `assets/phone_sheet.png`, `assets/shoe_sheet.png`: 1344x756 reference sheets
- `frames/source/`: source frames at 0.0 s (0), 3.5 s (105), 8.2 s (246)
- `assets/`, `frames/`, `renders/` and `.venv/` are not in git: the GitHub repo is public.

## Tools
- Setup: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
- Blender: `bpy` through `.venv/bin/python`, Cycles CPU, low samples + OpenImageDenoise
- OpenCV for tracking (optical flow works; CSRT and KCF are not in this build), ffmpeg for editing and sound
- Checks: `scripts/check_blender.py OUT.png`, `scripts/check_tracking.py`

## Technical notes
- Frame ranges are end-exclusive: A is frames 0-89, B starts at 90. Lengths 90+69+108+141+300+557+60 = 1325.
- Source frame = seconds x 30. Last source frame is 802.
- 718x1280 is not exactly 9:16. Scale to cover and crop, do not stretch:
  `scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920`
- Both sheets have a sparkle watermark at bottom right. Keep it out of textures.
