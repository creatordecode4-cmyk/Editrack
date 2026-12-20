"""Faked liquid FX (no Mantaflow): ballistic point instances (fizz, droplets, bubbles) and a
parametric splash crown ("water bell"). All of them read time from a CLOCK empty
(location.x = seconds), so slow motion is just a baked time-warp curve and motion blur stays exact."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector
from .common import *


def make_clock(c=None, warp=None, f0=0, f1=TOTAL + 2):
    """warp(frame) -> seconds. Default: real time."""
    clk = empty('CLOCK', c=c)
    warp = warp or (lambda f: f / FPS)
    bake(clk, f0, f1, lambda f: dict(loc=(warp(f), 0, 0)), pad=1)
    return clk


# ----------------------------------------------------------------- materials
def mat_liquid(name='MAT_GrapeLiquid', color=(0.50, 0.06, 0.74), density=170.0):
    """Purple drink: clear refraction + violet absorption. Must be back-lit to glow."""
    m, n, l, b, out = new_mat(name)
    sset(b, Base_Color=(0.74, 0.50, 1.0, 1), Roughness=0.0, IOR=1.33, Transmission_Weight=1.0)
    # faint inner glow: stands in for the light a real back-lit drink scatters towards camera
    sset(b, Emission_Color=(0.30, 0.08, 0.85, 1), Emission_Strength=0.10)
    tr = N(n, 'ShaderNodeBsdfTransparent', (0, -300)); tr.inputs['Color'].default_value = (0.55, 0.30, 0.95, 1)
    lp = N(n, 'ShaderNodeLightPath', (-200, 300))
    mx = N(n, 'ShaderNodeMixShader', (200, 0))
    l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    va = N(n, 'ShaderNodeVolumeAbsorption', (200, -300))
    va.inputs['Color'].default_value = (*color, 1); va.inputs['Density'].default_value = density
    l.new(va.outputs[0], out.inputs['Volume'])
    return m


def mat_bubble():
    """Air bubble inside liquid (IOR 1/1.33)."""
    m, n, l, b, out = new_mat('MAT_Bubble')
    sset(b, Base_Color=(1, 1, 1, 1), Roughness=0.0, IOR=1.0 / 1.33, Transmission_Weight=1.0)
    tr = N(n, 'ShaderNodeBsdfTransparent', (0, -300))
    lp = N(n, 'ShaderNodeLightPath', (-200, 300))
    mx = N(n, 'ShaderNodeMixShader', (200, 0))
    l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    return m


def mat_mist(alpha=0.35, col=(0.9, 0.82, 1.0)):
    m, n, l, b, out = new_mat('MAT_FizzMist')
    sset(b, Base_Color=(*col, 1), Roughness=0.6, Subsurface_Weight=0.5, Subsurface_Scale=0.002)
    tr = N(n, 'ShaderNodeBsdfTransparent', (0, -300))
    mx = N(n, 'ShaderNodeMixShader', (200, 0)); mx.inputs[0].default_value = alpha
    l.new(tr.outputs[0], mx.inputs[1]); l.new(b.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], out.inputs['Surface'])
    return m


# ----------------------------------------------------------------- ballistic points
def gn_ballistic():
    g = bpy.data.node_groups.get('GN_Ballistic')
    if g:
        return g
    g, gi, go = gn_group('GN_Ballistic')
    gn_input(g, 'Clock', 'NodeSocketObject')
    gn_input(g, 'Gravity', 'NodeSocketVector', (0, 0, -9.81))
    gn_input(g, 'Tau', 'NodeSocketFloat', 1000.0)
    gn_input(g, 'Wobble', 'NodeSocketFloat', 0.0)
    gn_input(g, 'Material', 'NodeSocketMaterial')
    gn_input(g, 'Subdiv', 'NodeSocketInt', 2)
    n, l = g.nodes, g.links
    oi = N(n, 'GeometryNodeObjectInfo', (-700, 400)); l.new(gi.outputs['Clock'], oi.inputs['Object'])
    sx = N(n, 'ShaderNodeSeparateXYZ', (-500, 400)); l.new(oi.outputs['Location'], sx.inputs[0])

    def attr(name, typ):
        a = N(n, 'GeometryNodeInputNamedAttribute', (-700, 0)); a.data_type = typ
        a.inputs['Name'].default_value = name
        return a.outputs[0]
    v0, t0, life, size = attr('v0', 'FLOAT_VECTOR'), attr('t0', 'FLOAT'), attr('life', 'FLOAT'), attr('size', 'FLOAT')
    t = math_node(n, l, 'SUBTRACT', sx.outputs['X'], t0)
    tp = math_node(n, l, 'MAXIMUM', t, 0.0)
    ex = math_node(n, l, 'POWER', 2.718281828, math_node(n, l, 'DIVIDE', math_node(n, l, 'MULTIPLY', tp, -1.0), gi.outputs['Tau']))
    f = math_node(n, l, 'MULTIPLY', gi.outputs['Tau'], math_node(n, l, 'SUBTRACT', 1.0, ex))
    pos = N(n, 'GeometryNodeInputPosition', (-700, -300))
    idx = N(n, 'GeometryNodeInputIndex', (-700, -500))
    a = vmath(n, l, 'SCALE', v0, scale=f).outputs[0]
    gsc = vmath(n, l, 'SCALE', gi.outputs['Gravity'], scale=math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', tp, tp), 0.5)).outputs[0]
    ph = math_node(n, l, 'MULTIPLY', idx.outputs[0], 1.713)
    wx = math_node(n, l, 'SINE', math_node(n, l, 'MULTIPLY_ADD', tp, 5.0, ph))
    wy = math_node(n, l, 'COSINE', math_node(n, l, 'MULTIPLY_ADD', tp, 4.3, ph))
    wv = N(n, 'ShaderNodeCombineXYZ', (-100, -500)); l.new(wx, wv.inputs[0]); l.new(wy, wv.inputs[1])
    w = vmath(n, l, 'SCALE', wv.outputs[0], scale=gi.outputs['Wobble']).outputs[0]
    p = vmath(n, l, 'ADD', pos.outputs[0], a).outputs[0]
    p = vmath(n, l, 'ADD', p, gsc).outputs[0]
    p = vmath(n, l, 'ADD', p, w).outputs[0]
    alive = math_node(n, l, 'MULTIPLY', math_node(n, l, 'GREATER_THAN', t, 0.0), math_node(n, l, 'LESS_THAN', t, life))
    rise = math_node(n, l, 'DIVIDE', tp, 0.02, clamp=True)
    rise = math_node(n, l, 'MINIMUM', math_node(n, l, 'DIVIDE', tp, math_node(n, l, 'MULTIPLY', life, 0.08)), 1.0)
    fall = math_node(n, l, 'SUBTRACT', 1.0, math_node(n, l, 'POWER', math_node(n, l, 'DIVIDE', tp, life, clamp=True), 4.0))
    sc = math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', size, rise), math_node(n, l, 'MULTIPLY', fall, alive))
    m2p = N(n, 'GeometryNodeMeshToPoints', (100, 0)); l.new(gi.outputs['Geometry'], m2p.inputs[0])
    sp = N(n, 'GeometryNodeSetPosition', (300, 0)); l.new(m2p.outputs[0], sp.inputs['Geometry']); l.new(p, sp.inputs['Position'])
    ico = N(n, 'GeometryNodeMeshIcoSphere', (300, -300)); ico.inputs['Radius'].default_value = 1.0
    l.new(gi.outputs['Subdiv'], ico.inputs['Subdivisions'])
    sm = N(n, 'GeometryNodeSetShadeSmooth', (450, -300)); l.new(ico.outputs[0], sm.inputs[0])
    ip = N(n, 'GeometryNodeInstanceOnPoints', (550, 0))
    l.new(sp.outputs[0], ip.inputs['Points']); l.new(sm.outputs[0], ip.inputs['Instance']); l.new(sc, ip.inputs['Scale'])
    mt = N(n, 'GeometryNodeSetMaterial', (720, 0)); l.new(ip.outputs[0], mt.inputs['Geometry'])
    l.new(gi.outputs['Material'], mt.inputs['Material'])
    l.new(mt.outputs[0], go.inputs[0])
    return g


def particles(name, c, clock, mat, p0, v0, t0, life, size, gravity=(0, 0, -9.81), tau=1000.0, wobble=0.0,
              subdiv=2, parent=None):
    """p0, v0: (N,3) arrays; t0 (seconds on the clock), life (s), size (radius m): (N,) arrays."""
    p0 = np.asarray(p0, np.float32); nn = len(p0)
    me = bpy.data.meshes.new(name)
    me.vertices.add(nn)
    me.vertices.foreach_set('co', p0.ravel())
    add_attr(me, 'v0', 'FLOAT_VECTOR', 'POINT', v0)
    add_attr(me, 't0', 'FLOAT', 'POINT', t0)
    add_attr(me, 'life', 'FLOAT', 'POINT', life)
    add_attr(me, 'size', 'FLOAT', 'POINT', size)
    me.update()
    o = bpy.data.objects.new(name, me)
    if parent is not None:
        o.parent = parent
    link(o, c)
    md = o.modifiers.new('Ballistic', 'NODES'); md.node_group = gn_ballistic()
    gn_set(md, 'Clock', clock); gn_set(md, 'Gravity', gravity); gn_set(md, 'Tau', tau)
    gn_set(md, 'Wobble', wobble); gn_set(md, 'Material', mat); gn_set(md, 'Subdiv', subdiv)
    return o


def burst(rs, n, origin, axis=(0, 0, 1), speed=(0.5, 1.5), spread=0.4, t0=(0.0, 0.05), life=(0.3, 0.8),
          size=(0.0004, 0.0015), ring=0.0, size_pow=2.0):
    """helper: random cone burst. rs = np.random.RandomState"""
    axis = np.asarray(axis, np.float32); axis /= np.linalg.norm(axis)
    d = rs.normal(size=(n, 3)).astype(np.float32); d /= np.linalg.norm(d, axis=1)[:, None]
    d = axis[None, :] + spread * d
    d /= np.linalg.norm(d, axis=1)[:, None]
    sp = rs.uniform(speed[0], speed[1], n)
    p = np.tile(np.asarray(origin, np.float32), (n, 1))
    if ring > 0:
        a = rs.uniform(0, 2 * np.pi, n); rr = ring * np.sqrt(rs.uniform(0, 1, n))
        p[:, 0] += rr * np.cos(a); p[:, 1] += rr * np.sin(a)
    return (p, d * sp[:, None], rs.uniform(t0[0], t0[1], n), rs.uniform(life[0], life[1], n),
            size[0] + (size[1] - size[0]) * rs.uniform(0, 1, n) ** size_pow)


def radial_burst(rs, n, center, radius, z_range, speed=(0.4, 1.2), up=0.2, t0=(0, 0.02), life=(0.3, 0.7),
                 size=(0.0004, 0.0014)):
    """droplets flung outward from a cylinder surface (ring-spin snap)."""
    a = rs.uniform(0, 2 * np.pi, n)
    z = rs.uniform(z_range[0], z_range[1], n)
    p = np.stack([center[0] + radius * np.cos(a), center[1] + radius * np.sin(a), center[2] + z], 1)
    sp = rs.uniform(speed[0], speed[1], n)
    v = np.stack([np.cos(a) * sp, np.sin(a) * sp, rs.normal(up, 0.25, n) * sp], 1)
    return (p, v, rs.uniform(t0[0], t0[1], n), rs.uniform(life[0], life[1], n),
            size[0] + (size[1] - size[0]) * rs.uniform(0, 1, n) ** 2.2)


# ----------------------------------------------------------------- splash crown
def build_crown(c, clock, mat, start, origin=(0, 0, 0), r0=0.012, vr=0.30, vz=0.75, g=9.81, lobes=11,
                max_age=0.6, seed=0, thickness=0.0011, name='FX_Crown'):
    """Water-bell sheet: fluid leaves a ring (r0) with velocity (vr, vz); the sheet point at
    parameter v left the ring `v * age` seconds ago. Rim (v = 1) gets finger lobes."""
    g_, gi, go = gn_group('GN_Crown_' + name)
    gn_input(g_, 'Clock', 'NodeSocketObject')
    gn_input(g_, 'Start', 'NodeSocketFloat', start)
    n, l = g_.nodes, g_.links
    NU, NV = 128, 40
    grid = N(n, 'GeometryNodeMeshGrid', (-900, 300))
    sset(grid, Size_X=1.0, Size_Y=1.0, Vertices_X=NU, Vertices_Y=NV)
    pos = N(n, 'GeometryNodeInputPosition', (-900, 0))
    sp = N(n, 'ShaderNodeSeparateXYZ', (-750, 0)); l.new(pos.outputs[0], sp.inputs[0])
    u = math_node(n, l, 'ADD', sp.outputs['X'], 0.5)
    v = math_node(n, l, 'ADD', sp.outputs['Y'], 0.5)
    oi = N(n, 'GeometryNodeObjectInfo', (-900, 600)); l.new(gi.outputs['Clock'], oi.inputs['Object'])
    sx = N(n, 'ShaderNodeSeparateXYZ', (-750, 600)); l.new(oi.outputs['Location'], sx.inputs[0])
    age = math_node(n, l, 'SUBTRACT', sx.outputs['X'], gi.outputs['Start'])
    age = math_node(n, l, 'MINIMUM', math_node(n, l, 'MAXIMUM', age, 0.0), max_age)
    ang = math_node(n, l, 'MULTIPLY', u, 2 * math.pi)
    cu, su = math_node(n, l, 'COSINE', ang), math_node(n, l, 'SINE', ang)
    # periodic noise around the ring
    cv = N(n, 'ShaderNodeCombineXYZ', (-500, 300)); l.new(cu, cv.inputs[0]); l.new(su, cv.inputs[1])
    cv.inputs[2].default_value = seed * 3.7
    nz = N(n, 'ShaderNodeTexNoise', (-350, 300)); sset(nz, Scale=1.1, Detail=1.0); l.new(cv.outputs[0], nz.inputs['Vector'])
    nz2 = N(n, 'ShaderNodeTexNoise', (-350, 100)); sset(nz2, Scale=1.7, Detail=1.0)
    cv2 = vmath(n, l, 'ADD', cv.outputs[0], (5.2, 1.3, 0.7)).outputs[0]; l.new(cv2, nz2.inputs['Vector'])
    n1 = math_node(n, l, 'SUBTRACT', nz.outputs[0], 0.5)
    n2 = math_node(n, l, 'SUBTRACT', nz2.outputs[0], 0.5)
    vr_u = math_node(n, l, 'MULTIPLY_ADD', n1, vr * 0.28, vr)
    vz_u = math_node(n, l, 'MULTIPLY_ADD', n2, vz * 0.22, vz)
    tau = math_node(n, l, 'MULTIPLY', v, age)
    # rim fingers
    lob = math_node(n, l, 'SINE', math_node(n, l, 'MULTIPLY_ADD', ang, float(lobes), math_node(n, l, 'MULTIPLY', n1, 3.0)))
    lob = math_node(n, l, 'MULTIPLY_ADD', lob, 0.5, 0.5)
    lob = math_node(n, l, 'POWER', lob, 2.0)
    rimw = math_node(n, l, 'POWER', v, 9.0)
    fing = math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', lob, rimw), math_node(n, l, 'MULTIPLY', age, 0.07))
    r = math_node(n, l, 'ADD', math_node(n, l, 'MULTIPLY_ADD', vr_u, tau, r0), fing)
    z = math_node(n, l, 'MULTIPLY_ADD', vz_u, tau, math_node(n, l, 'MULTIPLY', math_node(n, l, 'MULTIPLY', tau, tau), -0.5 * g))
    z = math_node(n, l, 'ADD', z, math_node(n, l, 'MULTIPLY', fing, 0.6))
    out = N(n, 'ShaderNodeCombineXYZ', (300, 0))
    l.new(math_node(n, l, 'MULTIPLY', r, cu), out.inputs[0]); l.new(math_node(n, l, 'MULTIPLY', r, su), out.inputs[1])
    l.new(z, out.inputs[2])
    off = vmath(n, l, 'ADD', out.outputs[0], tuple(origin)).outputs[0]
    spn = N(n, 'GeometryNodeSetPosition', (500, 0)); l.new(grid.outputs['Mesh'], spn.inputs['Geometry']); l.new(off, spn.inputs['Position'])
    mg = N(n, 'GeometryNodeMergeByDistance', (650, 0)); l.new(spn.outputs[0], mg.inputs['Geometry'])
    mg.inputs['Distance'].default_value = 0.00001
    sm = N(n, 'GeometryNodeSetShadeSmooth', (780, 0)); l.new(mg.outputs[0], sm.inputs[0])
    smt = N(n, 'GeometryNodeSetMaterial', (900, 0)); smt.inputs['Material'].default_value = mat
    l.new(sm.outputs[0], smt.inputs['Geometry'])
    l.new(smt.outputs[0], go.inputs[0])
    me = bpy.data.meshes.new(name); me.vertices.add(1)
    o = bpy.data.objects.new(name, me); link(o, c)
    md = o.modifiers.new('Crown', 'NODES'); md.node_group = g_
    gn_set(md, 'Clock', clock); gn_set(md, 'Start', start)
    add_mod(o, 'SOLIDIFY', thickness=thickness, offset=0.0, use_rim=True, use_even_offset=False)
    add_mod(o, 'SUBSURF', levels=1, render_levels=2)
    me.materials.append(mat)
    return o


def crown_rim_state(u, age, r0, vr, vz, g=9.81):
    """python mirror of the rim (v = 1) position/velocity without noise; used to seed droplets."""
    r = r0 + vr * age; z = vz * age - 0.5 * g * age * age
    return r, z, vr, vz - g * age
