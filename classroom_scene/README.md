# Classroom window scene (Blender 5.3, headless bpy)

10 s, 1920x1080, 24 fps. A boy sits at the last-row window desk in a dark, blue, cinematic classroom; a cloudy, green world outside.

| File | What it does |
|---|---|
| `classroom_set.blend` | Generated scene: room, windows, curtains (breeze), desks, fans (rotating), outside foliage (Geometry Nodes leaf cards), sky, lights, haze volume, dust, camera moves |
| `scripts/build_room.py` | Builds the whole set from scratch: `python build_room.py out.blend` |
| `scripts/render_still.py` | `python render_still.py -- scene.blend CYCLES|BLENDER_EEVEE frame percent out.png samples` |
| `scripts/render_seq.py` | Final render: one Blender process, resumable (skips frames already on disk), grades each frame with post.py. `python render_seq.py -- scene_full.blend out_dir 32 180,72,216,1-240` |
| `scripts/post.py` | Finishing: blue-teal grade, bloom, light flare streak, chromatic aberration, vignette, film grain |
| `scripts/clay_wire.py` + `scripts/wipe.py` | 9-10 s viewport wipe: clay + wireframe of the same frames, left-to-right scan line |
| `scripts/char_prep.py` | Character: imports the GLB, merges UV-seam splits, scales to 1.778 m, decimates to ~300k faces, builds the 20-bone rig, skin weights (bone heat on a voxel proxy + clean-up), blink shape key, eye/hair masks. `python char_prep.py -- char.glb char_boy.blend` |
| `scripts/boy_fix.py` | Run after char_prep (in place): wrist/hand bones moved into the mesh hand, thorn-like spikes of the scanned hair pulled back into the hair shell, and a non-plastic material (varied roughness, low cloth specular + light sheen, short-radius skin SSS, wet eyes, weave/pore micro-bump). `python boy_fix.py -- char_boy.blend` |
| `scripts/assemble.py` | Puts the boy in the room: legs relaxed and staggered, slouched lean, left elbow solved exactly onto the desk with the cheek on the palm, right forearm flat on the desk, breathing, 2 blinks, hair breeze, eye glint + window key light. Prints `EYE`, which must match `HERO_HeadTarget` in build_room.py. `python assemble.py -- classroom_set.blend char_boy.blend scene_full.blend` |
| `scripts/tex_clean.py` | Called by boy_fix.py: 2x Lanczos upscale of the base-colour atlas + unsharp; skin only (HSV mask, eroded off UV borders) is de-blotched, baked shadow/dirt evened to the local skin tone, brick-red patches calmed |
| `scripts/hair_strands.py` | Called by assemble.py: ~23k fine hair strands (Geometry Nodes, rooted on the hair vertices so they never pop) combed from the crown along the surface, coloured from the hair texture, tips fluttering on the shared wind curve. Built as thin 3-sided tubes because this headless bpy build does not render curve hair |
| `scripts/diag.py`, `scripts/quick_tex.py`, `scripts/head_cu.py` | Fast Workbench checks: 4 views of the boy + desk, and textured frames through the shot camera |
| `scripts/inspect_glb.py` | Step 1 report for the character GLB (scale, rig, shape keys, materials, normals) |
| `scripts/look_out.py` | Test camera looking out of the window |

Shots: 1-48 empty-room push-in from back-left (hard cut) / 49-96 boy seated, near profile / 97-192 slow orbit to three-quarter / 193-216 pull back wide / 217-240 viewport wipe.

Character: the GLB (Tripo AI, 60 MB) is not in the repo. Download it from the Drive folder, then run char_prep -> boy_fix -> assemble. Inspection results are in `glb_inspection_report.txt`.

Python deps: `pip install bpy==5.3.1 numpy pillow` (Python 3.13).
