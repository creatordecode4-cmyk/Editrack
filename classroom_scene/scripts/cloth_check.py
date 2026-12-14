"""Penetration check: curtain vertices (from PC2) inside any collider, per frame.
Usage: python cloth_check.py -- sim.blend pc2_dir"""
import bpy, sys, struct, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
dg = bpy.context.evaluated_depsgraph_get()
cols = []
for o in bpy.data.objects:
    if o.type == 'MESH' and any(m.type == 'COLLISION' for m in o.modifiers) and not o.name.startswith('SIM_'):
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        mw = o.matrix_world
        verts = [mw @ v.co for v in me.vertices]; polys = [list(p.vertices) for p in me.polygons]
        cols.append((o.name, BVHTree.FromPolygons(verts, polys)))
        ev.to_mesh_clear()
def read(p):
    with open(p, 'rb') as f:
        h = struct.unpack('<12siiffi', f.read(32)); nv, ns = h[2], h[5]
        return [[struct.unpack('<fff', f.read(12)) for _ in range(nv)] for _ in range(ns)]
for fn in sorted(os.listdir(a[1])):
    if not fn.endswith('.pc2'): continue
    fr = read(os.path.join(a[1], fn)); worst = {}; nbad = 0
    for i, vs in enumerate(fr):
        if i % 2: continue
        for co in vs[::3]:
            p = Vector(co)
            for n, bvh in cols:
                loc, nor, idx, d = bvh.find_nearest(p, 0.08)
                if loc is not None and (p - loc).dot(nor) < -0.004:
                    nbad += 1; dep = -(p - loc).dot(nor)
                    if dep > worst.get(n, (0,))[0]: worst[n] = (round(dep, 3), i + 1)
    print('CHECK', fn, 'inside-samples', nbad, 'worst(depth m, frame):', worst)
