"""Gate 2: can asset stills (front / three-quarter / macro) on a dark studio, to compare with
assets/can_reference.png.   usage: python3 scripts/test_can.py [front|tq|macro|all] [width] [samples]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib.common import *
from lib import can as CAN, lighting as LGT, render as RND

view = sys.argv[1] if len(sys.argv) > 1 else 'front'
W = int(sys.argv[2]) if len(sys.argv) > 2 else 540
SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 48

scene = reset()
can = CAN.build_can()
c = coll('COL_Studio')
# glossy black table with a few drops, like the reference
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=3)
floor = obj_from_bm('floor', bm, c)
m, n, l, b, out = new_mat('MAT_Floor'); sset(b, Base_Color=(0.006, 0.004, 0.01, 1), Roughness=0.12)
floor.data.materials.append(m)
LGT.dusk_world(scene, strength=0.25)
rig = LGT.can_rig(c, key=8.0, strip=4.5, rim=11.0, fill=1.0)
views = dict(front=(85, (0, -0.50, 0.072), (0, 0, 0.068), (9, 16)),
             tq=(85, (0.20, -0.36, 0.30), (0, 0, 0.085), (9, 16)),
             macro=(100, (0.03, -0.20, 0.100), (0.002, 0, 0.097), (16, 9)))
todo = list(views) if view == 'all' else [view]
for v in todo:
    lens, loc, tgt, asp = views[v]
    cam, t, f = LGT.camera('CAM_' + v, lens, c, fstop=8 if v != 'macro' else 4)
    cam.location = loc; t.location = tgt
    f.location = (tgt[0], -CAN.R_BODY, tgt[2])
    scene.camera = cam
    res = (W, int(W * asp[1] / asp[0])) if asp[0] < asp[1] else (int(W * 16 / 9) if False else W, int(W * asp[1] / asp[0]))
    RND.setup_render(scene, res, samples=SPP, motion_blur=False)
    RND.setup_compositor(scene, glare=0.12)
    CAN.set_condensation(can, 1.0, float(os.environ.get('MIST', 1.0 if v == 'macro' else 0.3)))
    scene.render.filepath = P('work', 'can_%s.png' % v)
    t0 = time.time(); bpy.ops.render.render(write_still=True)
    print('RENDERED', v, res, SPP, 'spp', '%.1fs' % (time.time() - t0), flush=True)
