"""In-scene VFX for PULSE. Everything here is real geometry in the 3D scene, driven by the same beats as the picture:
  shock   a light ring that rides the mercury ripple across the floor (+ a fast flash ring on the big beat)
  ribbon  energy ribbons spiralling up round the hero / the console (spinning mesh: real motion blur)
  sparks  bursts of small emitters, ballistic with two shape keys (real motion blur, they streak)
  warp    static specks along the fly-through corridor: the camera's own speed turns them into streaks
All of it is additive emission seen by the camera only: nothing relights the product, nothing casts a shadow.

  V = build(layer, path)   bake(V, f) keys the transforms / shape keys   apply(V, f) sets the shader values
"""
import bpy, math, random
from mathutils import Vector
import materials as mt

FPS = 30
BLUE, ICE, RED, HOT = (0.05, 0.22, 1.0), (0.32, 0.58, 1.0), (1.0, 0.05, 0.16), (1.0, 0.24, 0.10)
RIPPLE_SPEED = 0.55                                       # m/s, the same number as materials.floor_material

# frame, centre, amplitude, colour, fast flash ring?
SHOCK = [dict(f=184, c=(0.0, 0.0), amp=0.55, col=BLUE, fast=False, layer='black'),
         dict(f=240, c=(0.0, 0.0), amp=1.0, col=(0.16, 0.40, 1.0), fast=True, layer='black'),
         dict(f=540, c=(0.0, 0.0), amp=0.75, col=RED, fast=False, layer='red'),
         dict(f=720, c=(0.0, 1.98), amp=1.6, col=ICE, fast=True, layer='red')]
RIBBON = [dict(a=242, b=306, at=(0, 0, 0.004), sc=(0.150, 0.150, 0.30), col=ICE, e=3.4, layer='black', spin=7.0),
          dict(a=502, b=556, at=(0, 0, 0.004), sc=(0.150, 0.150, 0.30), col=RED, e=4.0, layer='red', spin=-7.0),
          dict(a=598, b=672, at=(0, 2.70, 0.004), sc=(0.36, 0.36, 0.78), col=BLUE, e=5.0, layer='red', spin=5.0)]
SPARK = [dict(f=240, at=(0, 0, 0.10), n=48, dist=(0.16, 0.50), size=0.0009, col=(0.22, 0.48, 1.0), e=7.0, life=40, r0=0.05, el=(4, 62), layer='black', seed=3),
         dict(f=540, at=(0, 0, 0.10), n=44, dist=(0.14, 0.44), size=0.0009, col=HOT, e=10.0, life=38, r0=0.05, el=(4, 62), layer='red', seed=5),
         dict(f=720, at=(0, 1.98, 0.12), n=110, dist=(0.45, 1.70), size=0.0016, col=(0.22, 0.48, 1.0), e=9.0, life=56, r0=0.20, el=(2, 30), layer='red', seed=8)]
WARP = (598, 646)                                         # frames the corridor specks are lit (only once the camera is flying)


def _nt(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N = lambda typ, **kw: mt._n(nt, typ, (0, 0), **kw)

    def M(op, a, b=None, clamp=False):
        n = N('ShaderNodeMath', operation=op); n.use_clamp = clamp
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: nt.links.new(x, n.inputs[i])
        return n.outputs[0]

    def V(key, v=0.0):
        n = N('ShaderNodeValue'); n.name = n.label = key; n.outputs[0].default_value = v; return n.outputs[0]

    def C(key, col):
        n = N('ShaderNodeRGB'); n.name = n.label = key; n.outputs[0].default_value = (*col, 1); return n.outputs[0]
    return m, nt, N, M, V, C


def _additive(nt, N, colour, strength):
    """emission added on top of whatever is behind (Transparent + Emission): light, not a surface."""
    em = N('ShaderNodeEmission'); nt.links.new(colour, em.inputs['Color']); nt.links.new(strength, em.inputs['Strength'])
    tr = N('ShaderNodeBsdfTransparent'); add = N('ShaderNodeAddShader'); out = N('ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], out.inputs['Surface'])


def _camera_only(o):
    o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False


def _gauss(M, d): return M('POWER', 2.718, M('MULTIPLY', M('MULTIPLY', d, d), -1.0))


# ------------------------------------------------------------------------------------------------ shock ring
def _shock():
    m, nt, N, M, V, C = _nt('MAT_vfx_shock')
    geo = N('ShaderNodeNewGeometry'); sep = N('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs[0])
    dx = M('SUBTRACT', sep.outputs['X'], V('SW_CX')); dy = M('SUBTRACT', sep.outputs['Y'], V('SW_CY'))
    r = M('SQRT', M('ADD', M('MULTIPLY', dx, dx), M('MULTIPLY', dy, dy))); rs = M('MAXIMUM', r, 1e-4)
    cmb = N('ShaderNodeCombineXYZ'); nt.links.new(M('DIVIDE', dx, rs), cmb.inputs[0]); nt.links.new(M('DIVIDE', dy, rs), cmb.inputs[1]); nt.links.new(V('SW_SEED'), cmb.inputs[2])
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.2; nz.inputs['Detail'].default_value = 3.0; nz.inputs['Roughness'].default_value = 0.6
    nt.links.new(cmb.outputs[0], nz.inputs['Vector'])
    n2 = M('POWER', M('MULTIPLY', nz.outputs['Fac'], 1.55, clamp=True), 2.2)                 # broken, streaky: energy, not a neon tube
    ra, wa = V('SW_RA'), V('SW_WA', 0.02)
    ring = _gauss(M, M('DIVIDE', M('SUBTRACT', r, ra), wa))
    behind = M('MAXIMUM', M('SUBTRACT', ra, r), 0.0)
    wake = M('MULTIPLY', M('POWER', 2.718, M('MULTIPLY', behind, -22.0)), M('LESS_THAN', r, ra))      # a soft wake inside the ring
    a = M('MULTIPLY', V('SW_EA'), M('ADD', M('MULTIPLY', ring, M('ADD', 0.30, M('MULTIPLY', n2, 1.5))), M('MULTIPLY', wake, M('MULTIPLY', n2, 0.045))))
    fast = M('MULTIPLY', V('SW_EB'), _gauss(M, M('DIVIDE', M('SUBTRACT', r, V('SW_RB')), V('SW_WB', 0.02))))
    _additive(nt, N, C('SW_COL', ICE), M('ADD', a, fast))
    me = bpy.data.meshes.new('vfx_shock'); s = 5.5
    me.from_pydata([(-s, -s + 1.2, 0), (s, -s + 1.2, 0), (s, s + 1.2, 0), (-s, s + 1.2, 0)], [], [(0, 1, 2, 3)]); me.update()
    o = bpy.data.objects.new('VFX_shock', me); bpy.context.scene.collection.objects.link(o); o.location = (0, 0, 0.0015)
    me.materials.append(m); _camera_only(o)
    return o


def _shock_apply(o, f, layer):
    nd = o.data.materials[0].node_tree.nodes
    ev = [e for e in SHOCK if e['layer'] == layer and 0 <= (f - e['f']) / FPS < 2.4]
    o.hide_render = not ev
    if not ev: return
    e = ev[-1]; t = (f - e['f']) / FPS
    vals = dict(SW_CX=e['c'][0], SW_CY=e['c'][1], SW_SEED=e['f'] * 0.37,
                SW_RA=0.03 + RIPPLE_SPEED * t, SW_WA=0.006 + 0.014 * t,
                SW_EA=3.2 * e['amp'] * min(1.0, t / 0.05) * math.exp(-t / 0.62),
                SW_RB=0.05 + 3.4 * (1 - math.exp(-t / 0.42)), SW_WB=0.008 + 0.03 * t,
                SW_EB=(3.0 * e['amp'] * min(1.0, t / 0.04) * math.exp(-t / 0.22)) if e['fast'] else 0.0)
    for k, v in vals.items(): nd[k].outputs[0].default_value = v
    nd['SW_COL'].outputs[0].default_value = (*e['col'], 1)


# ------------------------------------------------------------------------------------------------ ribbons
def _ribbon(i, ev, strands=3, turns=2.3, n=240, wd=0.016):
    m, nt, N, M, V, C = _nt('MAT_vfx_ribbon_%d' % i)
    uv = N('ShaderNodeUVMap'); sep = N('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sep.inputs[0])
    s = M('SUBTRACT', V('RB_HEAD', -1.0), sep.outputs['X'])                                      # distance behind the comet head
    body = M('MULTIPLY', M('MULTIPLY', s, 90.0, clamp=True), M('POWER', 2.718, M('MULTIPLY', M('MAXIMUM', s, 0.0), -1.0 / 0.085)))
    v = M('SUBTRACT', M('MULTIPLY', sep.outputs['Y'], 2.0), 1.0); cross = M('SUBTRACT', 1.0, M('MULTIPLY', v, v))
    a = M('MULTIPLY', body, cross)
    col = N('ShaderNodeMix', data_type='RGBA'); nt.links.new(M('MULTIPLY', M('POWER', a, 3.0), 0.35), col.inputs[0])
    nt.links.new(C('RB_COL', ev['col']), col.inputs[6]); col.inputs[7].default_value = (1, 1, 1, 1)
    _additive(nt, N, col.outputs[2], M('MULTIPLY', a, V('RB_E')))
    vs, fs, uvs = [], [], []
    for j in range(strands):
        ph = 2 * math.pi * j / strands; o = len(vs)
        for k in range(n + 1):
            u = k / n; th = ph + 2 * math.pi * turns * u
            r = (1.0 - 0.28 * u) * (1 + 0.05 * math.sin(9 * u + j)); z = u ** 0.9
            w = wd * math.sin(math.pi * u) ** 0.4 * 0.5
            vs += [(r * math.cos(th), r * math.sin(th), z - w), (r * math.cos(th), r * math.sin(th), z + w)]
            uvs += [(u + 0.10 * j, 0.0), (u + 0.10 * j, 1.0)]
        fs += [(o + 2 * k, o + 2 * k + 2, o + 2 * k + 3, o + 2 * k + 1) for k in range(n)]
    me = bpy.data.meshes.new('vfx_ribbon_%d' % i); me.from_pydata(vs, [], fs); me.update()
    lay = me.uv_layers.new(name='UVMap')
    for lp in me.loops: lay.data[lp.index].uv = uvs[lp.vertex_index]
    o = bpy.data.objects.new('VFX_ribbon_%d' % i, me); bpy.context.scene.collection.objects.link(o)
    o.location = ev['at']; o.scale = ev['sc']; me.materials.append(m); _camera_only(o)
    return o


def _ribbon_apply(o, ev, f):
    u = (f - ev['a']) / float(ev['b'] - ev['a']); on = 0.0 <= u <= 1.0
    o.hide_render = not on
    if not on: return
    nd = o.data.materials[0].node_tree.nodes
    nd['RB_HEAD'].outputs[0].default_value = -0.02 + 1.75 * (0.35 * u + 0.65 * u * u)             # climbs, accelerates, the tail leaves through the top
    nd['RB_E'].outputs[0].default_value = ev['e'] * min(1.0, u / 0.08) * min(1.0, (1 - u) / 0.25)


# ------------------------------------------------------------------------------------------------ sparks
def _sparks(i, ev):
    rnd = random.Random(ev['seed']); m, nt, N, M, V, C = _nt('MAT_vfx_spark_%d' % i)
    _additive(nt, N, C('SP_COL', ev['col']), V('SP_E'))
    vs, fs, fly, drop = [], [], [], []
    OCT = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    for _ in range(ev['n']):
        az = rnd.uniform(0, 2 * math.pi); el = math.radians(rnd.uniform(*ev['el']))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        dist = rnd.uniform(*ev['dist']) * rnd.uniform(0.6, 1.0); g = rnd.uniform(0.05, 0.14) * ev['dist'][1] / 0.5
        c0 = d * ev['r0']; end = d * dist
        g = min(g, max(0.0, ev['at'][2] + c0.z + end.z - 0.012))                                   # never through the floor
        r = ev['size'] * rnd.uniform(0.6, 1.4); o = len(vs)
        vs += [c0 + Vector(p) * r for p in OCT]; fly += [end] * 6; drop += [Vector((0, 0, -g))] * 6
        fs += [(o + a, o + b, o + c) for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = bpy.data.meshes.new('vfx_spark_%d' % i); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new('VFX_spark_%d' % i, me); bpy.context.scene.collection.objects.link(o); o.location = ev['at']
    me.materials.append(m); _camera_only(o)
    o.shape_key_add(name='Basis'); kf = o.shape_key_add(name='fly'); kd = o.shape_key_add(name='drop')
    for k, v in enumerate(vs):
        kf.data[k].co = v + fly[k]; kd.data[k].co = v + drop[k]
    return o


def _spark_u(ev, f): return (f - ev['f']) / float(ev['life'])


# ------------------------------------------------------------------------------------------------ warp specks
def _warp(path, n=620, seed=21):
    rnd = random.Random(seed); m, nt, N, M, V, C = _nt('MAT_vfx_warp')
    _additive(nt, N, C('WP_COL', (0.30, 0.55, 1.0)), V('WP_E'))
    vs, fs = [], []
    OCT = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    made = 0
    while made < n:
        k = rnd.randrange(1, len(path) - 1); p = path[k]; t = (path[k + 1] - path[k - 1]).normalized()
        side = t.cross(Vector((0, 0, 1))).normalized(); up = side.cross(t)
        a = rnd.uniform(0, 2 * math.pi); rr = rnd.uniform(0.24, 0.80)
        c = p + side * (rr * math.cos(a)) + up * (rr * math.sin(a)) + t * rnd.uniform(-0.05, 0.05)
        if c.z < 0.015 or (Vector((c.x, c.y)) - Vector((0, 0))).length < 0.16 or (Vector((c.x, c.y)) - Vector((0, 2.7))).length < 0.42: continue
        r = rnd.uniform(0.0007, 0.0014); o = len(vs)
        vs += [c + Vector(q) * r for q in OCT]
        fs += [(o + a_, o + b_, o + c_) for a_, b_, c_ in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        made += 1
    me = bpy.data.meshes.new('vfx_warp'); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new('VFX_warp', me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); _camera_only(o)
    return o


# ------------------------------------------------------------------------------------------------ public
def build(layer, path=None):
    V = dict(layer=layer, shock=_shock(), ribbon=[], spark=[])
    for i, ev in enumerate(RIBBON):
        if ev['layer'] == layer: V['ribbon'].append((_ribbon(i, ev), ev))
    for i, ev in enumerate(SPARK):
        if ev['layer'] == layer: V['spark'].append((_sparks(i, ev), ev))
    if layer == 'red' and path: V['warp'] = _warp(path)
    return V


def bake(V, f):
    for o, ev in V['ribbon']:
        o.rotation_euler = (0, 0, math.radians(ev['spin'] * (f - ev['a']))); o.keyframe_insert('rotation_euler', frame=f)
    for o, ev in V['spark']:
        u = max(0.0, min(1.0, _spark_u(ev, f))); kb = o.data.shape_keys.key_blocks
        kb['fly'].value = 1 - (1 - u) ** 2.6; kb['drop'].value = u * u
        kb['fly'].keyframe_insert('value', frame=f); kb['drop'].keyframe_insert('value', frame=f)


def apply(V, f):
    _shock_apply(V['shock'], f, V['layer'])
    for o, ev in V['ribbon']: _ribbon_apply(o, ev, f)
    for o, ev in V['spark']:
        u = _spark_u(ev, f); on = 0.0 <= u < 1.0; o.hide_render = not on
        if on: o.data.materials[0].node_tree.nodes['SP_E'].outputs[0].default_value = ev['e'] * min(1.0, u / 0.04) * (1 - u) ** 1.6
    if 'warp' in V:
        e = mt_s5((f - WARP[0]) / 10.0) * (1 - mt_s5((f - (WARP[1] - 12)) / 12.0)); V['warp'].hide_render = e <= 0.001
        V['warp'].data.materials[0].node_tree.nodes['WP_E'].outputs[0].default_value = 12.0 * e


def mt_s5(u):
    u = max(0.0, min(1.0, u)); return u * u * u * (u * (6 * u - 15) + 10)
