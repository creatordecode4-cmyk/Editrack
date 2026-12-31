# India Chip Lab (Editrack)

A watch-only 3D world where AI characters will try to build an AI chip in India. No player, no score.

**Now: Step 4, place 1 of 5: the silica mine.** The lab (Bengaluru) and the mine (Shankargarh, UP). Only one is in memory at a time. Tap a place on the India map, or a person's name, to go there. Characters travel too: 10 hours and money.

Team: Arya (Lead Scientist), Kiran (Mining Engineer), Noor (Chip Designer), Jas (Fab Engineer). Press "Team run shuru karo": one Claude call per round, through the viewer's own Claude account, decides for all four. Each has a private section in that question (own memory, what they saw, what they were told). `web/js/rules.js` decides what succeeds. At most 20 calls per run, the last one writes the report. Replays use no calls. Without a run they follow a fixed round and no AI is used.

| Step | What | Status |
|---|---|---|
| 1 | One lab, one walking character | built |
| 2 | Claude makes that character's decisions; storage rack, Walk mode, India mineral map | built |
| 3 | Four characters talk and work together | built |
| 4 | Other places, full mission | mine built, waiting for approval; purification plant, cleanroom fab, power plant, control room, three modes and final report later |

## Run it
`cd web && python3 -m http.server 8000`, then open `http://localhost:8000`. No build step, no API key. Live runs need the page to be opened as a Claude artifact (it uses `claude.use('sample')`); replay, rack, Walk mode and map work anywhere.

## Layout
- `web/js/main.js` loop, stations, HUD. `world.js` light, materials, doors. `human.js` animation, planted feet. `nav.js` path finding. `cams.js` cameras. `screens.js` monitor pictures.
- Step 2: `rules.js` world engine (seeded dice, no AI), `brain.js` question to Claude and the hard limit of 20 calls per run, `run.js` acts a decision out and replays saved runs, `store.js` saved runs, `ui.js` panels, `items.js` and `rack.js` the 30 samples, `map.js` India map.
- Step 3: `crew.js` who they are, `actor.js` body and traffic (who waits for whom), `tall.js` where cameras must not go, events and the visitor's message in `run.js`. `?team=2` or `?team=3` runs a smaller team.
- Step 4: `places.js` list of places, their limits, facts and assumptions, and one path finder for all; `mine.js` the mine scene; `mine_*.py`/`mine_pack.mjs` in `tools/` rebuild it (`mine_model` shapes, `mine_build` + `mine_bake` light, `mine_cards` far plants, `mine_sky`, `mine_pack`).
- `data/india-minerals-and-chip-labs.md` is the source for the map; `tools/build_minerals.py` and `tools/build_india_map.py` build its data, `docs/MAP_CHECKLIST.md` compares file and map.
- `tools/` rebuilds the assets: `build_mannequin.py` (character), `lab_build.py` (room, light bake; needs `bpy`), `pack_web.mjs` (compression), `make_sky.py`.

## Facts and assumptions
- Whiteboard text comes from the supplied file `india-minerals-and-chip-labs.md`.
- Machine shapes are simplified. Numbers on screens and labels (vacuum, temperature, shift chart, SEM booking) are illustrative, not measured.
- Success chances, prices, delivery days, stock and starting purity in a run are assumptions, not measurements. Items marked as inferred in `items.js` are a reading of the source file, not its words.
- One question to one model plays all four minds. Their knowledge is kept in separate sections and the model is told not to mix them; that separation is an instruction, not a technical wall.
- Names, natures, event effects and who hears what are made up for this simulation.
- Map markers are state-level and approximate; the outline follows India's official claim but is not certified by the Survey of India.
- Shankargarh is a real silica sand belt; the layout, machines, tonnes, purity after washing, travel time, truck days and costs of the mine are assumptions. The route on the map is a straight line, not a road.
- Sun path assumes Bengaluru in late December.

See `CREDITS.md` for licences.
