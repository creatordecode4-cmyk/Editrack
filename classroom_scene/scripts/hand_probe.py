"""Probe the left hand mesh in rest pose: vertex stats along the hand bone + ortho renders of the hand."""
import bpy, sys, math
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
body = [o for o in s.objects if o.type == 'MESH' and o.vertex_groups.get('hand.L')][0]
rig = [o for o in s.objects if o.type == 'ARMATURE'][0]
for o in s.objects:
    if o.type == 'ARMATURE': o.data.pose_position = 'REST'
b = rig.data.bones['hand.L']; fa = rig.data.bones['forearm.L']
hw = rig.matrix_world @ b.head_local; tw = rig.matrix_world @ b.tail_local
print('hand bone head', tuple(round(v,4) for v in hw), 'tail', tuple(round(v,4) for v in tw), 'len', round((tw-hw).length,4))
print('forearm head', tuple(round(v,4) for v in rig.matrix_world @ fa.head_local))
gi = body.vertex_groups['hand.L'].index
mw = body.matrix_world
pts = []
for v in body.data.vertices:
    for g in v.groups:
        if g.group == gi and g.weight > 0.5: pts.append(mw @ v.co)
P = np.array([tuple(p) for p in pts]); print('hand verts', len(P))
ax = (tw - hw).normalized(); ax = np.array(tuple(ax))
t = (P - np.array(tuple(hw))) @ ax
print('t range', t.min().round(4), t.max().round(4)); print('t hist', np.histogram(t, 12))
print('bbox', P.min(0).round(4), P.max(0).round(4))
# ortho renders of the hand
c = P.mean(0); cv = Vector(tuple(c))
cd = bpy.data.cameras.new('hc'); cd.type = 'ORTHO'; cd.ortho_scale = 0.26
cam = bpy.data.objects.new('hc', cd); s.collection.objects.link(cam); s.camera = cam
s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x = s.render.resolution_y = 512; s.render.resolution_percentage = 100
s.frame_set(1)
for o in s.objects:
    if o.type == 'MESH' and o != body: o.hide_render = True
for n, d in (('front', (0,-1,0)), ('side', (1,0,0)), ('top', (0,0,1))):
    cam.location = cv + Vector(d) * 1.0
    cam.rotation_euler = (cv - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{a[1]}_{n}.png'; bpy.ops.render.render(write_still=True)
