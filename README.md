# River Logistics Yard

Original 200 x 200 m first-person map for mobile browsers. Three.js + Vite, modelled with headless Blender (`bpy`).

**Status: stage 2 of 4, detailed modelling.** Instancing, LODs and mesh compression are in. No textures, KTX2 or baked light yet.

![Top-down plan](docs/stage2/00-plan.jpg)
![Aerial view](docs/stage2/01-aerial-reference-angle.jpg)

| Command | What it does |
|---|---|
| `uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python bpy==5.3.1` | Installs Blender as a Python module |
| `npm install` | Installs Three.js and Vite |
| `npm run model` | Builds and compresses `src/assets/map.glb`, `src/assets/collision.glb` and `src/layout.json` |
| `npm run dev` / `npm run build` | Runs or builds the game |
| `npm run test:map` | A bot walks every lane, checks every room is reachable, and measures sight lines |
| `npm run build && npm run test:budget` | Worst draw calls and triangles over the whole map, High and Low |
| `npm run build:single && npm run test:touch` | One-file build, then real touch input on an emulated phone |
| `npm run build && npm run shots` | Retakes `docs/stage2` screenshots |

Layout lives in `blender/yard.py` (metres, z up), building and site details in `blender/detail.py`, repeated props with their LODs in `blender/assets.py`.
