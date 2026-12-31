# India Chip Lab (Editrack)

A watch-only 3D world where AI characters will try to build an AI chip in India. No player, no score.

**Now: Step 2.** One lab, one mannequin. Press "Claude run shuru karo" and Claude makes his decisions through the viewer's own Claude account; `web/js/rules.js` decides what succeeds. Without a run he follows a fixed round of six machines with no AI.

| Step | What | Status |
|---|---|---|
| 1 | One lab, one walking character | built |
| 2 | Claude makes that character's decisions; storage rack, Walk mode, India mineral map | built, waiting for approval |
| 3 | Four characters talk and work together | next |
| 4 | Other places, full mission | later |

## Run it
`cd web && python3 -m http.server 8000`, then open `http://localhost:8000`. No build step, no API key. Live runs need the page to be opened as a Claude artifact (it uses `claude.use('sample')`); replay, rack, Walk mode and map work anywhere.

## Layout
- `web/js/main.js` loop, stations, HUD. `world.js` light, materials, doors. `human.js` animation, planted feet. `nav.js` path finding. `cams.js` cameras. `screens.js` monitor pictures.
- Step 2: `rules.js` world engine (seeded dice, no AI), `brain.js` question to Claude and the hard limit of 15 calls per run, `run.js` acts a decision out and replays saved runs, `store.js` saved runs, `ui.js` panels, `items.js` and `rack.js` the 30 samples, `map.js` India map.
- `data/india-minerals-and-chip-labs.md` is the source for the map; `tools/build_minerals.py` and `tools/build_india_map.py` build its data, `docs/MAP_CHECKLIST.md` compares file and map.
- `tools/` rebuilds the assets: `build_mannequin.py` (character), `lab_build.py` (room, light bake; needs `bpy`), `pack_web.mjs` (compression), `make_sky.py`.

## Facts and assumptions
- Whiteboard text comes from the supplied file `india-minerals-and-chip-labs.md`.
- Machine shapes are simplified. Numbers on screens and labels (vacuum, temperature, shift chart, SEM booking) are illustrative, not measured.
- Success chances, prices, delivery days, stock and starting purity in a run are assumptions, not measurements. Items marked as inferred in `items.js` are a reading of the source file, not its words.
- Map markers are state-level and approximate; the outline follows India's official claim but is not certified by the Survey of India.
- Sun path assumes Bengaluru in late December.

See `CREDITS.md` for licences.
