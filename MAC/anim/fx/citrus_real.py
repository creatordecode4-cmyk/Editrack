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
    "orange": dict(peel=(0.80, 0.235, 0.026), peel2=(0.70, 0.185, 0.018), gland=(0.62, 0.15, 0.012),
                   pith=(0.84, 0.73, 0.55), memb=(0.86, 0.66, 0.42),
                   flesh=(0.78, 0.26, 0.032), flesh2=(0.66, 0.19, 0.020), juice=(0.86, 0.37, 0.07),
                   wall=(0.88, 0.55, 0.28), vesicle=(0.0056, 0.0013), gland_d=0.00095),
    "lemon": dict(peel=(0.84, 0.60, 0.075), peel2=(0.74, 0.55, 0.07), gland=(0.70, 0.46, 0.04),
                  pith=(0.86, 0.83, 0.66), memb=(0.88, 0.83, 0.60),
                  flesh=(0.78, 0.66, 0.24), flesh2=(0.68, 0.55, 0.16), juice=(0.86, 0.78, 0.42),
                  wall=(0.90, 0.86, 0.64), vesicle=(0.0040, 0.0010), gland_d=0.00085),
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
    nrm = t.bump(h, 0.55, 0.00028)
    t.L(nrm, b.inputs["Normal"]); t.L(nrm, b.inputs["Coat Normal"])
    return m


def mat_pith(name, kind, key="pith", wet=0.35):
    c = COL[kind]
    m, b = lib._principled(name)
    t = _NT(m)
    P = t.obj()
    nz = t.N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1400.0; nz.inputs["Detail"].default_value = 2.0
    t.L(P, nz.inputs["Vector"])
    vo = t.N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.inputs["Scale"].default_value = 2200.0
    t.L(P, vo.inputs["Vector"])
    base = c[key]
    t.L(t.mix(t.mr(nz.outputs["Fac"], 0.3, 0.7), tuple(x * 0.93 for x in base), base), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5
    b.inputs["Subsurface Weight"].default_value = 0.75
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.85, 0.6)
    b.inputs["Subsurface Scale"].default_value = 0.0022
    b.inputs["Coat Weight"].default_value = wet
    b.inputs["Coat Roughness"].default_value = 0.10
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
    b.inputs["Transmission Weight"].default_value = 0.15
    b.inputs["Coat Weight"].default_value = 0.6
    b.inputs["Coat Roughness"].default_value = 0.04
    b.inputs["Coat IOR"].default_value = 1.34
    h = t.math("ADD", t.math("MULTIPLY", dome, 0.8), t.math("MULTIPLY", wall, -0.45))
    nrm = t.bump(h, 0.45, 0.00035)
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


def mats(kind):
    if kind not in _MATS:
        tag = kind.title()
        _MATS[kind] = dict(peel=mat_peel(f"MAT_RealPeel_{tag}", kind),
                           pith=mat_pith(f"MAT_RealPith_{tag}", kind),
                           memb=mat_pith(f"MAT_RealMemb_{tag}", kind, key="memb", wet=0.8),
                           flesh=mat_flesh(f"MAT_RealFlesh_{tag}", kind),
                           seed=mat_seed(f"MAT_RealSeed_{tag}"))
    return _MATS[kind]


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
    if kind == "orange":
        R, T, nseg, peel_w, pith_w = 0.031, 0.0068, 10, 0.0017, 0.0030
    else:
        R, T, nseg, peel_w, pith_w = 0.025, 0.0060, 9, 0.0013, 0.0022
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
        outl = s06._wedge_outline(a0 + jit, a1 + jit * 0.5, r0, r1 * rnd.uniform(0.99, 1.0), 0.00055, n_arc=12)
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


def juice_spray(name, sources, f0, f1, rnd, n_per=9, speed=(0.00006, 0.00022), size=(0.0007, 0.0022)):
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
            drops.append(dict(p=p - d * 0.0, v=d * rnd.uniform(*speed), t0=t0, r=r, fl=rnd.uniform(0.8, 1.0),
                              roll=rnd.uniform(0, 6.28)))
    mat = LS.mat_drop(name + "_Mat", tint=(1.0, 0.95, 0.82), absorb=(1.0, 0.80, 0.45), density=30.0,
                      emit=(1.0, 0.78, 0.40), emit_strength=0.10)
    o = LS.shard_drops(name, drops, mat, gravity=-0.000004, stretch=2.0, max_stretch=2.0, subdiv=2)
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


def make_wedge_real(name, kind="orange", seed=0, R=0.030, alpha_deg=58.0):
    """Citrus wedge cut through the poles (fruit axis = local Z, wedge spans longitude 0..alpha about Z;
    the root's origin is the fruit centre). Peel with oil-gland pores on the round back, pith band,
    two flat cut faces of juice vesicles radial to the axis, a pith core along the axis."""
    from shots import s06
    rnd = random.Random(seed)
    M = mats(kind)
    pw, pi_ = (0.0018, 0.0027) if kind == "orange" else (0.0014, 0.0022)
    a = math.radians(alpha_deg)
    root = s06.new_empty(name)
    root.empty_display_size = R
    peel = _obj_keep_sharp(name + "_Peel", _sector_solid(R, R - pw, a, 40, 20))
    pith = _obj_keep_sharp(name + "_Pith", _sector_solid(R - pw + 0.0002, R - pw - pi_, a, 40, 20))
    fl = _obj_keep_sharp(name + "_Flesh", _sector_solid(R - pw - pi_ + 0.0002, 0.0, a, 40, 20))
    # the fruit is a little oblate and lumpy; the knife cut leaves the flesh a hair proud
    for o in (peel, pith, fl):
        for v in o.data.vertices:
            v.co.z *= 0.93
            v.co.x *= 1.0 + 0.01 * math.sin(5 * v.co.z / R + seed)
    core_bm = bmesh.new()
    bmesh.ops.create_cone(core_bm, cap_ends=True, segments=10, radius1=0.0016, radius2=0.0016, depth=2 * R * 0.80)
    for v in core_bm.verts:
        v.co.x += 0.0004; v.co.y += 0.0006
    core = s06.obj_from_bm(name + "_Core", core_bm)
    for o, mk in ((peel, "peel"), (pith, "pith"), (fl, "flesh"), (core, "memb")):
        lib.link(o, M[mk]); s06.child(o, root)
    return root
