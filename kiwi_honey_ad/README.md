# KIWI Kisan Window: 40 s honey ad (Blender, Cycles)

16:9, 30 fps, 1200 frames. **Finished film: `KIWI_Honey_Ad_40s_1280x720.mp4`** (1280x720, 28 samples, Cycles CPU, H.264 + AAC, -14.1 LUFS, no voice-over yet).

| Step | Script |
|---|---|
| 0. Download CC0 assets (Poly Haven) | `python scripts/00_fetch_assets.py` |
| 1. Flatten the real label from the supplied photo | `python scripts/01_label.py <jar_image> textures` |
| 2. Cut the label art into pop-up layers | `python scripts/02_label_layers.py textures` |
| 3. Build and render one shot | `python scripts/03_shots.py <1-8> 960 540 56 out/S1.png` |
| 4. Grade and text for stills | `python scripts/04_text.py <clean_dir> <out_dir>` |
| 5. Animate and render a shot (skips finished frames, so it can resume) | `python scripts/05_animate.py <1-8> 1280 720 28 frames/S1` |
| 5b. Render the whole film in resumable chunks and save each block to `final_blocks/` | `bash scripts/08_final.sh <work_dir> 110` |
| 5c. Render the honey and leaf wipes (30 frames each) | `python scripts/09_wipes.py <honey\|leaf> 1280 720 24 frames/W_honey` (or `frames/W_leaf`) |
| 6. Make the soundtrack (synthesised music, recorded Mixkit effects) | `python scripts/06_sound.py audio [vo.wav] --mixkit <folder>` (without `--mixkit`: synthesised effects) |
| 7. Grade, text animation, encode | `python scripts/07_comp.py frames 1280 720 audio/mix.wav out.mp4` |

Voice-over timing: `VO_SHEET.md`.

- Rendering: Python 3.11, `pip install bpy "numpy<2" pillow`. Image steps, in a separate environment: `pip install opencv-python-headless pillow numpy`.
- `scripts/kiwi_lib.py` holds the jar, honey, lid, comb, bee, stump, ribbon, dipper and stripe cut-out. Units are metres; the jar is 11 cm tall.
- One `.blend` per shot (textures packed): `python scripts/05_animate.py <1-8> 1280 720 28 frames/S1 --frames 0-0 --blend S1.blend`. The files are 27-83 MB each, so they are not kept in git.
- Transitions (all in `07_comp.py`): through the drop (4 s), whip pan (9 s), tiger-stripe shadows (14 s), jar match push (19 s), tilt up the jar (25 s), honey wipe (29 s), leaf wipe (35 s).
- Bee (shot 2): jointed body, hover, landing, wing fold and take-off, animated in `05_animate.py`.
- `final_blocks/` holds every rendered frame as near-lossless clips, before transitions, grade and text (the two wipes are not included; re-render them with step 5c). Get PNGs back: `ffmpeg -i S1_0000.mp4 -start_number 0 f%04d.png`.
- Label text is never redrawn. The small corner hidden by the comb in the photo is filled with plain label colour.
- Sound effects: Mixkit, under the Mixkit Sound Effects Free License (free in commercial ads, raw files may not be passed on). The raw files are therefore not in this repo; ids and names are listed in `scripts/mixkit_sfx.py`. Do not register the ad's soundtrack on a rights management service such as Content ID.
- Third-party: Poly Haven models, HDRI and bark texture (CC0); Poppins font (OFL, see `fonts/`).
