# KIWI Kisan Window: 40 s honey ad (Blender, Cycles)

16:9, 30 fps, 1200 frames. Current stage: **8 style-frame stills (step 2), waiting for approval** (see `stills/`).

| Step | Script |
|---|---|
| 0. Download CC0 assets (Poly Haven) | `python scripts/00_fetch_assets.py` |
| 1. Flatten the real label from the supplied photo | `python scripts/01_label.py <jar_image> textures` |
| 2. Cut the label art into pop-up layers | `python scripts/02_label_layers.py textures` |
| 3. Build and render one shot | `python scripts/03_shots.py <1-8> 960 540 56 out/S1.png` |
| 4. Grade and on-screen text | `python scripts/04_text.py <clean_dir> <out_dir>` |

- Rendering: Python 3.11, `pip install bpy "numpy<2" pillow`. Image steps, in a separate environment: `pip install opencv-python-headless pillow numpy`.
- `scripts/kiwi_lib.py` holds the jar, honey, lid, comb, bee, stump, ribbon, dipper and stripe cut-out. Units are metres; the jar is 11 cm tall.
- Label text is never redrawn. The small corner hidden by the comb in the photo is filled with plain label colour.
- Third-party: Poly Haven models, HDRI and bark texture (CC0); Poppins font (OFL, see `fonts/`).
