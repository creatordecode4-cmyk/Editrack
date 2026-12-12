"""Fix pass on the prepared boy (run after char_prep.py, in place):
1) wrist/hand bones moved into the mesh hand (they sat ~10 cm behind it, so posed hands swung off and looked glued)
2) non-plastic material: varied roughness, low cloth specular + light sheen, softer skin SSS, hair/eye/skin zones
Usage: python boy_fix.py -- blend/char_boy.blend
"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
BL = a[0]
bpy.ops.wm.open_mainfile(filepath=BL)
body, rig = bpy.data.objects['CHR_Boy'], bpy.data.objects['RIG_Boy']
H = 1.778

# ---------- 1) rig: wrist + hand inside the mesh (measured from mesh slices, model units x H)
ELBOW = (0.195, -0.0056, 0.640)
WRIST = (0.2503, -0.0422, 0.5146)
TIP = (0.2784, -0.0647, 0.4471)
bpy.context.view_layer.objects.active = rig
for o in bpy.context.view_layer.objects: o.select_set(o == rig)
bpy.ops.object.mode_set(mode='EDIT')
eb = rig.data.edit_bones
for sd, sx in (('L', 1), ('R', -1)):
    P = lambda p: (p[0] * sx * H, p[1] * H, p[2] * H)
    eb[f'upper_arm.{sd}'].tail = P(ELBOW)
    eb[f'forearm.{sd}'].head = P(ELBOW); eb[f'forearm.{sd}'].tail = P(WRIST)
    eb[f'hand.{sd}'].head = P(WRIST); eb[f'hand.{sd}'].tail = P(TIP)
    for n in ('upper_arm', 'forearm', 'hand'):
        eb[f'{n}.{sd}'].select = True
bpy.ops.armature.select_all(action='DESELECT')
for sd in 'LR':
    for n in ('upper_arm', 'forearm', 'hand'): eb[f'{n}.{sd}'].select = True
bpy.ops.armature.calculate_roll(type='GLOBAL_NEG_Y')
bpy.ops.object.mode_set(mode='OBJECT')
print('rig fixed')

# ---------- 1b) hair: pull the thorn-like spikes of the scanned hair back into the hair shell (once per mesh)
import numpy as np
DO_SPIKES = not body.data.get('spikes_done')
from mathutils.kdtree import KDTree
me = body.data
gi = body.vertex_groups['MASK_Hair'].index
co = np.array([v.co[:] for v in me.vertices]); hw = np.zeros(len(co))
for v in me.vertices:
    for g in v.groups:
        if g.group == gi: hw[v.index] = g.weight
idx = np.where(hw > 0.05)[0] if DO_SPIKES else np.zeros(0, int)
ctr = np.array([0.0, 0.006 * H, 0.905 * H])
kd = KDTree(len(idx))
for k, i in enumerate(idx): kd.insert(co[i], k)
kd.balance()
new = co.copy(); moved = 0
for _ in range(2):                                    # two passes: tip first, then what is left of the spike body
    r = np.linalg.norm(new - ctr, axis=1)
    for i in idx:
        nb = idx[[n for (_, n, _) in kd.find_range(co[i], 0.035)]]
        env = np.percentile(r[nb], 60)
        sc = r[i] - env
        if sc > 0.004:
            d = (new[i] - ctr) / r[i]
            new[i] = ctr + d * (env + 0.004 + 0.3 * (sc - 0.004)); moved += 1
# relax the touched area so no creases remain (Laplacian on hair verts that moved, plus neighbours)
delta = np.linalg.norm(new - co, axis=1)
touched = set(np.where(delta > 1e-5)[0])
adj = {}
for e in me.edges:
    a_, b_ = e.vertices
    if a_ in touched or b_ in touched:
        adj.setdefault(a_, []).append(b_); adj.setdefault(b_, []).append(a_)
for _ in range(4):
    cur = new.copy()
    for i, nbs in adj.items():
        if hw[i] > 0.05: new[i] = 0.5 * cur[i] + 0.5 * cur[nbs].mean(0)
shift = new - co
if me.shape_keys:
    for kb in me.shape_keys.key_blocks:
        kc = np.zeros(len(co) * 3); kb.data.foreach_get('co', kc); kb.data.foreach_set('co', (kc.reshape(-1, 3) + shift).ravel())
me.vertices.foreach_set('co', new.ravel()); me.update(); me['spikes_done'] = 1
print('hair spikes flattened: vertex moves', moved, 'max shift mm', round(float(np.linalg.norm(shift, axis=1).max()) * 1000, 1))

# ---------- hair mask as a colour attribute (shader needs it)
me = body.data
gi = body.vertex_groups['MASK_Hair'].index
if 'hair_mask' in me.color_attributes: me.color_attributes.remove(me.color_attributes['hair_mask'])
ha = me.color_attributes.new('hair_mask', 'FLOAT_COLOR', 'POINT')
vals = []
for v in me.vertices:
    w = 0.0
    for g in v.groups:
        if g.group == gi: w = g.weight
    vals += [w, w, w, 1.0]
ha.data.foreach_set('color', vals)

# ---------- 2) material rebuilt from the GLB textures
mat = body.data.materials[0]; nt = mat.node_tree
imgs = {k: [n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and k in n.image.name and 'clean' not in n.image.name][0] for k in ('basecolor', '_rm', 'normal')}
# cleaned + 2x upscaled base colour (skin de-blotched, baked dirt evened out): see tex_clean.py
import os, subprocess, tempfile
if 'boy_basecolor_clean' not in bpy.data.images:
    tmp = tempfile.mkdtemp(); raw = os.path.join(tmp, 'base.png'); cln = os.path.join(tmp, 'base_clean.png')
    ob_img = imgs['basecolor']; keep = ob_img.filepath_raw, ob_img.file_format
    ob_img.filepath_raw = raw; ob_img.file_format = 'PNG'; ob_img.save(); ob_img.filepath_raw, ob_img.file_format = keep
    subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex_clean.py'), raw, cln], check=True)
    ci = bpy.data.images.load(cln); ci.name = 'boy_basecolor_clean'; ci.pack()
imgs['basecolor'] = bpy.data.images['boy_basecolor_clean']
nt.nodes.clear()
N = nt.nodes.new; L = nt.links.new
out = N('ShaderNodeOutputMaterial'); P = N('ShaderNodeBsdfPrincipled'); L(P.outputs[0], out.inputs['Surface'])
def img(k, non_color):
    t = N('ShaderNodeTexImage'); t.image = imgs[k]
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    return t
bc, rm, nm = img('basecolor', False), img('_rm', True), img('normal', True)
def math(op, x, y=None, clamp=False):
    m = N('ShaderNodeMath'); m.operation = op; m.use_clamp = clamp
    for i, v in enumerate((x, y)):
        if v is None: continue
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: L(v, m.inputs[i])
    return m.outputs[0]
def lerp(f, x, y):            # x when f=0, y when f=1 (floats)
    m = N('ShaderNodeMix'); m.data_type = 'FLOAT'; L(f, m.inputs['Factor'])
    for s, v in (('A', x), ('B', y)):
        if isinstance(v, (int, float)): m.inputs[s].default_value = v
        else: L(v, m.inputs[s])
    return m.outputs['Result']
def maprange(v, a0, a1, b0, b1):
    m = N('ShaderNodeMapRange'); L(v, m.inputs['Value'])
    for s, x in (('From Min', a0), ('From Max', a1), ('To Min', b0), ('To Max', b1)): m.inputs[s].default_value = x
    return m.outputs['Result']

# masks
hsv = N('ShaderNodeSeparateColor'); hsv.mode = 'HSV'; L(bc.outputs['Color'], hsv.inputs['Color'])
def band(src, lo, hi, soft):
    return math('MULTIPLY', maprange(src, lo - soft, lo, 0, 1), maprange(src, hi + soft, hi, 0, 1))
skin = math('MULTIPLY', math('MULTIPLY', band(hsv.outputs['Red'], 0.015, 0.11, 0.03), band(hsv.outputs['Green'], 0.25, 0.75, 0.1)),
            band(hsv.outputs['Blue'], 0.18, 0.95, 0.08))
hm = N('ShaderNodeVertexColor'); hm.layer_name = 'hair_mask'
hair = N('ShaderNodeSeparateColor'); L(hm.outputs['Color'], hair.inputs['Color']); hair = hair.outputs['Red']
skin = math('MULTIPLY', skin, math('SUBTRACT', 1.0, hair, clamp=True))
em = N('ShaderNodeVertexColor'); em.layer_name = 'eye_mask'
eye = N('ShaderNodeSeparateColor'); L(em.outputs['Color'], eye.inputs['Color']); eye = eye.outputs['Red']
cloth = math('MULTIPLY', math('SUBTRACT', 1.0, skin, clamp=True), math('SUBTRACT', 1.0, hair, clamp=True))

# base colour: very dark bake -> gentle lift, a little more on skin so the face reads (identity kept)
gam = N('ShaderNodeGamma'); gam.inputs['Gamma'].default_value = 0.86; L(bc.outputs['Color'], gam.inputs['Color'])
sk_lift = N('ShaderNodeGamma'); sk_lift.inputs['Gamma'].default_value = 0.78; L(bc.outputs['Color'], sk_lift.inputs['Color'])
# compress only the baked glossy streaks (bright parts), blacks stay black
lum = N('ShaderNodeRGBToBW'); L(gam.outputs[0], lum.inputs['Color'])
k = maprange(lum.outputs['Val'], 0.08, 0.40, 1.0, 0.64)
cl_soft = N('ShaderNodeMix'); cl_soft.data_type = 'RGBA'; cl_soft.blend_type = 'MULTIPLY'; cl_soft.inputs['Factor'].default_value = 1.0
L(gam.outputs[0], cl_soft.inputs[6]); kc = N('ShaderNodeCombineColor'); L(k, kc.inputs[0]); L(k, kc.inputs[1]); L(k, kc.inputs[2])
L(kc.outputs[0], cl_soft.inputs[7])
cl_hsv = N('ShaderNodeHueSaturation'); cl_hsv.inputs['Saturation'].default_value = 0.92; L(cl_soft.outputs[2], cl_hsv.inputs['Color'])
mixc = N('ShaderNodeMix'); mixc.data_type = 'RGBA'; L(skin, mixc.inputs['Factor'])
L(cl_hsv.outputs[0], mixc.inputs[6]); L(sk_lift.outputs[0], mixc.inputs[7])
mixh = N('ShaderNodeMix'); mixh.data_type = 'RGBA'; L(hair, mixh.inputs['Factor'])
L(mixc.outputs[2], mixh.inputs[6]); L(gam.outputs[0], mixh.inputs[7])
L(mixh.outputs[2], P.inputs['Base Color'])

# roughness: baked map remapped up, broken up with two noises, then per zone
tc = N('ShaderNodeTexCoord')
def noise(scale, detail=3, rough=0.6):
    n = N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough; L(tc.outputs['Object'], n.inputs['Vector']); return n.outputs['Fac']
sep = N('ShaderNodeSeparateColor'); L(rm.outputs['Color'], sep.inputs['Color'])
r_cloth = maprange(sep.outputs['Green'], 0.45, 0.80, 0.70, 0.90)
r_cloth = math('ADD', r_cloth, maprange(noise(28), 0.3, 0.7, -0.07, 0.07))
r_cloth = math('ADD', r_cloth, maprange(noise(160, 2), 0.3, 0.7, -0.04, 0.04), clamp=True)
r_skin = math('ADD', 0.50, maprange(noise(90), 0.3, 0.7, -0.06, 0.06))
r_hair = math('ADD', 0.46, maprange(noise(220, 2), 0.3, 0.7, -0.08, 0.08))
rough = lerp(hair, lerp(skin, r_cloth, r_skin), r_hair)
L(rough, P.inputs['Roughness'])
P.inputs['Metallic'].default_value = 0.0
# specular level: cloth low, skin/hair natural
L(lerp(hair, lerp(skin, 0.18, 0.40), 0.36), P.inputs['Specular IOR Level'])
# cloth sheen (kept low so it does not wash out)
L(math('MULTIPLY', math('POWER', cloth, 3.0), 0.5), P.inputs['Sheen Weight'])
P.inputs['Sheen Roughness'].default_value = 0.55; P.inputs['Sheen Tint'].default_value = (0.16, 0.17, 0.19, 1)   # dark fuzz: soft rim, no grey wash
# skin SSS, short radius so it is not waxy
L(math('MULTIPLY', skin, 0.22), P.inputs['Subsurface Weight'])
P.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22); P.inputs['Subsurface Scale'].default_value = 0.006
# eyes: wet coat for the catch-light
L(eye, P.inputs['Coat Weight']); P.inputs['Coat Roughness'].default_value = 0.03; P.inputs['Coat IOR'].default_value = 1.38
# normals: baked normal map + micro bump (weave on cloth, pores on skin)
nmap = N('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = 1.0; L(nm.outputs['Color'], nmap.inputs['Color'])
weave = N('ShaderNodeTexWave'); weave.inputs['Scale'].default_value = 420; weave.wave_type = 'BANDS'
weave.inputs['Distortion'].default_value = 3; L(tc.outputs['Object'], weave.inputs['Vector'])
h_cloth = math('ADD', math('MULTIPLY', weave.outputs['Fac'], 0.5), math('MULTIPLY', noise(260, 4), 0.5))
h = lerp(skin, h_cloth, noise(1300, 3))
bump = N('ShaderNodeBump'); bump.inputs['Distance'].default_value = 0.0004
L(lerp(skin, 0.11, 0.035), bump.inputs['Strength'])
L(h, bump.inputs['Height']); L(nmap.outputs['Normal'], bump.inputs['Normal']); L(bump.outputs['Normal'], P.inputs['Normal'])
mat.surface_render_method = 'DITHERED'
print('material rebuilt')
bpy.ops.wm.save_as_mainfile(filepath=BL, compress=True)
print('SAVED', BL)
