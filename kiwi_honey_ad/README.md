# KIWI Kisan Window: 40 s honey ad (Blender, Cycles)

16:9, 30 fps, 1200 frames. Final target: 1280x720, 28 samples (CPU). Current stage: **640x360 animatic (step 3), waiting for approval before the final render**.

| Step | Script |
|---|---|
| 0. Download CC0 assets (Poly Haven) | `python scripts/00_fetch_assets.py` |
| 1. Flatten the real label from the supplied photo | `python scripts/01_label.py <jar_image> textures` |
| 2. Cut the label art into pop-up layers | `python scripts/02_label_layers.py textures` |
| 3. Build and render one shot | `python scripts/03_shots.py <1-8> 960 540 56 out/S1.png` |
| 4. Grade and text for stills | `python scripts/04_text.py <clean_dir> <out_dir>` |
| 5. Animate and render a shot (skips finished frames, so it can resume) | `python scripts/05_animate.py <1-8> 1280 720 28 frames/S1` |
| 6. Synthesise the soundtrack | `python scripts/06_sound.py audio [vo.wav]` |
| 7. Grade, text animation, encode | `python scripts/07_comp.py frames 1280 720 audio/mix.wav out.mp4` |

Voice-over timing: `VO_SHEET.md`.

- Rendering: Python 3.11, `pip install bpy "numpy<2" pillow`. Image steps, in a separate environment: `pip install opencv-python-headless pillow numpy`.
- `scripts/kiwi_lib.py` holds the jar, honey, lid, comb, bee, stump, ribbon, dipper and stripe cut-out. Units are metres; the jar is 11 cm tall.
- Label text is never redrawn. The small corner hidden by the comb in the photo is filled with plain label colour.
- Third-party: Poly Haven models, HDRI and bark texture (CC0); Poppins font (OFL, see `fonts/`).
