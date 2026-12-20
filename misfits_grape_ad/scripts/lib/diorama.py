"""Dusk miniature world: wet stone slab, still water with ripple normals, moss mounds,
small plants, pebbles, far shore, fog cards. All procedural."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
from .common import *

WATER_Z = -0.026           # stone top (can base) is z = 0


# ----------------------------------------------------------------- materials
def mat_stone(name='MAT_StoneWet', dark=1.0):
    m, n, l, b, out = new_mat(name)
    tc = N(n, 'ShaderNodeTexCoord', (-1200, 0))
    nz = N(n, 'ShaderNodeTexNoise', (-1000, 200)); sset(nz, Scale=120.0, Detail=8.0, Roughness=0.62)
    nz2 = N(n, 'ShaderNodeTexNoise', (-1000, -100)); sset(nz2, Scale=26.0, Detail=3.0)
    vo = N(n, 'ShaderNodeTexVoronoi', (-1000, -400)); sset(vo, Scale=150.0); vo.feature = 'DISTANCE_TO_EDGE'
    for x in (nz, nz2, vo):
        l.new(tc.outputs['Object'], x.inputs['Vector'])
    col = ramp(n, l, nz.outputs[0], [(0.25, (0.016 * dark, 0.014 * dark, 0.022 * dark, 1)),
                                     (0.6, (0.050 * dark, 0.045 * dark, 0.062 * dark, 1)),
                                     (0.85, (0.105 * dark, 0.095 * dark, 0.120 * dark, 1))])
    l.new(col.outputs[0], b.inputs['Base Color'])
    wet = N(n, 'ShaderNodeMapRange', (-700, -100))
    wet.inputs['From Min'].default_value = 0.40; wet.inputs['From Max'].default_value = 0.58
    wet.inputs['To Min'].default_value = 0.16; wet.inputs['To Max'].default_value = 0.72
    l.new(nz2.outputs[0], wet.inputs['Value']); l.new(wet.outputs[0], b.inputs['Roughness'])
    crack = ramp(n, l, vo.outputs[0], [(0.0, (0, 0, 0, 1)), (0.05, (1, 1, 1, 1))])
    h = math_node(n, l, 'MULTIPLY_ADD', crack.outputs[0], 0.25, nz.outputs[0])
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.6, Distance=0.0008)
    l.new(h, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    sset(b, Coat_Weight=0.18, Coat_Roughness=0.16)
    return m


def ng_ripple():
    g = bpy.data.node_groups.get('NG_Ripple')
    if g:
        return g
    g = bpy.data.node_groups.new('NG_Ripple', 'ShaderNodeTree')
    for nm, t in (('Position', 'NodeSocketVector'), ('Center', 'NodeSocketVector'), ('T', 'NodeSocketFloat'),
                  ('T0', 'NodeSocketFloat'), ('Strength', 'NodeSocketFloat')):
        g.interface.new_socket(nm, in_out='INPUT', socket_type=t)
    g.interface.new_socket('Height', in_out='OUTPUT', socket_type='NodeSocketFloat')
    n, l = g.nodes, g.links
    gi = n.new('NodeGroupInput'); go = n.new('NodeGroupOutput')
    d = vmath(n, l, 'DISTANCE', gi.outputs['Position'], gi.outputs['Center']).outputs['Value']
    age = math_node(n, l, 'DIVIDE', math_node(n, l, 'SUBTRACT', gi.outputs['T'], gi.outputs['T0']), 24.0)
    alive = math_node(n, l, 'GREATER_THAN', age, 0.0)
    agec = math_node(n, l, 'MAXIMUM', age, 0.0)
    r = math_node(n, l, 'MULTIPLY', agec, 0.16)                       # ring front speed m/s
    x = math_node(n, l, 'SUBTRACT', d, r)
    width = math_node(n, l, 'MULTIPLY_ADD', agec, 0.030, 0.010)
    env = math_node(n, l, 'DIVIDE', x, width)
    env = math_node(n, l, 'MULTIPLY', env, env)
    env = math_node(n, l, 'POWER', 2.718, math_node(n, l, 'MULTIPLY', env, -1.0))
    wave = math_node(n, l, 'SINE', math_node(n, l, 'MULTIPLY', x, 2 * math.pi / 0.011))
    decay = math_node(n, l, 'POWER', 2.718, math_node(n, l, 'MULTIPLY', agec, -1.1))
    h = math_node(n, l, 'MULTIPLY', wave, env)
    h = math_node(n, l, 'MULTIPLY', h, decay)
    h = math_node(n, l, 'MULTIPLY', h, alive)
    h = math_node(n, l, 'MULTIPLY', h, gi.outputs['Strength'])
    l.new(h, go.inputs['Height'])
    return g


def mat_water_surface(ripples=()):
    """ripples: [(x, y, frame, strength)] -> animated ring ripples in the bump (normal) only."""
    m, n, l, b, out = new_mat('MAT_StillWater')
    sset(b, Base_Color=(0.004, 0.003, 0.008, 1), Roughness=0.025, IOR=1.33, Specular_IOR_Level=1.0)
    geo = N(n, 'ShaderNodeNewGeometry', (-1400, 0))
    T = N(n, 'ShaderNodeValue', (-1400, -300)); T.name = 'T'
    frame_driver(m.node_tree, 'nodes["T"].outputs[0].default_value', 'frame')
    amb = N(n, 'ShaderNodeTexNoise', (-1100, 300)); amb.noise_dimensions = '4D'; amb.name = 'Amb'
    sset(amb, Scale=28.0, Detail=2.0, Roughness=0.5)
    mp = N(n, 'ShaderNodeMapping', (-1250, 300)); mp.inputs['Scale'].default_value = (1.0, 2.2, 1.0)
    l.new(geo.outputs['Position'], mp.inputs['Vector']); l.new(mp.outputs[0], amb.inputs['Vector'])
    l.new(math_node(n, l, 'MULTIPLY', T.outputs[0], 1 / 90.0), amb.inputs['W'])
    h = math_node(n, l, 'MULTIPLY', amb.outputs[0], 0.10)
    g = ng_ripple()
    for i, (x, y, f0, s) in enumerate(ripples):
        gn = N(n, 'ShaderNodeGroup', (-900, -200 * i)); gn.node_tree = g
        l.new(geo.outputs['Position'], gn.inputs['Position']); l.new(T.outputs[0], gn.inputs['T'])
        gn.inputs['Center'].default_value = (x, y, WATER_Z)
        gn.inputs['T0'].default_value = f0; gn.inputs['Strength'].default_value = s
        h = math_node(n, l, 'ADD', h, gn.outputs[0])
    bp = N(n, 'ShaderNodeBump', (-300, -300)); sset(bp, Strength=1.0, Distance=0.0016)
    l.new(h, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_moss():
    """Tuft material (dark, slightly teal so it sits in the purple dusk palette)."""
    m, n, l, b, out = new_mat('MAT_Moss')
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0)); oi = N(n, 'ShaderNodeObjectInfo', (-900, -300))
    nz = N(n, 'ShaderNodeTexNoise', (-700, 0)); sset(nz, Scale=30.0, Detail=4.0)
    geo = N(n, 'ShaderNodeNewGeometry', (-900, 200))
    l.new(geo.outputs['Position'], nz.inputs['Vector'])
    col = ramp(n, l, nz.outputs[0], [(0.3, (0.006, 0.022, 0.010, 1)), (0.6, (0.014, 0.050, 0.016, 1)), (0.85, (0.045, 0.085, 0.020, 1))])
    l.new(col.outputs[0], b.inputs['Base Color'])
    sset(b, Roughness=0.75, Subsurface_Weight=0.2, Subsurface_Radius=(0.3, 0.8, 0.2), Subsurface_Scale=0.004,
         Sheen_Weight=0.5)
    return m


def mat_moss_rock():
    """Dark wet rock with moss on the up-facing parts."""
    m, n, l, b, out = new_mat('MAT_MossRock')
    tc = N(n, 'ShaderNodeTexCoord', (-1200, 0)); geo = N(n, 'ShaderNodeNewGeometry', (-1200, 300))
    nz = N(n, 'ShaderNodeTexNoise', (-1000, 200)); sset(nz, Scale=70.0, Detail=7.0, Roughness=0.6)
    nz2 = N(n, 'ShaderNodeTexNoise', (-1000, -100)); sset(nz2, Scale=9.0, Detail=3.0)
    for q in (nz, nz2):
        l.new(geo.outputs['Position'], q.inputs['Vector'])
    sep = N(n, 'ShaderNodeSeparateXYZ', (-1000, 500)); l.new(geo.outputs['Normal'], sep.inputs[0])
    up = math_node(n, l, 'MULTIPLY_ADD', nz2.outputs[0], 0.7, sep.outputs['Z'])
    mk = N(n, 'ShaderNodeMapRange', (-700, 400)); mk.interpolation_type = 'SMOOTHSTEP'
    mk.inputs['From Min'].default_value = 0.78; mk.inputs['From Max'].default_value = 1.05
    l.new(up, mk.inputs['Value'])
    rock = ramp(n, l, nz.outputs[0], [(0.25, (0.006, 0.005, 0.009, 1)), (0.6, (0.022, 0.019, 0.030, 1)), (0.85, (0.05, 0.045, 0.06, 1))])
    moss = ramp(n, l, nz.outputs[0], [(0.3, (0.006, 0.022, 0.010, 1)), (0.6, (0.014, 0.050, 0.016, 1)), (0.85, (0.04, 0.08, 0.02, 1))])
    mx = N(n, 'ShaderNodeMix', (-400, 200)); mx.data_type = 'RGBA'
    l.new(mk.outputs[0], mx.inputs[0]); l.new(rock.outputs[0], mx.inputs[6]); l.new(moss.outputs[0], mx.inputs[7])
    l.new(mx.outputs[2], b.inputs['Base Color'])
    l.new(math_node(n, l, 'MULTIPLY_ADD', mk.outputs[0], 0.55, 0.18), b.inputs['Roughness'])
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.5, Distance=0.002)
    l.new(nz.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_leaf():
    m, n, l, b, out = new_mat('MAT_Leaf')
    oi = N(n, 'ShaderNodeObjectInfo', (-900, -300))
    col = ramp(n, l, oi.outputs['Random'], [(0.0, (0.008, 0.035, 0.014, 1)), (1.0, (0.02, 0.07, 0.02, 1))])
    l.new(col.outputs[0], b.inputs['Base Color'])
    sset(b, Roughness=0.38, Subsurface_Weight=0.45, Subsurface_Radius=(0.3, 0.9, 0.2), Subsurface_Scale=0.003,
         Coat_Weight=0.3)
    return m


def mat_fog(strength=0.5):
    m, n, l, b, out = new_mat('MAT_FogCard')
    n.remove(b)
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0))
    sep = N(n, 'ShaderNodeSeparateXYZ', (-700, 0)); l.new(tc.outputs['UV'], sep.inputs[0])
    nz = N(n, 'ShaderNodeTexNoise', (-700, -300)); nz.noise_dimensions = '4D'; nz.name = 'FogNoise'
    sset(nz, Scale=2.2, Detail=3.0)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    fd = frame_driver(m.node_tree, 'nodes["FogNoise"].inputs["W"].default_value', 'frame/240.0')
    v = math_node(n, l, 'SUBTRACT', 1.0, sep.outputs['Y'], clamp=True)
    v = math_node(n, l, 'POWER', v, 2.6)
    # soft left/right edges
    ex = math_node(n, l, 'MULTIPLY', math_node(n, l, 'SUBTRACT', sep.outputs['X'], 0.5), 2.0)
    ex = math_node(n, l, 'SUBTRACT', 1.0, math_node(n, l, 'POWER', math_node(n, l, 'ABSOLUTE', ex), 3.0), clamp=True)
    nm = math_node(n, l, 'MULTIPLY_ADD', nz.outputs[0], 1.3, -0.15, clamp=True)
    a = math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', v, ex), nm)
    a = math_node(n, l, 'MULTIPLY', a, strength)
    em = N(n, 'ShaderNodeEmission', (0, 0)); em.inputs['Color'].default_value = hexc('#9C82C8'); em.inputs['Strength'].default_value = 1.0
    tr = N(n, 'ShaderNodeBsdfTransparent', (0, -200))
    mx = N(n, 'ShaderNodeMixShader', (200, 0))
    l.new(a, mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    return m


# ----------------------------------------------------------------- geometry
def rock(name, c, size=(0.17, 0.14, 0.05), subdiv=5, seed=0, flat_top=False, strength=0.014, rough=1.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    off = Vector((seed * 5.3, seed * 2.9, seed * 1.1))
    for v in bm.verts:
        p = v.co.copy()
        d = (noise.noise(p * 1.6 + off) * 0.22 + noise.noise(p * 4.5 + off) * 0.07) * rough + (noise.noise(p * 11 + off) * 0.03 * (rough - 1))
        p *= 1 + d
        co = Vector((p.x * size[0], p.y * size[1], p.z * size[2]))
        if flat_top:
            rxy = math.hypot(co.x, co.y)
            if co.z > 0:
                co.z *= 0.10
            w = smooth((rxy - 0.035) / 0.05)
            co.z += w * strength * noise.noise(co * 22 + off) * (1 if co.z < 0.004 else 0.35)
        v.co = co
    if flat_top:
        top = max(v.co.z for v in bm.verts if math.hypot(v.co.x, v.co.y) < 0.03)
        for v in bm.verts:
            v.co.z -= top
            if math.hypot(v.co.x, v.co.y) < 0.034 and v.co.z > -0.004:
                v.co.z = 0.0
    bm.normal_update()
    return obj_from_bm(name, bm, c)


def gn_moss(moss_mat):
    g, gi, go = gn_group('GN_Moss')
    gn_input(g, 'Density', 'NodeSocketFloat', 260000.0)
    gn_input(g, 'Seed', 'NodeSocketInt', 0)
    n, l = g.nodes, g.links
    dp = N(n, 'GeometryNodeDistributePointsOnFaces', (-300, 0))
    nrm = N(n, 'GeometryNodeInputNormal', (-900, 300)); psn = N(n, 'GeometryNodeInputPosition', (-900, 500))
    sz = N(n, 'ShaderNodeSeparateXYZ', (-750, 300)); l.new(nrm.outputs[0], sz.inputs[0])
    nzm = N(n, 'ShaderNodeTexNoise', (-750, 500)); sset(nzm, Scale=5.0, Detail=3.0); l.new(psn.outputs[0], nzm.inputs['Vector'])
    upf = math_node(n, l, 'MULTIPLY_ADD', nzm.outputs[0], 0.7, sz.outputs['Z'])
    mkr = N(n, 'ShaderNodeMapRange', (-550, 300)); mkr.interpolation_type = 'SMOOTHSTEP'
    mkr.inputs['From Min'].default_value = 0.80; mkr.inputs['From Max'].default_value = 1.05
    l.new(upf, mkr.inputs['Value'])
    l.new(gi.outputs['Geometry'], dp.inputs['Mesh'])
    l.new(math_node(n, l, 'MULTIPLY', gi.outputs['Density'], mkr.outputs[0]), dp.inputs['Density'])
    l.new(gi.outputs['Seed'], dp.inputs['Seed'])
    cone = N(n, 'GeometryNodeMeshCone', (-300, -400))
    sset(cone, Vertices=4, Radius_Bottom=0.0010, Radius_Top=0.0001, Depth=0.009)
    rv = N(n, 'FunctionNodeRandomValue', (-300, -200)); rv.data_type = 'FLOAT'
    rv.inputs['Min'].default_value = 0.5; rv.inputs['Max'].default_value = 1.7
    rr = N(n, 'FunctionNodeRandomValue', (-300, -700)); rr.data_type = 'FLOAT_VECTOR'
    rr.inputs['Min'].default_value = (-0.5, -0.5, 0); rr.inputs['Max'].default_value = (0.5, 0.5, 6.28)
    ro = N(n, 'FunctionNodeRotateEuler', (-100, -500))
    l.new(dp.outputs['Rotation'], ro.inputs['Rotation']); l.new(rr.outputs[0], ro.inputs['Rotate By'])
    ip = N(n, 'GeometryNodeInstanceOnPoints', (100, 0))
    l.new(dp.outputs['Points'], ip.inputs['Points']); l.new(cone.outputs['Mesh'], ip.inputs['Instance'])
    l.new(ro.outputs[0], ip.inputs['Rotation']); l.new(rv.outputs[0], ip.inputs['Scale'])
    sm = N(n, 'GeometryNodeSetMaterial', (300, 0)); sm.inputs['Material'].default_value = moss_mat
    l.new(ip.outputs[0], sm.inputs['Geometry'])
    jn = N(n, 'GeometryNodeJoinGeometry', (500, 0))
    l.new(gi.outputs['Geometry'], jn.inputs[0]); l.new(sm.outputs[0], jn.inputs[0])
    l.new(jn.outputs[0], go.inputs[0])
    return g


def sprig(name, c, leaf_mat, height=0.09, n_leaves=9, leaf=0.016, bend=0.04, az=0.0, seed=0):
    """small stalk with paired leaves"""
    rnd = random.Random(seed)
    bm = bmesh.new()
    def path(t):
        return Vector((bend * t * t * math.cos(az), bend * t * t * math.sin(az), height * t))
    nseg = 14; rings = []
    for i in range(nseg + 1):
        t = i / nseg; p = path(t); r = 0.0011 * (1 - 0.7 * t)
        rings.append([bm.verts.new(p + Vector((r * math.cos(a), r * math.sin(a), 0))) for a in (0, 2.09, 4.19)])
    for i in range(nseg):
        for j in range(3):
            bm.faces.new((rings[i][j], rings[i][(j + 1) % 3], rings[i + 1][(j + 1) % 3], rings[i + 1][j]))
    for k in range(n_leaves):
        t = 0.2 + 0.8 * (k + 0.5) / n_leaves
        p = path(t)
        a = az + (math.pi / 2 if k % 2 else -math.pi / 2) + rnd.uniform(-0.5, 0.5)
        ln = leaf * (1 - 0.45 * t) * rnd.uniform(0.8, 1.15)
        d = Vector((math.cos(a), math.sin(a), 0.35)).normalized()
        side = Vector((-math.sin(a), math.cos(a), 0)) * ln * 0.26
        droop = Vector((0, 0, -ln * 0.25))
        v0 = bm.verts.new(p); v1 = bm.verts.new(p + d * ln * 0.5 + side); v2 = bm.verts.new(p + d * ln + droop)
        v3 = bm.verts.new(p + d * ln * 0.5 - side); vm = bm.verts.new(p + d * ln * 0.5 + Vector((0, 0, -ln * 0.06)))
        bm.faces.new((v0, v1, vm)); bm.faces.new((v1, v2, vm)); bm.faces.new((v2, v3, vm)); bm.faces.new((v3, v0, vm))
    bm.normal_update()
    o = obj_from_bm(name, bm, c)
    o.data.materials.append(leaf_mat)
    return o


def grass(name, c, leaf_mat, n=14, height=0.07, spread=0.02, seed=0):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for k in range(n):
        base = Vector((rnd.uniform(-spread, spread), rnd.uniform(-spread, spread), 0))
        az = rnd.uniform(0, 6.283); h = height * rnd.uniform(0.5, 1.1); bend = rnd.uniform(0.01, 0.04)
        w = rnd.uniform(0.0012, 0.0022)
        prev = None
        for i in range(8):
            t = i / 7
            p = base + Vector((bend * t * t * math.cos(az), bend * t * t * math.sin(az), h * t))
            s = Vector((-math.sin(az), math.cos(az), 0)) * w * (1 - t) ** 0.7
            a, b_ = bm.verts.new(p - s), bm.verts.new(p + s)
            if prev:
                bm.faces.new((prev[0], prev[1], b_, a))
            prev = (a, b_)
    bm.normal_update()
    o = obj_from_bm(name, bm, c)
    o.data.materials.append(leaf_mat)
    return o


def build_diorama(ripples=(), fog=0.5, seed=11):
    c = coll('COL_Diorama')
    rnd = random.Random(seed)
    out = {}
    m_stone = mat_stone(); m_moss = mat_moss(); m_leaf = mat_leaf(); m_mrock = mat_moss_rock()
    # hero slab ---------------------------------------------------------------
    slab = rock('DIO_slab', c, (0.165, 0.135, 0.055), 5, seed=3, flat_top=True, strength=0.006)
    slab.data.materials.append(m_stone)
    out['slab'] = slab
    # water -------------------------------------------------------------------
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=64, radius=80)
    water = obj_from_bm('DIO_water', bm, c, smooth=False); water.location.z = WATER_Z
    water.data.materials.append(mat_water_surface(ripples))
    out['water'] = water
    # moss mounds: (x, y, size) ------------------------------------------------
    gm = gn_moss(m_moss)
    mounds = [(-0.30, 0.22, 0.16), (0.34, 0.30, 0.20), (-0.12, 0.48, 0.14), (0.62, 0.62, 0.26), (-0.66, 0.55, 0.30),
              (0.20, -0.30, 0.07), (-0.34, -0.20, 0.06), (0.05, 0.95, 0.30), (-1.2, 1.3, 0.45), (1.3, 1.5, 0.5)]
    out['mounds'] = []
    for i, (x, y, s) in enumerate(mounds):
        o = rock('DIO_mound_%d' % i, c, (s, s * rnd.uniform(0.7, 0.95), s * rnd.uniform(0.30, 0.42)), 5, seed=20 + i, rough=2.2)
        o.location = (x, y, WATER_Z - s * 0.09)
        o.data.materials.append(m_mrock)
        md = o.modifiers.new('Moss', 'NODES'); md.node_group = gm
        gn_set(md, 'Seed', i); gn_set(md, 'Density', 290000.0 if s < 0.25 else 42000.0)
        out['mounds'].append(o)
    # pebbles -------------------------------------------------------------------
    m_peb = mat_stone('MAT_Pebble', dark=2.2)
    for i in range(46):
        a = rnd.uniform(0, 6.283); d = rnd.uniform(0.15, 0.55) if i < 34 else rnd.uniform(0.02, 0.13)
        s = rnd.uniform(0.007, 0.022)
        o = rock('DIO_pebble_%d' % i, c, (s, s * rnd.uniform(0.7, 1), s * rnd.uniform(0.45, 0.7)), 2, seed=60 + i)
        o.location = (d * math.cos(a) * 1.25, d * math.sin(a) * 0.9 + 0.05, WATER_Z + rnd.uniform(-0.4, 0.5) * s)
        if i >= 34:                                  # a few on the slab edge
            o.location = (0.11 * math.cos(a), 0.085 * math.sin(a), -0.004)
        o.rotation_euler = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 6.28))
        o.data.materials.append(m_peb if i % 3 else m_stone)
    # plants ----------------------------------------------------------------------
    spots = [(-0.30, 0.20, 0.11, 2.6), (-0.24, 0.27, 0.08, 0.7), (0.36, 0.30, 0.13, 0.4), (0.30, 0.36, 0.09, 2.2),
             (-0.10, 0.50, 0.10, 1.2), (0.60, 0.62, 0.16, 2.9), (-0.64, 0.56, 0.17, 0.2), (0.19, -0.29, 0.06, 1.0),
             (-0.33, -0.21, 0.05, 2.0), (0.08, 0.95, 0.15, 1.5)]
    out['plants'] = []
    for i, (x, y, h, az) in enumerate(spots):
        o = sprig('DIO_sprig_%d' % i, c, m_leaf, height=h, n_leaves=6 + i % 4, leaf=0.024 + 0.018 * (h / 0.15),
                  bend=h * 0.45, az=az, seed=i)
        zz = WATER_Z + 0.03 * (h / 0.1)
        o.location = (x, y, zz)
        out['plants'].append(o)
        gr = grass('DIO_grass_%d' % i, c, m_leaf, n=10, height=h * 0.7, spread=0.03, seed=100 + i)
        gr.location = (x + rnd.uniform(-0.05, 0.05), y + rnd.uniform(-0.04, 0.04), zz - 0.01)
        out['plants'].append(gr)
    # far shore silhouettes ----------------------------------------------------------
    for i, (x, y, sx, sz) in enumerate([(-3.5, 6.0, 2.6, 0.45), (2.8, 7.5, 3.4, 0.6), (-0.6, 11.0, 5.0, 0.5),
                                         (7.5, 9.0, 3.0, 0.8), (-8.0, 8.5, 3.5, 0.7)]):
        o = rock('DIO_shore_%d' % i, c, (sx, sx * 0.4, sz), 4, seed=200 + i)
        o.location = (x, y, WATER_Z - sz * 0.25)
        o.data.materials.append(m_mrock)
    # fog cards ------------------------------------------------------------------------
    out['fog'] = []
    if fog > 0:
        mf = mat_fog(fog * 1.6)            # two cards instead of four: every card is one more transparent bounce per pixel
        for i, (y, w, h) in enumerate([(1.2, 8.0, 0.45), (5.0, 30.0, 1.3)]):
            bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
            vs = [bm.verts.new(p) for p in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h))]
            f = bm.faces.new(vs)
            for lp, t in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
                lp[uv].uv = t
            o = obj_from_bm('DIO_fog_%d' % i, bm, c, smooth=False)
            o.location = (0.3 * (i % 2) - 0.1, y, WATER_Z - 0.002)
            o.data.materials.append(mf)
            o.visible_diffuse = False; o.visible_shadow = False; o.visible_transmission = False
            out['fog'].append(o)
    out['coll'] = c
    return out
