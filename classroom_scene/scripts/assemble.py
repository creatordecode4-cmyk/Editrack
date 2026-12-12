"""Put the rigged boy into the classroom: seated pose (IK), chin on hand, looking out of the window,
breathing, blinks, hair breeze, eye glint light. Usage: python assemble.py -- set.blend char.blend out.blend
"""
import bpy, sys, math
from mathutils import Vector, Matrix, Euler
a = sys.argv[sys.argv.index('--') + 1:]
SET, CHAR, OUT = a
R = math.radians
bpy.ops.wm.open_mainfile(filepath=SET)
scene = bpy.context.scene
with bpy.data.libraries.load(CHAR, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n in ('RIG_Boy', 'CHR_Boy')]
hc = bpy.data.collections.get('HERO')
for o in dst.objects: hc.objects.link(o)
rig, body = bpy.data.objects['RIG_Boy'], bpy.data.objects['CHR_Boy']
H = 1.778

# --- finger bones for the LEFT hand (the Tripo rig has none): two segments for the four fingers, thumb excluded.
# Measured in the hand bone's rest frame (Y along the hand, +X = palm side, Z = across the palm): knuckles at
# y~0.06, middle joints at y~0.10, fingertips at y~0.145; the thumb sits on the palm side (x > 0.004) below y 0.08.
def smooth(a_, b_, x):
    t = min(max((x - a_) / (b_ - a_), 0.0), 1.0); return t * t * (3 - 2 * t)
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
ebs = rig.data.edit_bones; hb = ebs['hand.L']; Mh = hb.matrix.copy(); zax = hb.z_axis.copy()
for n, h_, t_ in (('fingers1.L', (-0.025, 0.060, 0.0), (-0.017, 0.100, 0.0)), ('fingers2.L', (-0.017, 0.100, 0.0), (0.0, 0.138, 0.0))):
    e_ = ebs.new(n); e_.head = Mh @ Vector(h_); e_.tail = Mh @ Vector(t_); e_.align_roll(zax)
    e_.parent = hb if n == 'fingers1.L' else ebs['fingers1.L']; e_.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
to_hand = (rig.matrix_world @ rig.data.bones['hand.L'].matrix_local).inverted() @ body.matrix_world
g_h = body.vertex_groups['hand.L']; g1 = body.vertex_groups.new(name='fingers1.L'); g2 = body.vertex_groups.new(name='fingers2.L')
nf = 0
for v in body.data.vertices:
    wh = 0.0
    for g in v.groups:
        if g.group == g_h.index: wh = g.weight
    if wh <= 0: continue
    q = to_hand @ v.co
    if q.x > 0.004 and q.y < 0.08: continue          # thumb stays with the hand
    r1 = smooth(0.052, 0.072, q.y); r2 = smooth(0.094, 0.108, q.y)
    if r1 <= 0: continue
    g_h.add([v.index], wh * (1 - r1), 'REPLACE')
    if r1 - r2 > 0: g1.add([v.index], wh * (r1 - r2), 'REPLACE')
    if r2 > 0: g2.add([v.index], wh * r2, 'REPLACE')
    nf += 1
print('finger verts', nf)

# --- make room for long teen legs: hero desk + its props 12 cm forward
for n in ('DSK_Hero', 'PRP_Hero_Notebook', 'PRP_Hero_Pencil', 'PRP_Hero_Bag'):
    bpy.data.objects[n].location.y += 0.12
chair = bpy.data.objects['CHR_Hero']
SEAT = Vector((chair.location.x, chair.location.y, 0.449))

# --- place rig: faces +Y (rotate 180), pelvis 10 cm above seat, slightly back on the seat
rig.rotation_euler = (0, 0, R(180 - 4))
hips_rest = rig.data.bones['hips'].head_local.copy()
rig.location = (0, 0, 0)
bpy.context.view_layer.update()
hips_w = rig.matrix_world @ hips_rest
target_hips = SEAT + Vector((0.0, 0.07, 0.095))   # sitting forward, slouched onto the desk
rig.location = target_hips - hips_w
bpy.context.view_layer.update()

pb = rig.pose.bones
for b in pb: b.rotation_mode = 'XYZ'

def empty(name, loc):
    e = bpy.data.objects.new(name, None); hc.objects.link(e); e.location = loc; e.empty_display_size = 0.05
    return e

def ik(bone, target, pole, chain=2, pole_angle=-90):
    c = pb[bone].constraints.new('IK'); c.target = target; c.pole_target = pole
    c.chain_count = chain; c.pole_angle = R(pole_angle); c.use_tail = True
    return c

desk = bpy.data.objects['DSK_Hero']
bpy.context.view_layer.update()
dbb = [desk.matrix_world @ Vector(c) for c in desk.bound_box]
TOP = max(v.z for v in dbb); DY0 = min(v.y for v in dbb)
def W(bn, tail=False):
    return rig.matrix_world @ (pb[bn].tail if tail else pb[bn].head)
def blen(bn): return (W(bn, True) - W(bn)).length
def aim(bone, name, loc):            # bone Y axis points at a world point (exact, no IK guessing)
    e = empty(name, loc); c = pb[bone].constraints.new('DAMPED_TRACK'); c.target = e; c.track_axis = 'TRACK_Y'
    return e
def nrm(*v): return Vector(v).normalized()

# --- legs: relaxed and asymmetric. left foot a little forward, right foot tucked back, knees apart
for sd, knee_dir, shin_dir, toe_dir in (
        ('L', nrm(-0.10, 1.0, -0.14), nrm(-0.03, 0.20, -1.0), nrm(-0.12, 1.0, -0.30)),
        ('R', nrm(0.07, 1.0, -0.12), nrm(0.04, -0.24, -1.0), nrm(0.18, 0.85, -0.62))):
    hip = W(f'thigh.{sd}'); knee = hip + knee_dir * blen(f'thigh.{sd}')
    ankle = knee + shin_dir * blen(f'shin.{sd}')
    aim(f'thigh.{sd}', f'AIM_Knee.{sd}', knee); aim(f'shin.{sd}', f'AIM_Ankle.{sd}', ankle)
    aim(f'foot.{sd}', f'AIM_Toe.{sd}', ankle + toe_dir * 0.3)
    print('leg', sd, 'knee', tuple(round(v, 3) for v in knee), 'ankle', tuple(round(v, 3) for v in ankle))

# measure bone-axis signs in world space (no guessing)
def fwd_of(bn):     # where the face/chest points in world (+Y = towards the chalkboard)
    m = rig.matrix_world @ pb[bn].matrix
    rest = rig.data.bones[bn].matrix_local
    return (m.to_3x3() @ rest.to_3x3().inverted() @ Vector((0, -1, 0))).normalized()
def sign_for(bn, axis, want):   # want(vec_before, vec_after) > 0 means correct direction
    e = [0, 0, 0]; e[axis] = R(10); pb[bn].rotation_euler = e; bpy.context.view_layer.update()
    after_p = rig.matrix_world @ pb[bn].tail
    after_f = fwd_of(bn)
    pb[bn].rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    before_p = rig.matrix_world @ pb[bn].tail
    return 1 if want(before_p, after_p, after_f) > 0 else -1
LEAN = sign_for('spine', 0, lambda b, a_, f: a_.y - b.y)         # forward = +Y in the room
YAW = sign_for('head', 1, lambda b, a_, f: -f.x)                  # turn (bone Y axis) towards window = -X
ROLL = sign_for('head', 2, lambda b, a_, f: -(a_.x - b.x))     # tilt head top towards his left hand
TWIST = sign_for('chest', 1, lambda b, a_, f: -f.x)
TILT = sign_for('head', 0, lambda b, a_, f: -f.z)                 # nod down = face points down
print('signs lean', LEAN, 'yaw', YAW, 'tilt', TILT, 'roll', ROLL, 'twist', TWIST)

head_rest = rig.data.bones['head'].matrix_local
chin_rest_local = Vector((0.0, -0.062 * H, 0.858 * H))          # chin point in armature rest space
jaw_rest_local = Vector((0.030 * H, -0.047 * H, 0.861 * H))      # LEFT jaw (model +X = his left): cheek rests on the palm
temple_rest_local = Vector((0.041 * H, -0.036 * H, 0.905 * H))
def pose_torso(sp, ch):
    pb['spine'].rotation_euler = (LEAN * R(sp), TWIST * R(4), 0)
    pb['chest'].rotation_euler = (LEAN * R(ch), TWIST * R(6), 0)
    pb['neck'].rotation_euler = (TILT * R(-0.75 * (sp + ch - 22)), YAW * R(20), 0)   # counter the slouch: eyes stay on the window
    pb['head'].rotation_euler = (TILT * R(-12), YAW * R(28), ROLL * R(9))   # to the window, leaning into the hand
    bpy.context.view_layer.update()
    hm = rig.matrix_world @ pb['head'].matrix
    return hm, hm @ (head_rest.inverted() @ jaw_rest_local)

def circle_x(c1, r1, c2, r2):        # 2D circle intersections
    d = (c2 - c1).length
    if d > r1 + r2 or d < abs(r1 - r2) or d < 1e-6: return []
    a_ = (r1 * r1 - r2 * r2 + d * d) / (2 * d); h = math.sqrt(max(r1 * r1 - a_ * a_, 0))
    m = c1 + (c2 - c1) * (a_ / d); p = Vector((-(c2 - c1).y, (c2 - c1).x)) / d
    return [m + p * h, m - p * h]

# --- left arm: elbow resting ON the desk, wrist under the chin (solved exactly from bone lengths)
LU, LF = blen('upper_arm.L'), blen('forearm.L')
EZ = TOP + 0.045
best = None
for extra in range(0, 41, 3):
    head_m, chin_w = pose_torso(14 + extra * 0.6, 12 + extra * 0.4)
    S = W('upper_arm.L')
    side = (head_m.to_3x3() @ head_rest.to_3x3().inverted() @ Vector((1.0, 0.0, 0.0))).normalized()   # his left, out of the cheek
    Wr = chin_w + Vector((0.0, 0.0, -0.092)) + side * 0.012   # loose fist under the jaw: knuckles carry the cheek
    if abs(S.z - EZ) >= LU or abs(Wr.z - EZ) >= LF: continue
    ru = math.sqrt(LU ** 2 - (S.z - EZ) ** 2); rf = math.sqrt(LF ** 2 - (Wr.z - EZ) ** 2)
    sols = circle_x(S.xy, ru, Wr.xy, rf)
    print('try', extra, 'S', tuple(round(v,3) for v in S), 'Wr', tuple(round(v,3) for v in Wr), 'ru', round(ru,3), 'rf', round(rf,3), 'd', round((S.xy-Wr.xy).length,3), 'sols', [tuple(round(v,3) for v in p) for p in sols], 'LU', round(LU,3), 'LF', round(LF,3), 'DY0', round(DY0,3))
    sols = [Vector((p.x, p.y, EZ)) for p in sols if p.y > DY0 + 0.01 and p.x < S.x + 0.02]
    if sols:
        best = (extra, max(sols, key=lambda p: p.y), Wr); break
assert best, 'left elbow cannot reach the desk'
extra, EL, WL = best
LEAN_SP, LEAN_CH = 14 + extra * 0.6, 12 + extra * 0.4
head_m, chin_w = pose_torso(LEAN_SP, LEAN_CH)
print('lean extra', extra, 'elbow.L', tuple(round(v, 3) for v in EL), 'wrist.L', tuple(round(v, 3) for v in WL))
aim('upper_arm.L', 'AIM_Elbow.L', EL); aim('forearm.L', 'AIM_Wrist.L', WL)
side = (head_m.to_3x3() @ head_rest.to_3x3().inverted() @ Vector((1.0, 0.0, 0.0))).normalized()
aim('hand.L', 'AIM_Fingers.L', chin_w + side * 0.006 + Vector((0.0, 0.0, 0.05)))   # hand axis up into the jaw
# palm turned towards his throat, so the curled fingers tuck in and the backs of the knuckles carry the jaw
throat = head_m @ (head_rest.inverted() @ Vector((0.0, -0.030 * H, 0.835 * H)))
lt = pb['hand.L'].constraints.new('LOCKED_TRACK'); lt.target = empty('AIM_Palm.L', throat)
lt.lock_axis = 'LOCK_Y'; lt.track_axis = 'TRACK_X'
bpy.context.view_layer.update()
def curl_sign(bn):      # + rotation about local Z must move the tip to the palm side (+X of the hand)
    hm_ = (rig.matrix_world @ pb['hand.L'].matrix).inverted()
    x0 = (hm_ @ (rig.matrix_world @ pb[bn].tail)).x
    pb[bn].rotation_euler = (0, 0, R(10)); bpy.context.view_layer.update()
    x1 = ((rig.matrix_world @ pb['hand.L'].matrix).inverted() @ (rig.matrix_world @ pb[bn].tail)).x
    pb[bn].rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
    return 1 if x1 > x0 else -1
CS = curl_sign('fingers1.L')
pb['fingers1.L'].rotation_euler = (0, 0, CS * R(52)); pb['fingers2.L'].rotation_euler = (0, 0, CS * R(48))
print('finger curl sign', CS)

# --- right arm: forearm lying flat on the desk, hand relaxed near the notebook, well apart from the left hand
S = W('upper_arm.R'); LU, LF = blen('upper_arm.R'), blen('forearm.R')
ru = math.sqrt(max(LU ** 2 - (S.z - EZ) ** 2, 0.0))
ER = Vector((S.x, S.y, EZ)) + nrm(0.30, 0.95, 0) * ru
WR = ER + nrm(-0.55, 0.83, -0.04) * LF
aim('upper_arm.R', 'AIM_Elbow.R', ER); aim('forearm.R', 'AIM_Wrist.R', WR)
aim('hand.R', 'AIM_Fingers.R', WR + nrm(-0.45, 0.85, -0.12) * 0.3)
print('elbow.R', tuple(round(v, 3) for v in ER), 'wrist.R', tuple(round(v, 3) for v in WR), 'gap hands', round((WR - WL).length, 3))
bpy.context.view_layer.update()

# --- breathing (≈ 14 breaths/min), tiny head drift, keyed on the bones
NF = scene.frame_end
for f in range(1, NF + 1, 3):
    t = (f - 1) / scene.render.fps
    br = math.sin(2 * math.pi * t / 4.2)
    pb['chest'].rotation_euler = (LEAN * R(LEAN_CH + 0.9 * br), TWIST * R(6), 0)
    pb['chest'].keyframe_insert('rotation_euler', frame=f)
    pb['spine'].rotation_euler = (LEAN * R(LEAN_SP + 0.35 * br), TWIST * R(4), 0)
    pb['spine'].keyframe_insert('rotation_euler', frame=f)
    for sd in 'LR':
        pb[f'shoulder.{sd}'].rotation_euler = (0, 0, R(0.6 * br * (1 if sd == 'L' else -1)))
        pb[f'shoulder.{sd}'].keyframe_insert('rotation_euler', frame=f)
    pb['head'].rotation_euler = (TILT * R(-12 + 0.4 * math.sin(t * 0.9)), YAW * R(28 + 0.8 * math.sin(t * 0.37)), ROLL * R(9))
    pb['head'].keyframe_insert('rotation_euler', frame=f)
# chin target follows the head drift (approx) is not needed: hand IK holds, head moves < 1.5°

# --- blinks: 2.9 s (during shot B) and 6.6 s (during the orbit)
kb = body.data.shape_keys.key_blocks['Blink']
for start in (70, 159):
    for df, v in ((0, 0.0), (2, 0.85), (3, 1.0), (4, 1.0), (6, 0.45), (8, 0.0)):
        kb.value = v; kb.keyframe_insert('value', frame=start + df)

# --- contact pass: the left palm must REST on the cheek, never sink into it.
# measure hand vertices that are inside the face surface (over several frames, breathing included) and push the
# wrist/finger targets out along the face normal until the deepest one is < 1 mm.
from mathutils.bvhtree import BVHTree
import numpy as np
gidx = {g.name: g.index for g in body.vertex_groups}
dom = np.full(len(body.data.vertices), -1)
for v in body.data.vertices:
    best_w = 0.0
    for g in v.groups:
        if g.group in (gidx['head'], gidx['neck'], gidx['hand.L'], gidx['forearm.L'], gidx['fingers1.L'], gidx['fingers2.L']) and g.weight > best_w:
            best_w = g.weight; dom[v.index] = g.group
    if best_w < 0.5: dom[v.index] = -1
head_v = set(np.where((dom == gidx['head']) | (dom == gidx['neck']))[0].tolist())
hand_v = np.where((dom == gidx['hand.L']) | (dom == gidx['forearm.L']) | (dom == gidx['fingers1.L']) | (dom == gidx['fingers2.L']))[0]
head_f = [p.index for p in body.data.polygons if all(i in head_v for i in p.vertices)]
def penetration(frames=(55, 100, 150, 200)):
    global GAP, GAPN
    GAP, GAPN = 1.0, Vector()
    worst, push = 0.0, Vector()
    for fr in frames:
        scene.frame_set(fr)
        me = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        co = [me.vertices[i].co.copy() for i in range(len(me.vertices))]
        tree = BVHTree.FromPolygons(co, [tuple(me.polygons[i].vertices) for i in head_f])
        for i in hand_v:
            hit = tree.find_nearest(co[i], 0.04)
            if hit[0] is None: continue
            d = (co[i] - hit[0]).dot(hit[1])
            if 0 <= d < GAP: GAP, GAPN = d, hit[1].copy()
            if d < 0:
                if -d > worst: worst = -d
                push += hit[1] * (-d)
        body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()
    mw = body.matrix_world.to_3x3()
    return worst, (mw @ push).normalized() if push.length > 0 else Vector()
tgt = [bpy.data.objects['AIM_Wrist.L'], bpy.data.objects['AIM_Fingers.L']]
for it in range(10):
    pen, nd = penetration()
    print('hand-in-face depth mm', round(pen * 1000, 1))
    if pen >= 0.001:
        for e in tgt: e.location += nd * (pen + 0.002)
        continue
    print('hand-face gap mm', round(GAP * 1000, 1))
    if GAP <= 0.003: break
    if GAP > 0.03: print('WARNING hand is more than 3 cm from the face, not moved'); break
    gn = (body.matrix_world.to_3x3() @ GAPN).normalized()
    for e in tgt: e.location -= gn * (GAP - 0.0015)        # close the gap: the cheek really rests on the hand
scene.frame_set(1)

# --- hair breeze: outer hair layer sways (roots fixed), pushed into the room by the same wind gusts as the curtain
def wind(f):
    t = f / 24.0
    return max(0.0, min(1.0, 0.45 + 0.35 * math.sin(2 * math.pi * t / 4.3) + 0.2 * math.sin(2 * math.pi * t / 1.9 + 1.3)))
gi = body.vertex_groups['MASK_Hair'].index
sway = body.vertex_groups.new(name='HAIR_Sway')
hc_ = Vector((0.0, 0.006 * H, 0.905 * H))          # skull centre, rest space (model faces -Y)
for v in body.data.vertices:
    m = 0.0
    for g in v.groups:
        if g.group == gi: m = g.weight
    if m <= 0: continue
    r = (v.co - hc_).length
    tip = min(max((r - 0.085) / 0.05, 0.0), 1.0)                     # 0 at the scalp, 1 on the outer layer / tips
    fringe = 1.0 + 0.6 * min(max((-(v.co.y - hc_.y) - 0.02) / 0.06, 0.0), 1.0) * min(max((hc_.z + 0.03 - v.co.z) / 0.06, 0.0), 1.0)
    w = min(1.0, m * tip * fringe)
    if w > 0.01: sway.add([v.index], w, 'REPLACE')
for lay, scale, travel, mid in (('Sway', 0.22, (0.9, 0.5, 0.3), 0.30), ('Flutter', 0.05, (2.6, -1.5, 1.0), 0.5)):
    g_ = empty(f'FX_Hair{lay}', (0, 0, 0)); g_.keyframe_insert('location', frame=1)
    g_.location = travel; g_.keyframe_insert('location', frame=NF)
    tx = bpy.data.textures.new(f'TEX_Hair{lay}', 'CLOUDS'); tx.noise_scale = scale; tx.noise_depth = 1
    md = body.modifiers.new(f'Hair{lay}', 'DISPLACE'); md.texture = tx; md.texture_coords = 'OBJECT'
    md.texture_coords_object = g_; md.vertex_group = 'HAIR_Sway'; md.mid_level = mid; md.direction = 'X'
    for f in range(1, NF + 1, 3):     # body local X is world -X (rig turned ~180): negative = into the room, away from the window
        md.strength = -(0.022 + 0.050 * wind(f)) if lay == 'Sway' else -(0.004 + 0.009 * wind(f))
        md.keyframe_insert('strength', frame=f)

# --- fine hair strands over the hair mesh (ride the armature + sway, flutter in the wind)
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import hair_strands
hair_strands.build(body, rig, H, per_root=1)   # 1 strand per hair vertex (~12k): render-time budget on CPU
# --- eye glint: tiny warm light, linked to the boy only, from the window side
eg = bpy.data.lights.new('LGT_EyeGlint', 'AREA'); eg.size = 0.08; eg.energy = 1.2; eg.color = (1.0, 0.86, 0.68)
ego = bpy.data.objects.new('LGT_EyeGlint', eg); bpy.data.collections['LIGHTS'].objects.link(ego)
eye_w = head_m @ (head_rest.inverted() @ Vector((0.0, -0.06 * H, 0.898 * H)))
ego.location = eye_w + Vector((-0.55, 0.55, 0.12))
ego.rotation_euler = (eye_w - ego.location).to_track_quat('-Z', 'Y').to_euler()
ego.light_linking.receiver_collection = hc
eg.use_shadow = False
# soft window-side key on the boy only, so his face reads against the bright window (cinematic, not flat)
fk = bpy.data.lights.new('LGT_Boy_WindowKey', 'AREA'); fk.shape = 'RECTANGLE'; fk.size = 0.9; fk.size_y = 1.2
fk.energy = 14; fk.color = (0.80, 0.88, 1.0)
fko = bpy.data.objects.new(fk.name, fk); bpy.data.collections['LIGHTS'].objects.link(fko)
fko.location = eye_w + Vector((-0.75, 0.55, 0.25))
fko.rotation_euler = (eye_w - fko.location).to_track_quat('-Z', 'Y').to_euler()
fko.light_linking.receiver_collection = hc

# rim light from behind/above (motivated by sun bounce off the back wall): separates hair + shoulders from the grey wall
rl = bpy.data.lights.new('LGT_Boy_Rim', 'AREA'); rl.shape = 'DISK'; rl.size = 0.7; rl.energy = 11; rl.color = (1.0, 0.84, 0.66)
rlo = bpy.data.objects.new(rl.name, rl); bpy.data.collections['LIGHTS'].objects.link(rlo)
rlo.location = eye_w + Vector((0.45, -0.95, 0.55))
rlo.rotation_euler = (eye_w + Vector((0, 0, -0.08)) - rlo.location).to_track_quat('-Z', 'Y').to_euler()
rlo.light_linking.receiver_collection = hc

# --- empty classroom for shot A (frames 1-48): boy appears on the cut at 49
for o in (body, rig):
    for f, hid in ((1, True), (49, False)):
        o.hide_render = hid; o.keyframe_insert('hide_render', frame=f)
        o.hide_viewport = hid; o.keyframe_insert('hide_viewport', frame=f)
# --- camera: re-aim at the real head (eye point)
ht_obj = bpy.data.objects['HERO_HeadTarget']
print('head target was', tuple(ht_obj.location), 'eye now', tuple(round(v, 3) for v in eye_w))
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT, 'EYE', tuple(round(v, 3) for v in eye_w))
