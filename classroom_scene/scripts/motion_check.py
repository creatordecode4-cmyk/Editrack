"""Measure how far curtain and hair vertices travel between frames (is the motion visible?)."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); s = bpy.context.scene
body = bpy.data.objects['CHR_Boy']; gi = body.vertex_groups['MASK_Hair'].index
w = np.zeros(len(body.data.vertices))
for v in body.data.vertices:
    for g in v.groups:
        if g.group == gi: w[v.index] = g.weight
FR = (60, 72, 84, 96, 108, 120)
def pos(ob, f, nobreeze=False):
    if nobreeze:
        for m in ob.modifiers:
            if m.name.startswith('Hair'): m.show_render = m.show_viewport = False
    s.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
    c = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    if nobreeze:
        for m in ob.modifiers: m.show_render = m.show_viewport = True
    M = np.array(ob.matrix_world); return c @ M[:3, :3].T + M[:3, 3]
for n in ('SET_Curtain_A1',):
    ob = bpy.data.objects[n]; p = [pos(ob, f) for f in FR]
    d = [np.linalg.norm(p[i + 1] - p[i], axis=1) for i in range(len(FR) - 1)]
    print('>', n, 'per 0.5 s mm: mean', [round(x.mean() * 1000, 1) for x in d], 'p99', [round(np.percentile(x, 99) * 1000, 1) for x in d])
hair = w > 0.5
off = [np.linalg.norm(pos(body, f) - pos(body, f, True), axis=1)[hair] for f in FR]
print('> hair breeze offset mm: mean', [round(x.mean() * 1000, 1) for x in off], 'p99', [round(np.percentile(x, 99) * 1000, 1) for x in off])
p = [pos(body, f) for f in FR]
d = [np.linalg.norm(p[i + 1] - p[i], axis=1)[hair] for i in range(len(FR) - 1)]
print('> hair motion per 0.5 s mm (incl. breathing): mean', [round(x.mean() * 1000, 1) for x in d], 'p99', [round(np.percentile(x, 99) * 1000, 1) for x in d])
