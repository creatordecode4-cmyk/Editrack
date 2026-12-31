# India Chip Lab (Editrack)

A watch-only 3D world where AI characters will try to build an AI chip in India. No player, no score.

**Now: Step 1.** One realistic research lab, one mannequin that walks between machines. He follows a fixed round of six machines; no AI decides anything yet.

| Step | What | Status |
|---|---|---|
| 1 | One lab, one walking character | built |
| 2 | Claude makes that character's decisions | next |
| 3 | Four characters talk and work together | later |
| 4 | Other places, India map, full mission | later |

## Run it
`cd web && python3 -m http.server 8000`, then open `http://localhost:8000`. No build step, no API key.

## Layout
- `web/js/main.js` loop, stations, HUD. `world.js` light, materials, doors. `human.js` animation, planted feet. `nav.js` path finding. `cams.js` cameras. `screens.js` monitor pictures.
- `tools/` rebuilds the assets: `build_mannequin.py` (character), `lab_build.py` (room, light bake; needs `bpy`), `pack_web.mjs` (compression), `make_sky.py`.

## Facts and assumptions
- Whiteboard text comes from the supplied file `india-minerals-and-chip-labs.md`.
- Machine shapes are simplified. Numbers on screens and labels (vacuum, temperature, shift chart, SEM booking) are illustrative, not measured.
- Sun path assumes Bengaluru in late December.

See `CREDITS.md` for licences.
