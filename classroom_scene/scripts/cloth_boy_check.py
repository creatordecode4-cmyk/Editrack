import bpy, sys
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index('--')+1])
sc = bpy.context.scene
boy = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and o.parent.name == 'RIG_Boy']
print('BOY', [(o.name, len(o.data.vertices)) for o in boy])
cur = [bpy.data.objects[n] for n in ('SET_Curtain_A1','SET_Curtain_A2','SET_Curtain_B1','SET_Curtain_B2')]
for f in range(1, 241, 16):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    trees = []
    for o in boy:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = o.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])); ev.to_mesh_clear()
    out = []
    for c in cur:
        ev = c.evaluated_get(dg); mw = c.matrix_world
        vs = [mw @ v.co for v in ev.data.vertices]
        dmin = min((t.find_nearest(v, 1.0)[3] or 9) for t in trees for v in vs[::4])
        out.append((c.name[-2:], round(min(v.x for v in vs),3), round(max(v.x for v in vs),3), round(min(v.z for v in vs),3), round(dmin,3)))
    print('F', f, out, flush=True)
