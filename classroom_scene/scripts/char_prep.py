"""Prepare the Tripo GLB character: clean, scale to 1.778 m, decimate, rig, weights, blink shape key,
eye/skin/hair masks. Usage: python char_prep.py -- char.glb out_char.blend
Model faces -Y, Z up, 1.0 m tall on import. Landmarks were measured from mesh slices + ortho face render.
"""
import bpy, bmesh, sys, math, time
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
GLB, OUT = a[0], a[1]
H = 1.778
t0 = time.time()
def log(*x): print(f'[{time.time() - t0:6.1f}s]', *x, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
body = [o for o in bpy.data.objects if o.type == 'MESH'][0]
body.name = 'CHR_Boy'; body.data.name = 'CHR_Boy_Mesh'
bpy.context.view_layer.objects.active = body; body.select_set(True)

# 1) merge UV-seam splits (fixes the 294k non-manifold edges), scale to 5'10"
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
bm.to_mesh(body.data); bm.free()
body.scale = (H, H, H); bpy.ops.object.transform_apply(scale=True)
log('merged + scaled', len(body.data.vertices))

# 2) decimate 2.0M -> ~300k faces (keeps UVs; render & rig friendly)
dec = body.modifiers.new('Decimate', 'DECIMATE'); dec.ratio = 0.15; dec.use_collapse_triangulate = False
bpy.ops.object.modifier_apply(modifier=dec.name)
bpy.ops.object.shade_smooth()
log('decimated faces', len(body.data.polygons))

S = lambda x, y, z: Vector((x * H, y * H, z * H))
# 3) armature (A-pose, measured joint positions, model units * H)
arm_d = bpy.data.armatures.new('RIG_Boy'); rig = bpy.data.objects.new('RIG_Boy', arm_d)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
eb = arm_d.edit_bones
def bone(name, h, t, parent=None, connect=False, roll=0.0):
    b = eb.new(name); b.head = S(*h); b.tail = S(*t); b.roll = roll
    if parent: b.parent = eb[parent]; b.use_connect = connect
    return b
bone('root', (0, 0.0, 0.0), (0, 0.10, 0.0))
bone('hips', (0, -0.01, 0.49), (0, -0.01, 0.56), 'root')
bone('spine', (0, -0.01, 0.56), (0, -0.005, 0.66), 'hips', True)
bone('chest', (0, -0.005, 0.66), (0, 0.0, 0.78), 'spine', True)
bone('neck', (0, 0.0, 0.80), (0, -0.008, 0.86), 'chest')
bone('head', (0, -0.008, 0.86), (0, -0.008, 1.0), 'neck', True)
for sd, sx in (('L', 1), ('R', -1)):
    bone(f'shoulder.{sd}', (0.03 * sx, 0.0, 0.79), (0.13 * sx, 0.005, 0.775), 'chest')
    bone(f"upper_arm.{sd}", (0.13 * sx, 0.005, 0.775), (0.195 * sx, -0.0056, 0.64), f'shoulder.{sd}', True)
    bone(f"forearm.{sd}", (0.195 * sx, -0.0056, 0.64), (0.2503 * sx, -0.0422, 0.5146), f'upper_arm.{sd}', True)
    bone(f"hand.{sd}", (0.2503 * sx, -0.0422, 0.5146), (0.2784 * sx, -0.0647, 0.4471), f'forearm.{sd}', True)
    bone(f'thigh.{sd}', (0.085 * sx, -0.01, 0.49), (0.08 * sx, -0.005, 0.28), 'hips')
    bone(f'shin.{sd}', (0.08 * sx, -0.005, 0.28), (0.085 * sx, 0.05, 0.07), f'thigh.{sd}', True)
    bone(f'foot.{sd}', (0.085 * sx, 0.05, 0.07), (0.095 * sx, -0.05, 0.02), f'shin.{sd}', True)
# consistent rolls so IK bends the right way
bpy.ops.armature.select_all(action='SELECT'); bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
bpy.ops.object.mode_set(mode='OBJECT')
log('armature bones', len(arm_d.bones))

# 4) weights via a watertight voxel proxy, transferred to the real mesh
bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); bpy.context.view_layer.objects.active = body
bpy.ops.object.duplicate(); proxy = bpy.context.active_object; proxy.name = 'PROXY'
for md in list(proxy.modifiers): proxy.modifiers.remove(md)
rm = proxy.modifiers.new('Remesh', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.012
bpy.ops.object.modifier_apply(modifier=rm.name)
log('proxy verts', len(proxy.data.vertices))
bpy.ops.object.select_all(action='DESELECT'); proxy.select_set(True); rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
ng = len(proxy.vertex_groups); empty = 0
if ng:
    w = np.zeros(len(proxy.data.vertices))
    for v in proxy.data.vertices:
        w[v.index] = sum(g.weight for g in v.groups)
    empty = int((w < 1e-4).sum())
log('proxy groups', ng, 'unweighted proxy verts', empty)
if ng == 0 or empty > 0.02 * len(proxy.data.vertices):
    log('bone heat failed -> envelope weights')
    for vg in list(proxy.vertex_groups): proxy.vertex_groups.remove(vg)
    bpy.ops.object.select_all(action='DESELECT'); proxy.select_set(True); rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')
# transfer
for bn in arm_d.bones: body.vertex_groups.new(name=bn.name)
dt = body.modifiers.new('WeightXfer', 'DATA_TRANSFER'); dt.object = proxy
dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.context.view_layer.objects.active = body
bpy.ops.object.modifier_apply(modifier=dt.name)
bpy.data.objects.remove(proxy)
# ---- weight clean-up: no bone may influence verts far from it; fill empties from nearest neighbour
from mathutils.kdtree import KDTree
from mathutils.geometry import intersect_point_line
bones = {b.name: (b.head_local.copy(), b.tail_local.copy()) for b in arm_d.bones}
REACH = {'hand': 0.13, 'forearm': 0.16, 'upper_arm': 0.17, 'shoulder': 0.2, 'shin': 0.17, 'foot': 0.15, 'thigh': 0.24,
         'head': 0.26, 'neck': 0.18, 'chest': 0.36, 'spine': 0.36, 'hips': 0.36, 'root': 0.0}
gidx = {vg.name: vg.index for vg in body.vertex_groups}
inv = {i: n for n, i in gidx.items()}
removed = 0
for v in body.data.vertices:
    for g in list(v.groups):
        n = inv[g.group]
        if n not in bones: continue
        h, t = bones[n]
        pt, fac = intersect_point_line(v.co, h, t); fac = min(max(fac, 0), 1)
        d = (v.co - (h + (t - h) * fac)).length
        if d > REACH[n.split('.')[0]] * 1.0 and g.weight > 0:
            body.vertex_groups[n].remove([v.index]); removed += 1
tot = np.zeros(len(body.data.vertices))
for v in body.data.vertices:
    tot[v.index] = sum(g.weight for g in v.groups if inv[g.group] in bones)
kd = KDTree(int((tot > 0.05).sum()))
for v in body.data.vertices:
    if tot[v.index] > 0.05: kd.insert(v.co, v.index)
kd.balance()
filled = 0
for v in body.data.vertices:
    if tot[v.index] <= 0.05:
        co_, j, d = kd.find(v.co)
        for g in body.data.vertices[j].groups:
            n = inv[g.group]
            if n in bones: body.vertex_groups[n].add([v.index], g.weight, 'REPLACE')
        filled += 1
bpy.context.view_layer.objects.active = body
bpy.ops.object.mode_set(mode='WEIGHT_PAINT')
for n in bones:
    if n == 'root': continue
    body.vertex_groups.active_index = gidx[n]
    bpy.ops.object.vertex_group_smooth(group_select_mode='ACTIVE', factor=0.5, repeat=3, expand=0.0)
bpy.ops.object.mode_set(mode='OBJECT')
# limit to 4 bone influences + normalize (bone groups only; MASK_* groups untouched)
for v in body.data.vertices:
    gs = sorted([(g.weight, inv[g.group]) for g in v.groups if inv[g.group] in bones], reverse=True)
    keep, drop = gs[:4], gs[4:]
    for w_, n in drop: body.vertex_groups[n].remove([v.index])
    tw = sum(w_ for w_, n in keep)
    if tw > 0:
        for w_, n in keep: body.vertex_groups[n].add([v.index], w_ / tw, 'REPLACE')
log('weights cleaned: removed', removed, 'filled', filled)
body.parent = rig
am = body.modifiers.new('Armature', 'ARMATURE'); am.object = rig
log('weights transferred')

# 5) masks: eyes (catch-light), hair (breeze), skin handled in shader
co = np.array([v.co[:] for v in body.data.vertices]); nrm = np.array([v.normal[:] for v in body.data.vertices])
EYES = {'R': (-0.0227 * H, 0.8973 * H), 'L': (0.0257 * H, 0.8993 * H)}
front = (co[:, 1] < -0.04 * H) & (nrm[:, 1] < -0.3)
eye_w = np.zeros(len(co))
for k, (ex, ez) in EYES.items():
    d = np.sqrt(((co[:, 0] - ex) / (0.010 * H)) ** 2 + ((co[:, 2] - ez) / (0.0042 * H)) ** 2)
    eye_w = np.maximum(eye_w, np.clip(1.25 - d, 0, 1) * front)
vg = body.vertex_groups.new(name='MASK_Eyes')
for i in np.nonzero(eye_w > 0.01)[0]: vg.add([int(i)], float(eye_w[i]), 'REPLACE')
# eye mask as colour attribute for the shader
attr = body.data.color_attributes.new('eye_mask', 'FLOAT_COLOR', 'POINT')
for i, wv in enumerate(eye_w): attr.data[i].color = (wv, wv, wv, 1)
# hair: above the brow line or the back/top of the head; weight grows towards the outside
hz0 = 0.915 * H
hair = (co[:, 2] > hz0) | ((co[:, 2] > 0.875 * H) & (co[:, 1] > 0.0))
hw = np.clip((co[:, 2] - 0.875 * H) / (0.12 * H), 0, 1) * hair
vgh = body.vertex_groups.new(name='MASK_Hair')
for i in np.nonzero(hw > 0.01)[0]: vgh.add([int(i)], float(hw[i]), 'REPLACE')
log('eye verts', int((eye_w > 0.01).sum()), 'hair verts', int((hw > 0.01).sum()))

# 6) blink shape key: upper lid slides down over the eye, lower lid rises a bit
body.shape_key_add(name='Basis')
sk = body.shape_key_add(name='Blink')
for k, (ex, ez) in EYES.items():
    for i in np.nonzero(front)[0]:
        x, y, z = co[i]
        dx = (x - ex) / (0.0125 * H)
        if abs(dx) > 1.0: continue
        wx = (1 - dx * dx)
        up = (z - ez) / H
        if 0.0 <= up < 0.0075:           # upper lid band -> down to the lower lid line
            f = wx * (1 - up / 0.0075) ** 0.5
            sk.data[int(i)].co.z = z - f * (up + 0.0018) * H
            sk.data[int(i)].co.y = y - 0.0012 * H * f   # slight bulge over the eyeball
        elif -0.0035 < up < 0.0:         # lower lid rises a little
            f = wx * (1 + up / 0.0035)
            sk.data[int(i)].co.z = z + f * 0.0009 * H
log('blink shape key ready')

# 7) materials: skin SSS by colour mask, micro bump, eye catch-light coat
mat = body.data.materials[0]; mat.name = 'MAT_Boy'
nt = mat.node_tree; P = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'][0]
tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE' and 'basecolor' in n.image.name][0]
# lift baked shadows slightly, keep identity
cc = nt.nodes.new('ShaderNodeBrightContrast'); cc.inputs['Bright'].default_value = 0.04; cc.inputs['Contrast'].default_value = -0.02
nt.links.new(tex.outputs['Color'], cc.inputs['Color']); nt.links.new(cc.outputs['Color'], P.inputs['Base Color'])
# skin mask: warm hue, mid value, some saturation
hsv = nt.nodes.new('ShaderNodeSeparateColor'); hsv.mode = 'HSV'
nt.links.new(tex.outputs['Color'], hsv.inputs['Color'])
def band(src, lo, hi, soft):
    m1 = nt.nodes.new('ShaderNodeMapRange'); m1.inputs['From Min'].default_value = lo - soft; m1.inputs['From Max'].default_value = lo
    m2 = nt.nodes.new('ShaderNodeMapRange'); m2.inputs['From Min'].default_value = hi + soft; m2.inputs['From Max'].default_value = hi
    nt.links.new(src, m1.inputs['Value']); nt.links.new(src, m2.inputs['Value'])
    mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'
    nt.links.new(m1.outputs['Result'], mm.inputs[0]); nt.links.new(m2.outputs['Result'], mm.inputs[1])
    return mm.outputs['Value']
hue = band(hsv.outputs['Red'], 0.015, 0.11, 0.03)
sat = band(hsv.outputs['Green'], 0.25, 0.75, 0.1)
val = band(hsv.outputs['Blue'], 0.18, 0.95, 0.08)
m_a = nt.nodes.new('ShaderNodeMath'); m_a.operation = 'MULTIPLY'; nt.links.new(hue, m_a.inputs[0]); nt.links.new(sat, m_a.inputs[1])
m_b = nt.nodes.new('ShaderNodeMath'); m_b.operation = 'MULTIPLY'; nt.links.new(m_a.outputs['Value'], m_b.inputs[0]); nt.links.new(val, m_b.inputs[1])
skin = nt.nodes.new('ShaderNodeMath'); skin.operation = 'MULTIPLY'; skin.inputs[1].default_value = 0.35
nt.links.new(m_b.outputs['Value'], skin.inputs[0]); nt.links.new(skin.outputs['Value'], P.inputs['Subsurface Weight'])
P.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2); P.inputs['Subsurface Scale'].default_value = 0.012
# eye catch-light: glossy coat only on the eyes
ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'eye_mask'
sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(ca.outputs['Color'], sep.inputs['Color'])
nt.links.new(sep.outputs['Red'], P.inputs['Coat Weight'])
P.inputs['Coat Roughness'].default_value = 0.02; P.inputs['Coat IOR'].default_value = 1.38
# skin micro-detail bump mixed with the existing normal map
nm_node = [n for n in nt.nodes if n.type == 'NORMAL_MAP']
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.0005
nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
if nm_node: nt.links.new(nm_node[0].outputs['Normal'], bp.inputs['Normal'])
nt.links.new(bp.outputs['Normal'], P.inputs['Normal'])
mat.surface_render_method = 'DITHERED'
log('materials ok')

bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
log('SAVED', OUT)
