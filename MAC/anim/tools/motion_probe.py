"""Phase 6 physics probe: build one shot (no render) and record the world position of every moving object,
plus the camera, for every frame of the shot. Writes JSON {name: [[f, x, y, z, scale_max], ...]} and the camera.

python3 anim/tools/motion_probe.py --shot 9 --out probe_s09.json
Objects whose position never moves more than 0.5 mm are dropped. Geometry-node motion (points inside one mesh)
is not seen here; those effects are checked from their code (see PROGRESS.md, Phase 6 physics).
"""
import argparse
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bpy  # noqa: E402
import lib  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--shot", type=int, required=True)
ap.add_argument("--out", required=True)
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)

mod = importlib.import_module(f"shots.s{a.shot:02d}")
ctx = lib.open_base()
start, end, _ = lib.SHOT_TABLE[a.shot]
mod.build(ctx)
sc = bpy.context.scene
cands = [o for o in sc.objects if o.type in {"MESH", "CURVE", "CAMERA", "EMPTY", "META"}]
tr = {o.name: [] for o in cands}
for f in range(start, end):
    sc.frame_set(f)
    for o in cands:
        m = o.matrix_world
        t = m.translation
        tr[o.name].append([f, round(t.x, 6), round(t.y, 6), round(t.z, 6), round(max(m.to_scale()), 6)])
keep = {}
for n, rows in tr.items():
    xs = [r[1:4] for r in rows]
    span = max(max(c[i] for c in xs) - min(c[i] for c in xs) for i in range(3))
    sspan = max(r[4] for r in rows) - min(r[4] for r in rows)
    if span > 5e-4 or sspan > 1e-4 or n == sc.camera.name:
        keep[n] = rows
json.dump(dict(shot=a.shot, start=start, end=end, camera=sc.camera.name,
               lens=sc.camera.data.lens, objects=keep), open(a.out, "w"))
print("PROBE_DONE", a.shot, len(keep), "moving objects of", len(cands))
