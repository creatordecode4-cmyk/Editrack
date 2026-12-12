"""Curtain breeze check: per-0.5 s travel, hem billow, and how far curtain A1 reaches into the room."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); s = bpy.context.scene
def pos(ob, f):
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    c = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    M = np.array(ob.matrix_world); r = c @ M[:3, :3].T + M[:3, 3]; ob.evaluated_get(dg).to_mesh_clear(); return r
for n in ('SET_Curtain_A1', 'SET_Curtain_A2'):
    ob = bpy.data.objects[n]; FR = list(range(1, 241, 12)); P = [pos(ob, f) for f in FR]
    d = [np.linalg.norm(P[i + 1] - P[i], axis=1) for i in range(len(FR) - 1)]
    print('>', n, 'per 0.5s mm mean', [int(x.mean() * 1000) for x in d][:10], 'p99', [int(np.percentile(x, 99) * 1000) for x in d][:10])
    print('>', n, 'max x per frame', [round(p[:, 0].max(), 3) for p in P])
