# PlumpX Serum 3D ad (Blender, headless bpy)

BE CLINICAL "PlumpX Serum" product commercial, built only with Python scripts. Brief: `ref/PlumpX_3D_ad_prompt.md`. Reference photo: `ref/plumpx_reference.png`.

## Run

```bash
pip install bpy pillow            # bpy 5.3.1 used here (Python 3.13)
python3 scripts/01_model.py       # label texture + bottle  -> blend/01_model.blend
python3 scripts/02_scene.py       # set, props, lights, cameras -> blend/02_scene.blend
scripts/render_lookdev.sh         # phase A stills -> stills/
```

Swap the bottle top with one word: `BOTTLE_TOP = "dropper"` or `"pump"` at the top of `scripts/01_model.py`.

## Layout

| Path | What |
|---|---|
| `scripts/common.py` | paths, 10x scale constant, lathe/sweep mesh helpers, clear-material helpers |
| `scripts/01_model.py` | 4096 px label (Pillow) and the bottle, dropper and pump variants |
| `scripts/02_scene.py` | podium, wet floor, glass slab with serum, gel spheres, ingredients, lights, cameras |
| `scripts/04_render.py` | still renders (per-shot frame renders arrive with phase B) |
| `scripts/05_overlay.py` | grade (ffmpeg), end-card text overlay, side-by-side with the photo |
| `stills/` | phase A look-dev stills |
| `fonts/` | Cormorant Garamond and Playfair Display (Google Fonts, OFL licence files included) |

`blend/` and `frames/` are not committed: the scripts rebuild them in a few seconds.

## Status

Phase A (look-dev) done. Phase B (animatic) and C (final render) wait for approval. `03_anim.py` is written in phase B.
