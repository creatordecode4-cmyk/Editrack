# River Logistics Yard

Original 200 x 200 m first-person map for mobile browsers. Three.js + Vite, modelled with headless Blender (`bpy`).

**Status: stage 1 of 4, grey-box.** No textures, baked light, LODs or KTX2 yet.

![Top-down plan](docs/stage1/00-plan.jpg)
![Aerial view](docs/stage1/01-aerial-reference-angle.jpg)

| Command | What it does |
|---|---|
| `uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python bpy==5.3.1` | Installs Blender as a Python module |
| `npm install` | Installs Three.js and Vite |
| `npm run model` | Builds `src/assets/greybox.glb` and `src/layout.json` from `blender/yard.py` |
| `npm run dev` / `npm run build` | Runs or builds the game |
| `npm run test:map` | A bot walks every lane, checks every room is reachable, and measures sight lines |
| `npm run build:single && npm run test:touch` | One-file build, then real touch input on an emulated phone |
| `npm run build && npm run shots` | Retakes `docs/stage1` screenshots |

All sizes and positions live in `blender/yard.py` (metres, z up).
