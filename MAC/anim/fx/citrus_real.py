"""Shot 6 fix item 15: real citrus slices (orange / lemon) + juice spray.

The shot-6 base slices read as toys: domed, uniformly coloured segments with thick white spokes, a smooth
plastic rind, neon colours. Here (geometry from shots.s06._revolve / _rrect / _wedge_outline / _pillow,
only the parameters differ):
  - PEEL (flavedo): oil glands = Voronoi pits ~0.9 mm apart in object space (darker, more saturated,
    oily-glossy, a touch more translucent at each gland; they also show as dots in the cut rind band),
    a fine dimpled orange-peel texture and low-frequency colour mottling; waxy coat; light subsurface.
  - PITH (albedo): spongy, moist, subsurface white-cream, fine cellular bump.
  - SEGMENT MEMBRANES (septa + core): thin translucent cream walls, wet.
  - FLESH: a nearly FLAT knife-cut face (not domed pillows) made of JUICE VESICLES: elongated cells radial
    in polar arc-length coordinates (orange ~3.4 x 1.1 mm, lemon ~2.6 x 0.9 mm), each cell its own shade and
    its own wet dome (coat normal) -> the cut face sparkles in broken glints, thin pale cell walls between
    them, strong subsurface (light glows through the segment), some transmission.
  - irregular slices: a slightly out-of-round outline, a non-parallel cut (thickness wedge), pips.
  - natural colours: no neon (peel / flesh albedos picked from photographed fruit, kept inside the
    light look), lemon less green.
juice_spray(): fine pale juice droplets flung from the flesh edge (fx.liquid_surf.shard_drops + mat_drop).
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import lib
from fx import liquid_surf as LS

COL = {
    # phase-3 step 2: vesicles ~2x (they must resolve at screen size), darker flesh between cells, amber
    # translucent membranes (not cream spokes), cream-translucent pith, 1.3 mm oil glands, lemon de-greened
    "orange": dict(peel=(0.80, 0.235, 0.026), peel2=(0.70, 0.185, 0.018), gland=(0.58, 0.13, 0.010),
                   pith=(0.80, 0.66, 0.46), pith_in=(0.84, 0.50, 0.20), memb=(0.80, 0.55, 0.30),
                   flesh=(0.78, 0.26, 0.032), flesh2=(0.55, 0.15, 0.015), juice=(0.86, 0.37, 0.07),
                   wall=(0.80, 0.42, 0.14), vesicle=(0.0090, 0.0025), gland_d=0.0013, trans=0.15, sss=0.0030),
    "lemon": dict(peel=(0.84, 0.60, 0.075), peel2=(0.74, 0.58, 0.05), gland=(0.70, 0.47, 0.035),
                  pith=(0.84, 0.78, 0.56), pith_in=(0.84, 0.70, 0.34), memb=(0.82, 0.70, 0.40),
                  flesh=(0.88, 0.69, 0.23), flesh2=(0.80, 0.59, 0.16), juice=(0.90, 0.76, 0.36),
                  wall=(0.84, 0.74, 0.44), vesicle=(0.0072, 0.0019), gland_d=0.0011, trans=0.02, sss=0.0016),
}


class _NT:
    def __init__(self, m):
        self.nt = m.node_tree; self.N = self.nt.nodes; self.L = self.nt.links.new

    def math(self, op, a, b=None):
        n = self.N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.L(v, n.inputs[i])
        return n.outputs[0]

    def mr(self, v, a, b, c=0.0, d=1.0):
        n = self.N.new("ShaderNodeMapRange"); n.clamp = True; n.interpolation_type = "SMOOTHSTEP"
        self.L(v, n.inputs["Value"])
        for k, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            n.inputs[k].default_value = val
        return n.outputs["Result"]

    def mix(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.clamp_factor = True
        self.L(fac, n.inputs["Factor"])
        for k, v in (("A", a), ("B", b)):
            if isinstance(v, tuple):
                n.inputs[k].default_value = (*v, 1)
            else:
                self.L(v, n.inputs[k])
        return n.outputs["Result"]

    def bump(self, h, strength, dist, normal=None):
        b = self.N.new("ShaderNodeBump"); b.inputs["Strength"].default_value = strength
        b.inputs["Distance"].default_value = dist
        self.L(h, b.inputs["Height"])
        if normal is not None:
            self.L(normal, b.inputs["Normal"])
        return b.outputs["Normal"]

    def obj(self):
        tc = self.N.new("ShaderNodeTexCoord"); return tc.outputs["Object"]


def mat_peel(name, kind):
    c = COL[kind]
    m, b = lib._principled(name)
    t = _NT(m)
    P = t.obj()
    gl = t.N.new("ShaderNodeTexVoronoi"); gl.voronoi_dimensions = "3D"
    gl.inputs["Scale"].default_value = 1.0 / c["gland_d"]; gl.inputs["Randomness"].default_value = 0.85
    t.L(P, gl.inputs["Vector"])
    gland = t.mr(gl.outputs["Distance"], 0.42, 0.10)                     # 1 in a gland pit
    dim = t.N.new("ShaderNodeTexNoise"); dim.inputs["Scale"].default_value = 520.0; dim.inputs["Detail"].default_value = 3.0
    t.L(P, dim.inputs["Vector"])
    mot = t.N.new("ShaderNodeTexNoise"); mot.inputs["Scale"].default_value = 60.0; mot.inputs["Detail"].default_value = 2.0
    t.L(P, mot.inputs["Vector"])
    col = t.mix(t.mr(mot.outputs["Fac"], 0.35, 0.68), c["peel2"], c["peel"])
    col = t.mix(t.math("MULTIPLY", gland, 0.75), col, c["gland"])
    t.L(col, b.inputs["Base Color"])
    t.L(t.mr(gland, 0.0, 1.0, 0.40, 0.20), b.inputs["Roughness"])          # oily glands, waxy-matte between
    b.inputs["Subsurface Weight"].default_value = 0.18
    t.L(t.mr(gland, 0.0, 1.0, 0.15, 0.45), b.inputs["Subsurface Weight"])
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.15)
    b.inputs["Subsurface Scale"].default_value = 0.0010
    b.inputs["Coat Weight"].default_value = 0.30
    b.inputs["Coat Roughness"].default_value = 0.16
    h = t.math("ADD", t.math("MULTIPLY", gland, -0.8), t.math("MULTIPLY", dim.outputs["Fac"], 0.5))
    nrm = t.bump(h, 0.9, 0.00032)
    t.L(nrm, b.inputs["Normal"]); t.L(nrm, b.inputs["Coat Normal"])
    return m


def _radius(t, mode):
    """object-space radius: 'cyl' = distance from the slice axis (Z), 'sph' = from the fruit centre."""
    P = t.obj()
    if mode == "cyl":
        sp = t.N.new("ShaderNodeSeparateXYZ"); t.L(P, sp.inputs[0])
        cx = t.N.new("ShaderNodeCombineXYZ"); t.L(sp.outputs["X"], cx.inputs["X"]); t.L(sp.outputs["Y"], cx.inputs["Y"])
        P = cx.outputs[0]
    ln = t.N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; t.L(P, ln.inputs[0])
    return ln.outputs["Value"]


def mat_pith(name, kind, key="pith", wet=0.35, ring=None, translucent=0.0):
    """Spongy albedo / membrane. ring = (mode, r_in, width): the pith band gets an irregular, fibrous,
    orange-tinged translucent inner boundary toward the flesh and radial fibre streaks (not a uniform
    bright ring). translucent: transmission weight (thin membranes)."""
    c = COL[kind]
    m, b = lib._principled(name)
    t = _NT(m)
    P = t.obj()
    nz = t.N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1400.0; nz.inputs["Detail"].default_value = 2.0
    t.L(P, nz.inputs["Vector"])
    vo = t.N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.inputs["Scale"].default_value = 2200.0
    t.L(P, vo.inputs["Vector"])
    base = c[key]
    col = t.mix(t.mr(nz.outputs["Fac"], 0.3, 0.7), tuple(x * 0.90 for x in base), base)
    if ring is not None:
        mode, r_in, w = ring
        r = _radius(t, mode)
        # fibrous warp: noise stretched along the radius (fibres run radially through the albedo)
        fw = t.N.new("ShaderNodeTexNoise"); fw.inputs["Scale"].default_value = 260.0; fw.inputs["Detail"].default_value = 4.0
        fw.inputs["Roughness"].default_value = 0.6
        t.L(P, fw.inputs["Vector"])
        q = t.math("DIVIDE", t.math("SUBTRACT", r, r_in), w)                     # 0 at the flesh .. 1 at the peel
        qw = t.math("ADD", q, t.math("MULTIPLY", t.math("SUBTRACT", fw.outputs["Fac"], 0.5), 1.1))
        inner = t.mr(qw, 0.55, 0.12)                                             # ragged juicy inner edge
        outer = t.mr(q, 0.70, 1.0)                                               # flavedo tint toward the peel
        col = t.mix(t.math("MULTIPLY", inner, 0.85), col, c["pith_in"])
        col = t.mix(t.math("MULTIPLY", outer, 0.45), col, c["peel2"])
        # radial fibre streaks
        col = t.mix(t.math("MULTIPLY", t.mr(fw.outputs["Fac"], 0.45, 0.62), 0.18), col, tuple(x * 0.80 for x in base))
    # (no transmission on the thick albedo: refraction showed the taupe world through it -> a grey ring;
    # the translucency is subsurface)
    b.inputs["Transmission Weight"].default_value = translucent
    t.L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Subsurface Weight"].default_value = 0.85
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.80, 0.50)
    b.inputs["Subsurface Scale"].default_value = 0.0030
    b.inputs["Coat Weight"].default_value = wet
    b.inputs["Coat Roughness"].default_value = 0.06
    b.inputs["IOR"].default_value = 1.36
    h = t.math("ADD", t.math("MULTIPLY", nz.outputs["Fac"], 0.5), t.math("MULTIPLY", vo.outputs["Distance"], 0.5))
    t.L(t.bump(h, 0.3, 0.00015), b.inputs["Normal"])
    return m


def mat_flesh(name, kind):
    """Juice vesicles in polar arc-length coordinates (slice centre = object origin, slice in XY)."""
    c = COL[kind]
    m, b = lib._principled(name)
    t = _NT(m)
    sp = t.N.new("ShaderNodeSeparateXYZ"); t.L(t.obj(), sp.inputs[0])
    at = t.math("ARCTAN2", sp.outputs["Y"], sp.outputs["X"])
    cx = t.N.new("ShaderNodeCombineXYZ"); t.L(sp.outputs["X"], cx.inputs["X"]); t.L(sp.outputs["Y"], cx.inputs["Y"])
    ln = t.N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; t.L(cx.outputs[0], ln.inputs[0])
    r = ln.outputs["Value"]
    vl, vw = c["vesicle"]
    pv = t.N.new("ShaderNodeCombineXYZ")
    t.L(t.math("DIVIDE", r, vl), pv.inputs["X"])
    t.L(t.math("DIVIDE", t.math("MULTIPLY", at, r), vw), pv.inputs["Y"])
    t.L(t.math("DIVIDE", sp.outputs["Z"], vw * 0.9), pv.inputs["Z"])
    v1 = t.N.new("ShaderNodeTexVoronoi"); v1.voronoi_dimensions = "3D"; v1.inputs["Scale"].default_value = 1.0
    v1.inputs["Randomness"].default_value = 0.9
    t.L(pv.outputs[0], v1.inputs["Vector"])
    v2 = t.N.new("ShaderNodeTexVoronoi"); v2.voronoi_dimensions = "3D"; v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Scale"].default_value = 1.0; v2.inputs["Randomness"].default_value = 0.9
    t.L(pv.outputs[0], v2.inputs["Vector"])
    rc = t.N.new("ShaderNodeSeparateColor"); t.L(v1.outputs["Color"], rc.inputs[0])
    wn = t.N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 300.0; wn.inputs["Detail"].default_value = 2.0
    t.L(t.obj(), wn.inputs["Vector"])
    # thin, broken vesicle walls (a uniform pale net reads as crazy paving, not pulp)
    wall = t.math("MULTIPLY", t.mr(v2.outputs["Distance"], 0.045, 0.0), t.mr(wn.outputs["Fac"], 0.35, 0.65))
    dome = t.math("SUBTRACT", 1.0, t.math("POWER", t.math("MINIMUM", v1.outputs["Distance"], 1.0), 2.0))
    col = t.mix(rc.outputs[0], c["flesh2"], c["flesh"])
    col = t.mix(t.mr(rc.outputs[1], 0.78, 0.98), col, c["juice"])          # a few juicier, paler sacs
    col = t.mix(t.math("MULTIPLY", wall, 0.35), col, c["wall"])
    # the flesh pales toward the segment centre line (thinner, juicier) -> radial tone gradient
    t.L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["IOR"].default_value = 1.36
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.62, 0.35)      # flat-ish radii: red-only bleed
    b.inputs["Subsurface Scale"].default_value = 0.0030                  # shifted thin flesh toward yellow
    b.inputs["Transmission Weight"].default_value = c["trans"]      # lemon ~0: the taupe seen through -> olive
    b.inputs["Subsurface Scale"].default_value = c["sss"]
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Coat IOR"].default_value = 1.34
    h = t.math("ADD", t.math("MULTIPLY", dome, 0.8), t.math("MULTIPLY", wall, -0.45))
    nrm = t.bump(h, 0.8, 0.00045)
    t.L(nrm, b.inputs["Normal"]); t.L(nrm, b.inputs["Coat Normal"])
    return m


def mat_flesh_wedge(name, kind, Rf, zs=0.93):
    """Flesh of a wedge cut through the poles (fruit axis = object Z, centre = origin). On the two polar cut
    faces: juice vesicles radial from the fruit centre (they fan out from the core toward the rind),
    1-2 crescent segment membranes per face running pole to pole (where the knife crosses the curved
    septa), a translucent pale core strip along the axis and a ragged, juicy transition into the pith."""
    c = COL[kind]
    m, b = lib._principled(name)
    t = _NT(m)
    P = t.obj()
    sp = t.N.new("ShaderNodeSeparateXYZ"); t.L(P, sp.inputs[0])
    X, Y, Z = sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]
    rho = t.math("SQRT", t.math("ADD", t.math("MULTIPLY", X, X), t.math("MULTIPLY", Y, Y)))
    ln = t.N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; t.L(P, ln.inputs[0])
    rs = ln.outputs["Value"]
    theta = t.math("ARCTAN2", rho, Z)                       # polar angle
    phi = t.math("ARCTAN2", Y, X)
    vl, vw = c["vesicle"]
    pv = t.N.new("ShaderNodeCombineXYZ")
    t.L(t.math("DIVIDE", rs, vl), pv.inputs["X"])
    t.L(t.math("DIVIDE", t.math("MULTIPLY", theta, rs), vw), pv.inputs["Y"])
    t.L(t.math("DIVIDE", t.math("MULTIPLY", phi, rho), vw), pv.inputs["Z"])
    v1 = t.N.new("ShaderNodeTexVoronoi"); v1.voronoi_dimensions = "3D"; v1.inputs["Randomness"].default_value = 0.9
    t.L(pv.outputs[0], v1.inputs["Vector"])
    v2 = t.N.new("ShaderNodeTexVoronoi"); v2.voronoi_dimensions = "3D"; v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Randomness"].default_value = 0.9
    t.L(pv.outputs[0], v2.inputs["Vector"])
    rc = t.N.new("ShaderNodeSeparateColor"); t.L(v1.outputs["Color"], rc.inputs[0])
    wn = t.N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 300.0; wn.inputs["Detail"].default_value = 2.0
    t.L(P, wn.inputs["Vector"])
    wall = t.math("MULTIPLY", t.mr(v2.outputs["Distance"], 0.045, 0.0), t.mr(wn.outputs["Fac"], 0.35, 0.65))
    dome = t.math("SUBTRACT", 1.0, t.math("POWER", t.math("MINIMUM", v1.outputs["Distance"], 1.0), 2.0))
    # normalised radial position inside the (oblate) flesh ball: q = 0 on the axis .. 1 at the pith
    zz = t.math("DIVIDE", Z, zs)
    rmax = t.math("SQRT", t.math("MAXIMUM", t.math("SUBTRACT", Rf * Rf, t.math("MULTIPLY", zz, zz)), 1e-8))
    q = t.math("DIVIDE", rho, rmax)
    lo = t.N.new("ShaderNodeTexNoise"); lo.inputs["Scale"].default_value = 45.0; lo.inputs["Detail"].default_value = 2.0
    t.L(P, lo.inputs["Vector"])
    qw = t.math("ADD", q, t.math("MULTIPLY", t.math("SUBTRACT", lo.outputs["Fac"], 0.5), 0.10))
    memb = None
    for k, fade in ((0.40, 0.30), (0.71, 0.55)):
        dist = t.math("MULTIPLY", t.math("ABSOLUTE", t.math("SUBTRACT", qw, k)), rmax)       # metres
        line = t.mr(dist, 0.00055, 0.00010)
        brk = t.N.new("ShaderNodeTexNoise"); brk.inputs["Scale"].default_value = 70.0 + 40 * k
        t.L(P, brk.inputs["Vector"])
        line = t.math("MULTIPLY", line, t.mr(brk.outputs["Fac"], fade - 0.12, fade + 0.04))  # crescents fade in/out
        memb = line if memb is None else t.math("MAXIMUM", memb, line)
    core = t.mr(t.math("ADD", rho, t.math("MULTIPLY", t.math("SUBTRACT", lo.outputs["Fac"], 0.5), 0.0008)),
                0.0013, 0.0006)
    edge = t.mr(qw, 0.90, 0.985)                                # ragged juicy transition into the pith
    col = t.mix(rc.outputs[0], c["flesh2"], c["flesh"])
    col = t.mix(t.mr(rc.outputs[1], 0.78, 0.98), col, c["juice"])
    col = t.mix(t.math("MULTIPLY", wall, 0.35), col, c["wall"])
    col = t.mix(t.math("MULTIPLY", memb, 0.65), col, c["memb"])
    col = t.mix(t.math("MULTIPLY", edge, 0.80), col, c["pith_in"])
    col = t.mix(t.math("MULTIPLY", core, 0.6), col, c["memb"])                 # thin amber core, not a white strip
    t.L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["IOR"].default_value = 1.36
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.62, 0.35)
    b.inputs["Subsurface Scale"].default_value = 0.0030
    b.inputs["Transmission Weight"].default_value = 0.04
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.02
    b.inputs["Coat IOR"].default_value = 1.34
    smooth_ = t.math("SUBTRACT", 1.0, t.math("MAXIMUM", memb, core))
    h = t.math("ADD", t.math("MULTIPLY", t.math("MULTIPLY", dome, 0.8), smooth_), t.math("MULTIPLY", wall, -0.45))
    h = t.math("ADD", h, t.math("MULTIPLY", memb, 0.35))         # membranes stand a hair proud
    nrm = t.bump(h, 0.8, 0.00045)
    t.L(nrm, b.inputs["Normal"]); t.L(nrm, b.inputs["Coat Normal"])
    return m


def mat_seed(name):
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.86, 0.80, 0.62, 1)
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Subsurface Weight"].default_value = 0.5
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.9, 0.6)
    b.inputs["Subsurface Scale"].default_value = 0.001
    b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.05
    return m


_MATS = {}
SLICE_DIM = {"orange": (0.031, 0.0068, 10, 0.0017, 0.0030), "lemon": (0.025, 0.0060, 9, 0.0013, 0.0022)}


def mats(kind):
    if kind not in _MATS:
        tag = kind.title()
        R, _, _, pw, pi_ = SLICE_DIM[kind]
        _MATS[kind] = dict(peel=mat_peel(f"MAT_RealPeel_{tag}", kind),
                           pith=mat_pith(f"MAT_RealPith_{tag}", kind, ring=("cyl", R - pw - pi_, pi_ + 0.0003)),
                           memb=mat_pith(f"MAT_RealMemb_{tag}", kind, key="memb", wet=0.8),
                           flesh=mat_flesh(f"MAT_RealFlesh_{tag}", kind),
                           seed=mat_seed(f"MAT_RealSeed_{tag}"))
    return _MATS[kind]


def _wedge_outline_taper(a0, a1, r0, r1, g_in, g_out, bend0=0.0, bend1=0.0, n_side=7, n_arc=12):
    """Segment outline whose membrane gaps taper (wide at the core, a hair at the rind) and whose side
    walls bow a little (real septa are not straight spokes). Same winding as s06._wedge_outline."""
    from shots import s06

    def edge(a, rho, side):
        q = (rho - r0) / (r1 - r0)
        g = (g_in + (g_out - g_in) * q) / 2
        aa = a + (bend0 if side > 0 else bend1) * math.sin(math.pi * q)
        return Vector((rho * math.cos(aa), rho * math.sin(aa))) + g * side * Vector((-math.sin(aa), math.cos(aa)))
    pts = [edge(a0, r0 + (r1 - r0) * i / n_side, 1) for i in range(n_side + 1)]
    b0, b1 = a0 + math.asin(min(0.9, g_out / 2 / r1)), a1 - math.asin(min(0.9, g_out / 2 / r1))
    for i in range(1, n_arc):
        a = b0 + (b1 - b0) * i / n_arc
        pts.append(Vector((r1 * math.cos(a), r1 * math.sin(a))))
    pts += [edge(a1, r0 + (r1 - r0) * i / n_side, -1) for i in range(n_side, -1, -1)]
    return s06._chaikin(pts, 2)


def _irregular(o, rnd, R):
    """Out-of-round outline (low harmonics) + a slightly non-parallel knife cut (thickness wedge)."""
    a1, a2 = rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)
    e2, e3 = rnd.uniform(0.010, 0.022), rnd.uniform(0.004, 0.010)
    sx, sy = rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05)
    for v in o.data.vertices:
        x, y, z = v.co
        a = math.atan2(y, x)
        f = 1.0 + e2 * math.sin(2 * a + a1) + e3 * math.sin(3 * a + a2)
        v.co.x, v.co.y = x * f, y * f
        v.co.z = z * (1.0 + (sx * x + sy * y) / R)


def make_citrus_real(name, kind="orange", seed=0):
    """Real citrus wheel in its own XY plane (thickness along local Z), origin = centre. Root empty."""
    from shots import s06
    rnd = random.Random(seed)
    M = mats(kind)
    R, T, nseg, peel_w, pith_w = SLICE_DIM[kind]
    h = T / 2
    root = s06.new_empty(name)
    root.empty_display_size = R
    peel = s06.obj_from_bm(name + "_Peel", s06._revolve(s06._rrect(R - peel_w, R, h, 0.0009, 3), 96))
    pith = s06.obj_from_bm(name + "_Pith", s06._revolve(s06._rrect(R - peel_w - pith_w, R - peel_w + 0.0003, h * 0.97, 0.0006, 2), 96))
    memb = s06.obj_from_bm(name + "_Memb", s06._revolve(s06._rrect(0.0004, R - peel_w - pith_w + 0.0006, h * 0.80, 0.0005, 2), 64))
    core = s06.obj_from_bm(name + "_Core", s06._revolve(s06._rrect(0.0, 0.0024, h * 0.96, 0.0006, 2), 24))
    parts = [(peel, "peel"), (pith, "pith"), (memb, "memb"), (core, "memb")]
    r0, r1 = 0.0022, R - peel_w - pith_w - 0.0002
    bm_all = bmesh.new()
    off = math.pi
    for i in range(nseg):
        a0 = off + 2 * math.pi * i / nseg; a1 = off + 2 * math.pi * (i + 1) / nseg
        jit = 0.0 if i in (0, nseg - 1) else rnd.uniform(-0.05, 0.05) * (a1 - a0)
        # tapered, slightly bowed membranes (same bow on both walls of one septum: seeded by the septum)
        bow = random.Random(seed * 31 + i).uniform(-0.05, 0.05)
        bow1 = random.Random(seed * 31 + (i + 1) % nseg).uniform(-0.05, 0.05)
        outl = _wedge_outline_taper(a0 + jit, a1 + jit * 0.5, r0, r1 * rnd.uniform(0.99, 1.0), 0.0010, 0.00028,
                                    bow, bow1)
        seg = s06._pillow(outl, h * rnd.uniform(0.95, 0.99), h * 0.90, K=3)
        me = bpy.data.meshes.new("tmp"); seg.to_mesh(me); seg.free()
        bm_all.from_mesh(me); bpy.data.meshes.remove(me)
    flesh = s06.obj_from_bm(name + "_Flesh", bm_all)
    parts.append((flesh, "flesh"))
    # pips: pale teardrops half-exposed in a segment or two
    n_pips = rnd.choice((0, 1, 1, 2)) if kind == "lemon" else rnd.choice((0, 0, 1))
    for k in range(n_pips):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0)
        ai = off + 2 * math.pi * (rnd.randrange(nseg) + 0.5) / nseg
        rr = r0 + (r1 - r0) * rnd.uniform(0.25, 0.45)
        L_, W_ = (0.0045, 0.0022) if kind == "lemon" else (0.005, 0.0026)
        for v in bm.verts:
            x, y, z = v.co
            sx = L_ / 2 * (1.0 + 0.25 * x)                     # teardrop along the radius
            p = Vector((x * sx, y * W_ / 2, z * W_ / 3))
            v.co = Vector((p.x * math.cos(ai) - p.y * math.sin(ai), p.x * math.sin(ai) + p.y * math.cos(ai), p.z))
            v.co += Vector((rr * math.cos(ai), rr * math.sin(ai), (h * 0.80) * (1 if k % 2 == 0 else -1)))
        pip = s06.obj_from_bm(f"{name}_Pip{k}", bm)
        parts.append((pip, "seed"))
    for o, mk in parts:
        lib.link(o, M[mk]); s06.child(o, root)
    irr = random.Random(seed + 500)
    state = irr.getstate()
    for o, _ in parts:
        irr.setstate(state)                                    # same distortion for every layer
        _irregular(o, irr, R)
    return root


def juice_spray(name, sources, f0, f1, rnd, n_per=9, speed=(0.00006, 0.00022), size=(0.0007, 0.0022),
                mat=None, fl=(0.8, 1.0), stretch=2.0, max_stretch=2.0, keep=None):
    """sources: [(M_of(f) -> world Matrix of the slice root, R)]. Drops leave the flesh edge in the slice
    plane (plus a bit off-plane), some already in flight at the cut-in. World space."""
    drops = []
    for src in sources:
        M_of, R = src[0], src[1]
        emit = src[2] if len(src) > 2 else None
        n = src[3] if len(src) > 3 else n_per
        for k in range(n):
            t0 = rnd.uniform(f0 - 60, f0 - 4)          # flung off with the boom: in flight at the cut-in
            try:
                Mf = M_of(int(round(t0)))             # where the slice was when the drop left it
            except KeyError:                          # (camera-relative paths only exist in the shot)
                Mf = M_of(max(f0, min(f1, int(t0))))
            if emit is not None:
                pl, dl = emit(rnd)
            else:
                a = rnd.uniform(0, 2 * math.pi)
                rl = R * rnd.uniform(0.55, 0.92)
                pl = Vector((rl * math.cos(a), rl * math.sin(a), rnd.uniform(-0.002, 0.002)))
                dl = Vector((math.cos(a), math.sin(a), rnd.gauss(0, 0.45))).normalized()
            p = Mf @ pl
            d = (Mf.to_3x3() @ dl).normalized()
            r = rnd.uniform(*size)
            drops.append(dict(p=p - d * 0.0, v=d * rnd.uniform(*speed), t0=t0, r=r, fl=rnd.uniform(*fl),
                              roll=rnd.uniform(0, 6.28)))
    if keep is not None:
        drops = [dd for dd in drops if keep(dd)]
    if mat is None:
        mat = LS.mat_drop(name + "_Mat", tint=(1.0, 0.95, 0.82), absorb=(1.0, 0.80, 0.45), density=30.0,
                          emit=(1.0, 0.78, 0.40), emit_strength=0.10)
    o = LS.shard_drops(name, drops, mat, gravity=-0.000004, stretch=stretch, max_stretch=max_stretch, subdiv=2)
    return o


def _sector_solid(r_out, r_in, alpha, n_theta=28, n_phi=14, cap=True):
    """Closed solid: the part of a sphere shell r_in..r_out (r_in = 0 -> full ball) between longitudes
    0..alpha about Z. Profile (r, z) revolved over the sector, both planar cut faces capped (ngons)."""
    prof = [(r_out * math.sin(math.pi * i / n_theta), r_out * math.cos(math.pi * i / n_theta)) for i in range(n_theta + 1)]
    if r_in > 0:
        prof += [(r_in * math.sin(math.pi * i / n_theta), r_in * math.cos(math.pi * i / n_theta)) for i in range(n_theta, -1, -1)]
    bm = bmesh.new()
    rings = []
    for j in range(n_phi + 1):
        a = alpha * j / n_phi
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    n = len(prof)
    for j in range(n_phi):
        A, B = rings[j], rings[j + 1]
        for i in range(n):
            k = (i + 1) % n
            if r_in <= 0 and i == n - 1:
                continue                         # ball: the axis edge closes through the caps
            bm.faces.new((A[i], B[i], B[k], A[k]))
    caps = []
    if cap:
        caps = [bm.faces.new(rings[0]), bm.faces.new(list(reversed(rings[-1])))]
    for f in bm.faces:
        f.smooth = True
    for f in caps:                                   # knife-cut faces: flat, with sharp edges
        f.smooth = False
        for e in f.edges:
            e.smooth = False
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _obj_keep_sharp(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def wedge_emitter(R, alpha_deg=58.0):
    """Juice leaves the two cut faces of a make_wedge_real wedge (local space)."""
    a = math.radians(alpha_deg)

    def emit(rnd):
        side = rnd.choice((0.0, a))
        rr = R * 0.8 * math.sqrt(rnd.uniform(0.05, 1.0))
        th = rnd.uniform(0.15, math.pi - 0.15)
        p = Vector((rr * math.sin(th) * math.cos(side), rr * math.sin(th) * math.sin(side), rr * math.cos(th) * 0.93))
        nrm = Vector((math.sin(side), -math.cos(side), 0.0)) if side == 0.0 else Vector((-math.sin(side), math.cos(side), 0.0))
        d = (nrm + Vector((rnd.gauss(0, 0.5), rnd.gauss(0, 0.5), rnd.gauss(0, 0.5)))).normalized()
        return p, d
    return emit


def _flesh_ball(Rf, alpha, dip, n_theta=40, n_phi=20, K=10):
    """Closed flesh solid (full ball between longitudes 0..alpha about Z) whose two polar knife-cut faces
    are gridded so they can sag: dip(q, zn) [m] pushes a cut face into the flesh (q = rho/rmax, zn = z/R;
    dip must vanish on the axis and the rim so both faces stay welded)."""
    prof = [(Rf * math.sin(math.pi * i / n_theta), Rf * math.cos(math.pi * i / n_theta)) for i in range(n_theta + 1)]
    bm = bmesh.new()
    rings = []
    for j in range(n_phi + 1):
        a = alpha * j / n_phi
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    n = len(prof)
    for j in range(n_phi):
        A, B = rings[j], rings[j + 1]
        for i in range(n - 1):
            bm.faces.new((A[i], B[i], B[i + 1], A[i + 1]))
    cap_faces = []
    for ring, a, nrm in ((rings[0], 0.0, Vector((0.0, -1.0, 0.0))),
                         (rings[-1], alpha, Vector((-math.sin(alpha), math.cos(alpha), 0.0)))):
        ca, sa = math.cos(a), math.sin(a)
        grid = []
        for k in range(1, K):
            sk = k / K
            row = []
            for i, (r, z) in enumerate(prof):
                rr, zz = r * sk, z * sk
                rmax = math.sqrt(max(Rf * Rf - zz * zz, 1e-12))
                d = dip(rr / rmax, zz / Rf, a)
                row.append(bm.verts.new((rr * ca - nrm.x * d, rr * sa - nrm.y * d, zz)))
            grid.append(row)
        grid.append(ring)
        ctr = bm.verts.new((0.0, 0.0, 0.0))
        for i in range(n - 1):
            cap_faces.append(bm.faces.new((ctr, grid[0][i], grid[0][i + 1])))
        for k in range(len(grid) - 1):
            for i in range(n - 1):
                cap_faces.append(bm.faces.new((grid[k][i], grid[k + 1][i], grid[k + 1][i + 1], grid[k][i + 1])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True
    capset = set(cap_faces)
    for e in bm.edges:                                      # knife edges stay sharp
        fs = [f for f in e.link_faces if f.is_valid]
        if len(fs) == 2 and ((fs[0] in capset) != (fs[1] in capset)):
            e.smooth = False
    return bm


def make_wedge_real(name, kind="orange", seed=0, R=0.030, alpha_deg=58.0, bead_mat=None, n_beads=3):
    """Citrus wedge cut through the poles (fruit axis = local Z, wedge spans longitude 0..alpha about Z;
    the root's origin is the fruit centre). Peel with 1.3 mm oil-gland pores on the round back, a
    cream-translucent pith band with a ragged juicy inner edge, two knife-cut faces that sag a little
    (not a perfect plane) showing radial juice vesicles, crescent segment membranes pole to pole and a
    translucent core strip; a few juice beads sit on the cut faces (bead_mat)."""
    from shots import s06
    rnd = random.Random(seed)
    pw, pi_ = (0.0018, 0.0027) if kind == "orange" else (0.0014, 0.0022)
    a = math.radians(alpha_deg)
    Rf = R - pw - pi_ + 0.0002
    key = (kind, "wedge", round(R, 5))
    if key not in _MATS:
        base = mats(kind)
        tag = kind.title()
        _MATS[key] = dict(peel=base["peel"],
                          pith=mat_pith(f"MAT_RealWedgePith_{tag}", kind, ring=("sph", R - pw - pi_, pi_)),
                          flesh=mat_flesh_wedge(f"MAT_RealWedgeFlesh_{tag}", kind, Rf, zs=0.93))
    M = _MATS[key]
    root = s06.new_empty(name)
    root.empty_display_size = R
    ph = [rnd.uniform(0, 6.28) for _ in range(6)]

    def dip(q, zn, side):
        """knife sag: up to ~0.45 mm, lumpy (vesicles squeezed out), 0 on the axis and at the rind"""
        w = 4.0 * q * (1.0 - q) * (1.0 - zn * zn)
        lump = 1.0 + 0.35 * math.sin(9.0 * q + ph[0] + side * 3) * math.sin(6.0 * zn + ph[1]) \
            + 0.20 * math.sin(17.0 * zn + 5.0 * q + ph[2] + side)
        return 0.00045 * w * lump

    peel = _obj_keep_sharp(name + "_Peel", _sector_solid(R, R - pw, a, 40, 20))
    pith = _obj_keep_sharp(name + "_Pith", _sector_solid(R - pw + 0.0002, R - pw - pi_, a, 40, 20))
    fl = _obj_keep_sharp(name + "_Flesh", _flesh_ball(Rf, a, dip, 40, 20, K=12))
    # the fruit is a little oblate and lumpy
    for o in (peel, pith, fl):
        for v in o.data.vertices:
            v.co.z *= 0.93
            v.co.x *= 1.0 + 0.01 * math.sin(5 * v.co.z / R + seed)
    for o, mk in ((peel, "peel"), (pith, "pith"), (fl, "flesh")):
        lib.link(o, M[mk]); s06.child(o, root)
    # juice beads resting on the cut faces (sessile: flattened against the face, partly wetting it)
    if bead_mat is not None:
        brnd = random.Random(seed + 77)
        for k in range(n_beads):
            side = 0.0 if k % 3 != 2 else a
            nrm = Vector((0.0, -1.0, 0.0)) if side == 0.0 else Vector((-math.sin(a), math.cos(a), 0.0))
            q, zn = brnd.uniform(0.30, 0.75), brnd.uniform(-0.45, 0.45)
            zz = zn * Rf
            rr = q * math.sqrt(max(Rf * Rf - zz * zz, 1e-12))
            rb = brnd.uniform(0.0009, 0.0015)
            surf = Vector((rr * math.cos(side), rr * math.sin(side), zz)) - nrm * dip(q, zn, side)
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
            t1 = nrm.orthogonal().normalized(); t2 = nrm.cross(t1)
            sq = brnd.uniform(0.85, 1.15)
            for v in bm.verts:
                x, y, z = v.co
                h = max(z, -0.55)                          # flat wetted base, cut into the face
                p_ = surf + t1 * x * rb * sq + t2 * y * rb / sq + nrm * (h + 0.30) * rb * 0.62
                p_.z *= 0.93
                p_.x *= 1.0 + 0.01 * math.sin(5 * p_.z / R + seed)
                v.co = p_
            o = s06.obj_from_bm(f"{name}_Bead{k}", bm)
            lib.link(o, bead_mat); s06.child(o, root)
    return root
