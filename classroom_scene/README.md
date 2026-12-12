# Classroom window scene (Blender 5.3, headless bpy)

10 s, 1920x1080, 24 fps. A boy sits at the last-row window desk in a dark, blue, cinematic classroom; a cloudy, green world outside.

| File | What it does |
|---|---|
| `classroom_set.blend` | Generated scene: room, windows, curtains (breeze), desks, fans (rotating), outside foliage (Geometry Nodes leaf cards), sky, lights, haze volume, dust, camera moves |
| `scripts/build_room.py` | Builds the whole set from scratch: `python build_room.py out.blend` |
| `scripts/render_still.py` | `python render_still.py -- scene.blend CYCLES|BLENDER_EEVEE frame percent out.png samples` |
| `scripts/post.py` | Finishing: blue-teal grade, bloom, light flare streak, chromatic aberration, vignette, film grain |
| `scripts/clay_wire.py` + `scripts/wipe.py` | 9-10 s viewport wipe: clay + wireframe of the same frames, left-to-right scan line |
| `scripts/inspect_glb.py` | Step 1 report for the character GLB (scale, rig, shape keys, materials, normals) |
| `scripts/look_out.py` | Test camera looking out of the window |

Shots: 1-48 empty-room push-in from back-left (hard cut) / 49-96 boy seated, near profile / 97-192 slow orbit to three-quarter / 193-216 pull back wide / 217-240 viewport wipe.

Character: **not imported yet**. The GLB on Drive is 60 MB and the Drive connector stops at 10 MB. `HERO_Anchor` (seat centre) and `HERO_HeadTarget` (eye height 1.24 m) mark where he goes.

Python deps: `pip install bpy==5.3.1 numpy pillow` (Python 3.13).
