"""2D map of the left hand mesh (rest pose) in the bone frame: t along the bone, w across the palm, n palm normal."""
import bpy, sys
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
body = [o for o in s.objects if o.type == 'MESH' and o.vertex_groups.get('hand.L')][0]
rig = [o for o in s.objects if o.type == 'ARMATURE'][0]
b = rig.data.bones['hand.L']
M = rig.matrix_world @ b.matrix_local          # bone frame in world: columns X,Y(bone axis),Z
Mi = M.inverted()
gi = body.vertex_groups['hand.L'].index
mw = body.matrix_world
idx, L = [], []
for v in body.data.vertices:
    for g in v.groups:
        if g.group == gi and g.weight > 0.5:
            idx.append(v.index); L.append(tuple(Mi @ (mw @ v.co)))
L = np.array(L)       # x, y(t), z in bone space
print('n', len(L)); print('y range', L[:,1].min().round(3), L[:,1].max().round(3))
tips = L[L[:,1] > L[:,1].max() - 0.02]; base = L[(L[:,1] > 0.03) & (L[:,1] < 0.06)]
print('tip mean x z', tips[:,0].mean().round(4), tips[:,2].mean().round(4), 'base mean x z', base[:,0].mean().round(4), base[:,2].mean().round(4))
for name, (i, j) in (('x_y', (0, 1)), ('z_y', (2, 1)), ('x_z', (0, 2))):
    im = Image.new('RGB', (500, 500), 'white'); d = ImageDraw.Draw(im)
    for p in L:
        u = 250 + p[i] * 2200; vv = 480 - p[j] * 2200 if j == 1 else 250 - p[j] * 2200
        d.point((u, vv), fill='black')
    d.text((5, 5), name, fill='red'); im.save(f'{a[1]}_{name}.png')
np.save(a[1] + '_pts.npy', L); np.save(a[1] + '_idx.npy', np.array(idx))
