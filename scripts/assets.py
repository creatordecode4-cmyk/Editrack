"""
assets.py  -  procedural models for the NECTARA ad. 1 unit = 10 cm.

  build_jar()        thick glass jar + honey fill + bubbles + torn paper label + wood lid
  build_dipper()     wooden honey dipper + honey coat
  strand_profile()   lathe profile for a honey thread with a teardrop at the end
  build_slab()       travertine slab with chipped edges
  build_daisy()      daisy (petals, disc florets, stem) with optional line-art -> 3D wipe
  build_bee()        honey bee: fuzz (hair particles), veined translucent wings, legs
  build_comb_chunk() piece of honeycomb with honey-filled cells
  build_cell()       single hex cell (walls + honey) used by the tunnel instancer
"""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
from common import *

# =================================================================================
# JAR
# =================================================================================
JAR_OUT = [(0.0, 0.012), (0.30, 0.004), (0.385, 0.0), (0.425, 0.012), (0.452, 0.045), (0.463, 0.10),
           (0.468, 0.22), (0.468, 0.38), (0.462, 0.48), (0.445, 0.545), (0.415, 0.585), (0.392, 0.605),
           (0.386, 0.625), (0.388, 0.645), (0.402, 0.655), (0.413, 0.672), (0.410, 0.692), (0.396, 0.704)]
JAR_IN = [(0.372, 0.704), (0.360, 0.694), (0.356, 0.66), (0.357, 0.62), (0.372, 0.585), (0.405, 0.54),
          (0.425, 0.48), (0.432, 0.38), (0.432, 0.22), (0.427, 0.13), (0.405, 0.085), (0.36, 0.066),
          (0.25, 0.062), (0.0, 0.066)]
JAR_H = 0.704
FILL_Z = 0.535


def jar_outer_r(z):
    """Outer radius of the jar at height z (for wrapping the label)."""
    pts = JAR_OUT
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return pts[-1][0]


def jar_inner_r(z):
    pts = list(reversed(JAR_IN))
    for (r0, z0), (r1, z1) in zip(pts[:-1], pts[1:]):
        if z0 <= z <= z1 and z1 > z0:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return pts[-1][0]


def honey_fill_profile(fill=FILL_Z, ripple=None):
    """Honey body inside the jar. Slightly overlaps into the glass (standard liquid-in-glass trick).
    ripple(r) -> dz lets the top surface move (last drop)."""
    ov = 0.012
    prof = [(0.0, 0.058), (0.25, 0.055), (0.36 + ov, 0.058), (0.405 + ov, 0.08), (0.427 + ov, 0.13)]
    z = 0.2
    while z < fill - 0.02:
        prof.append((jar_inner_r(z) + ov, z))
        z += 0.06
    rt = jar_inner_r(fill) + ov
    prof.append((rt, fill - 0.012))
    prof.append((rt, fill + 0.008))          # meniscus climbs the glass
    prof.append((rt - 0.02, fill + 0.001))
    n = 22
    for i in range(1, n + 1):
        r = (rt - 0.03) * (1 - i / n)
        dz = ripple(r) if ripple else 0.0
        prof.append((r, fill + dz))
    return prof


def build_jar(col=None, with_lid=True, with_label=True, fill=FILL_Z, seed=1, mats=None):
    """Returns dict(root, glass, honey, label, lid, bubbles)."""
    mats = mats or {}
    rng = random.Random(seed)
    root = empty("JAR_Root", col=col)
    glass = lathe("JAR_Glass", JAR_OUT + JAR_IN, segs=72, col=col, mat=mats.get("glass") or mat_glass(), subsurf=2)
    glass.parent = root
    # real jars are never perfectly round: tiny low-frequency wobble
    displace(glass, strength=0.0025, scale=0.9, name="JarWobble")
    honey = lathe("JAR_Honey", honey_fill_profile(fill), segs=72, col=col, mat=mats.get("honey") or mat_honey(), subsurf=1)
    honey.parent = root
    out = dict(root=root, glass=glass, honey=honey)
    # air bubbles: more near the top and one side, a few big ones
    bm = bmesh.new()
    for i in range(46):
        a = rng.uniform(0, 2 * math.pi)
        z = fill - 0.02 - abs(rng.gauss(0, 0.14))
        z = max(0.1, z)
        rr = rng.uniform(0.05, 0.38) * (0.9 if z > 0.15 else 0.6)
        rad = rng.choice([0.002, 0.0025, 0.003, 0.004, 0.006]) * rng.uniform(0.7, 1.2)
        m = Matrix.Translation((rr * math.cos(a), rr * math.sin(a), z)) @ Matrix.Diagonal((rad, rad, rad * rng.uniform(0.9, 1.3), 1))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
    me = bpy.data.meshes.new("JAR_Bubbles")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mats.get("bubble") or mat_bubble())
    bub = bpy.data.objects.new("JAR_Bubbles", me)
    link(bub, col)
    bub.parent = root
    out["bubbles"] = bub
    if with_label:
        out["label"] = build_label(col, root, mats.get("label") or mat_label())
    if with_lid:
        lid = build_lid(col, mats.get("wood") or mat_wood())
        lid.parent = root
        lid.location = (0, 0, JAR_H + 0.004)
        out["lid"] = lid
    return out


def build_label(col, parent, mat, half_angle=math.radians(58), z0=0.165, z1=0.445, front=-math.pi / 2):
    """Curved label patch hugging the jar front (-Y by default). UV 0..1 across / up."""
    nu, nv = 40, 10
    verts, faces, uvs = [], [], []
    for j in range(nv + 1):
        z = z0 + (z1 - z0) * j / nv
        r = jar_outer_r(z) + 0.011
        for i in range(nu + 1):
            a = front - half_angle + 2 * half_angle * i / nu
            verts.append((r * math.cos(a), r * math.sin(a), z))
            uvs.append((i / nu, j / nv))
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            faces.append((a, a + 1, a + nu + 2, a + nu + 1))
    ob = mesh_obj("JAR_Label", verts, faces, col, True, mat)
    uv = ob.data.uv_layers.new(name="UVMap")
    for loop in ob.data.loops:
        uv.data[loop.index].uv = uvs[loop.vertex_index]
    ob.parent = parent
    return ob


def build_lid(col=None, mat=None):
    """Turned wooden lid: thick disc with rounded edge + plug."""
    prof = [(0.0, -0.05), (0.33, -0.05), (0.345, -0.04), (0.345, 0.0), (0.44, 0.0), (0.462, 0.012), (0.468, 0.04),
            (0.468, 0.075), (0.458, 0.1), (0.43, 0.112), (0.2, 0.116), (0.0, 0.116)]
    lid = lathe("JAR_Lid", prof, segs=72, col=col, mat=mat or mat_wood(), subsurf=1)
    return lid


# =================================================================================
# DIPPER + HONEY THREAD
# =================================================================================
DIP_HEAD_L = 0.36
DIP_HEAD_R = 0.105


def _dip_env(t):
    """Head envelope radius, t in 0..1 from tip (bottom) to neck."""
    return DIP_HEAD_R * max(0.0, 1 - (2 * t - 1) ** 2) ** 0.42


def dipper_head_profile(n=120, grooves=5):
    prof = [(0.0, 0.0)]
    for i in range(1, n):
        t = i / n
        env = _dip_env(t)
        g = 0.5 - 0.5 * math.cos(2 * math.pi * (t * (grooves + 0.5) + 0.25))   # ridge = 1, groove = 0
        g = g ** 0.6
        r = env * (0.52 + 0.48 * g)
        prof.append((max(0.012, r), t * DIP_HEAD_L))
    return prof


def build_dipper(col=None, mat=None, honey_mat=None, coat=True, seed=3):
    """Dipper modelled head-down along +Z: tip at z=0, handle goes up. Returns dict(root, wood, coat)."""
    root = empty("DIP_Root", col=col)
    prof = dipper_head_profile()
    L = DIP_HEAD_L
    prof += [(0.03, L + 0.005), (0.024, L + 0.05), (0.022, L + 0.5), (0.026, L + 1.05), (0.034, L + 1.22),
             (0.036, L + 1.27), (0.028, L + 1.31), (0.0, L + 1.32)]
    wood = lathe("DIP_Wood", prof, segs=40, col=col, mat=mat or mat_wood("MAT_WoodDipper", light="#C08F56", dark="#7C4E25"))
    wood.parent = root
    out = dict(root=root, wood=wood)
    if coat:
        # honey clinging to the head: fills the grooves, thicker toward the tip, sags into a neck
        cp = [(0.0, -0.035), (0.016, -0.03), (0.03, -0.012)]
        n = 60
        top = 0.86
        for i in range(1, n + 1):
            t = top * i / n
            env = _dip_env(t)
            r = env * (0.80 + 0.2 * (0.5 - 0.5 * math.cos(2 * math.pi * (t * 5.5 + 0.25)))) + 0.014 * (1 - t / top) + 0.004
            cp.append((r, t * L))
        cp.append((_dip_env(top) * 0.55, top * L + 0.006))
        c = lathe("DIP_Coat", cp, segs=40, col=col, mat=honey_mat or mat_honey("MAT_HoneyCoat", density=5.0))
        c.parent = root
        out["coat"] = c
    return out


def strand_profile(z_top, z_bot, r_top=0.03, r_thread=0.004, bulb=0.03, flare=0.10, n=60, wobble=0.0, phase=0.0):
    """Lathe profile (bottom -> top) of a honey thread hanging from z_top with a teardrop at z_bot.
    bulb = teardrop radius (0 => just a thread tapering to nothing)."""
    L = max(1e-4, z_top - z_bot)
    prof = []
    bulb = min(bulb, L * 0.45) if bulb > 0 else 0.0
    zc = z_bot + bulb                       # bulb centre
    tail = min(L - bulb, bulb * 3.2)        # how far the teardrop blends up into the thread
    prof.append((0.0, z_bot))
    for i in range(1, n + 1):
        z = z_bot + L * i / n
        rt = r_thread * (1 + wobble * math.sin(phase + 40 * (z - z_bot)))
        if bulb > 0 and z < zc:
            r = math.sqrt(max(0.0, bulb * bulb - (z - zc) ** 2))
            r = max(r, 0.0)
        elif bulb > 0 and z < zc + tail:
            t = (z - zc) / tail
            r = rt + (bulb - rt) * (math.cos(math.pi * t / 2) ** 1.6)
        else:
            r = rt
        # flare where the thread leaves the dipper
        d = z_top - z
        if d < flare:
            t = 1 - d / flare
            r = max(r, rt + (r_top - rt) * t ** 2.6)
        prof.append((max(r, 2e-4), z))
    return prof


def drop_profile(zc, R, stretch=1.0, tail=0.0, n=28):
    """Free-falling drop: sphere stretched along z with an optional pointed tail on top."""
    prof = [(0.0, zc - R * stretch)]
    for i in range(1, n):
        a = -math.pi / 2 + math.pi * i / n
        r = R * math.cos(a)
        z = zc + R * stretch * math.sin(a)
        if a > 0 and tail > 0:
            z += tail * R * (math.sin(a) ** 3)
            r *= (1 - 0.25 * tail * math.sin(a) ** 2)
        prof.append((max(r, 1e-4), z))
    prof.append((0.0, zc + R * stretch + tail * R))
    return prof


# =================================================================================
# TRAVERTINE SLAB
# =================================================================================
def build_slab(col=None, size=(2.9, 1.9, 0.30), mat=None, seed=5):
    sx, sy, sz = size
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z = (v.co.z - 0.5) * sz
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.018, segments=2, affect="EDGES")
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=28, use_grid_fill=True)
    rng = random.Random(seed)
    from mathutils import noise as mn
    for v in bm.verts:
        # chipped, broken edges: strong noise on the sides, almost none on the honed top
        side = 1.0 if v.co.z < -0.02 else 0.12
        n = mn.fractal(v.co * 5.0 + Vector((seed, 0, 0)), 1.0, 2.0, 4)
        nrm = Vector((v.co.x / sx, v.co.y / sy, 0)).normalized() if abs(v.co.z) < sz else Vector((0, 0, 1))
        edge = max(abs(v.co.x) / (sx / 2), abs(v.co.y) / (sy / 2))
        if edge > 0.985:
            v.co += Vector((v.co.x, v.co.y, 0)).normalized() * n * 0.03 * side
    me = bpy.data.meshes.new("SLAB")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat or mat_travertine())
    ob = bpy.data.objects.new("SLAB", me)
    link(ob, col)
    return ob


# =================================================================================
# DAISY  (with line-art -> 3D wipe)
# =================================================================================
def _lineart_wrap(m, real_shader, line_fac, wipe_obj, noise_amp=0.06):
    """Mix between a line-art look (brown ink lines, rest see-through so the paper shows)
    and the real shader. The wipe is an object-space gradient: everything on the -X side of
    `wipe_obj` is already real. Animate the empty along its X to run the wipe."""
    cow = m.coord("Object", wipe_obj)
    x = m.sep(cow)[0]
    n = m.noise(cow, scale=7.0, detail=3.0, rough=0.6)
    edge = m.math("ADD", x, m.math("MULTIPLY", m.math("SUBTRACT", n, 0.5), noise_amp))
    real_fac = m.math("LESS_THAN", edge, 0.0)
    # warm ink bloom right at the wipe front (2 mm wide), very subtle
    ink = m.emission(hexc("#3A2210"), 1.0)
    lines = m.mixs(line_fac, m.transparent(), ink)
    lines = m.mixs(m.lightpath("Is Shadow Ray"), lines, m.transparent())   # drawings cast no shadow
    return m.mixs(real_fac, lines, real_shader)


def mat_petal(name, color="#F4F1E6", wipe_obj=None, yellow=False):
    m = NT(name)
    la = m.node("ShaderNodeAttribute", attribute_name="la")
    ed, gv, bu = m.sep(la.outputs["Vector"])
    co = m.coord("Object")
    vein = m.noise(m.mapping(co, scale=(1, 1, 1)), scale=60.0, detail=2.0)
    base = hexc(color)
    root_col = hexc("#D9D98F") if not yellow else hexc("#E0A010")
    col = m.mix(m.math("SMOOTHSTEP", 0.22, 0.0, bu), base, root_col)
    stripes = m.math("ABSOLUTE", m.math("SINE", m.math("MULTIPLY", gv, 44.0)))
    col = m.mix(m.math("MULTIPLY", m.math("SMOOTHSTEP", 0.75, 1.0, stripes), 0.12), col, tuple(c * 0.8 for c in base[:3]) + (1,))
    col = m.mix(m.math("MULTIPLY", vein, 0.08), col, hexc("#CFC8B0"))
    bmp = m.bump(stripes, strength=0.12, distance=0.002)
    p = m.principled(Base_Color=col, Roughness=0.55, Subsurface_Weight=0.35, Subsurface_Scale=0.01,
                     Sheen_Weight=0.25, Sheen_Roughness=0.4, Normal=bmp)
    tr = m.node("ShaderNodeBsdfTranslucent")
    m.set(tr.inputs[0], col)
    real = m.mixs(0.3, p.outputs[0], tr.outputs[0])
    if wipe_obj is None:
        m.surface(real)
        return m.mat
    # hand-drawn look: outline + a few broken vein strokes along the petal
    outline = m.math("LESS_THAN", ed, 0.16)
    brk = m.noise(m.mapping(co, scale=(1, 1, 1)), scale=28.0, detail=1.0)
    veins = m.math("MULTIPLY", m.math("GREATER_THAN", stripes, 0.992),
                   m.math("MULTIPLY", m.math("GREATER_THAN", brk, 0.46),
                          m.math("MULTIPLY", m.math("GREATER_THAN", bu, 0.10), m.math("LESS_THAN", bu, 0.86))))
    veins = m.math("MULTIPLY", veins, m.math("GREATER_THAN", ed, 0.3))
    line = m.math("MAXIMUM", outline, veins)
    m.surface(_lineart_wrap(m, real, line, wipe_obj))
    return m.mat


def mat_disc(name, wipe_obj=None, radius=0.07):
    m = NT(name)
    co = m.coord("Object")
    x, y, z = m.sep(co)
    r = m.math("DIVIDE", m.math("SQRT", m.math("ADD", m.math("MULTIPLY", x, x), m.math("MULTIPLY", y, y))), radius)
    n = m.noise(co, scale=120.0, detail=2.0)
    col = m.ramp(r, [(0.0, hexc("#B8A21E")), (0.35, hexc("#E7B416")), (0.8, hexc("#F0A30C")), (1.0, hexc("#D98206"))])
    col = m.mix(m.math("MULTIPLY", n, 0.25), col, hexc("#B26E05"))
    p = m.principled(Base_Color=col, Roughness=0.6, Subsurface_Weight=0.4, Subsurface_Scale=0.006,
                     Normal=m.bump(n, strength=0.3, distance=0.002))
    if wipe_obj is None:
        m.surface(p.outputs[0])
        return m.mat
    lw = m.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    line = m.math("GREATER_THAN", lw.outputs["Facing"], 0.72)
    m.surface(_lineart_wrap(m, p.outputs[0], line, wipe_obj))
    return m.mat


def mat_stem(name, wipe_obj=None):
    m = NT(name)
    co = m.coord("Object")
    n = m.noise(co, scale=40.0, detail=3.0)
    col = m.ramp(n, [(0.3, hexc("#4E7A2A")), (0.7, hexc("#7FA63C"))])
    p = m.principled(Base_Color=col, Roughness=0.5, Subsurface_Weight=0.2, Subsurface_Scale=0.008,
                     Normal=m.bump(n, strength=0.2, distance=0.002))
    if wipe_obj is None:
        m.surface(p.outputs[0])
        return m.mat
    lw = m.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    line = m.math("GREATER_THAN", lw.outputs["Facing"], 0.66)
    m.surface(_lineart_wrap(m, p.outputs[0], line, wipe_obj))
    return m.mat


def build_daisy(name="DAISY", col=None, n_petals=21, petal_len=0.19, petal_w=0.052, disc_r=0.062,
                stem_len=0.9, seed=0, wipe=False, color="#F4F1E6", yellow=False, stem_bend=0.15, florets=320):
    """Returns dict(root, head, wipe). Flower faces +Z of `head`; stem hangs down -Z then bends.
    If wipe=True an empty `wipe` controls the line-art -> 3D transition (move it along +X)."""
    rng = random.Random(seed)
    root = empty(name + "_Root", col=col)
    head = empty(name + "_Head", col=col, parent=root)
    wipe_obj = None
    if wipe:
        wipe_obj = empty(name + "_Wipe", col=col, parent=root)
    # ---- petals: one mesh, per-vertex attribute 'la' = (edge distance, v, u) for the line-art lines
    nu, nv = 16, 8
    verts, faces, la = [], [], []
    layers = [(n_petals, 0.0, 1.0, 0.0), (max(8, int(n_petals * 0.62)), math.pi / n_petals, 0.9, -0.005)]
    for (cnt, aoff, lscale, zoff) in layers:
        for i in range(cnt):
            a = aoff + 2 * math.pi * i / cnt + rng.uniform(-0.07, 0.07)
            L = petal_len * lscale * rng.uniform(0.86, 1.08)
            W = petal_w * rng.uniform(0.85, 1.15)
            droop = rng.uniform(-0.05, 0.22)
            lift = rng.uniform(-0.03, 0.12)
            twist = rng.uniform(-0.35, 0.35)
            curl = rng.uniform(0.2, 0.9)
            base = len(verts)
            rot = Matrix.Rotation(a, 4, "Z")
            for iu in range(nu + 1):
                u = iu / nu
                w = W * (0.30 + 0.70 * smooth(u / 0.55)) * math.sqrt(max(0.0, 1 - max(0.0, (u - 0.72) / 0.28) ** 2))
                w = max(w, W * 0.02)
                for iv in range(nv + 1):
                    v = iv / nv * 2 - 1
                    x = disc_r * 0.82 + u * L
                    y = v * w / 2
                    z = zoff + lift * L * u - droop * L * u * u
                    z += -curl * (w * 0.35) * (v * v - 0.4)          # petals cup along their length
                    z += 0.0035 * math.cos(3 * math.pi * v) * math.sin(math.pi * min(1, u * 1.1))  # two soft ridges
                    tw = twist * u
                    y2, z2 = y * math.cos(tw) - (z - zoff) * math.sin(tw) * 0.0, z + y * math.sin(tw)
                    p = rot @ Vector((x, y2, z2))
                    verts.append(p)
                    edge = min((1 - abs(v)) * w / 2, (1 - u) * L * 0.9)
                    la.append((clamp01(edge / 0.02), v * 0.5 + 0.5, u, 1.0))
            for iu in range(nu):
                for iv in range(nv):
                    b = base + iu * (nv + 1) + iv
                    faces.append((b, b + nv + 1, b + nv + 2, b + 1))
    pet = mesh_obj(name + "_Petals", verts, faces, col, True, mat_petal("MAT_Petal_" + name, color, wipe_obj, yellow))
    attr = pet.data.color_attributes.new("la", "FLOAT_COLOR", "POINT")
    flat = [c for v in la for c in v]
    attr.data.foreach_set("color", flat)
    pet.parent = head
    add_mod(pet, "SUBSURF", levels=1, render_levels=1)
    # ---- disc: dome + phyllotaxis florets
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0,
                              matrix=Matrix.Diagonal((disc_r, disc_r, disc_r * 0.55, 1)))
    for i in range(florets):
        t = (i + 0.5) / florets
        rr = disc_r * 0.97 * math.sqrt(t)
        a = i * 2.39996323
        zz = disc_r * 0.55 * math.sqrt(max(0.0, 1 - (rr / disc_r) ** 2)) - 0.004 * (1 - t) ** 3 * disc_r / 0.062
        s = disc_r * (0.030 + 0.034 * t) * rng.uniform(0.85, 1.15)
        mm = Matrix.Translation((rr * math.cos(a), rr * math.sin(a), zz)) @ Matrix.Diagonal((s, s, s * 1.5, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=2 if florets <= 400 else 1, radius=1.0, matrix=mm)
    me = bpy.data.meshes.new(name + "_Disc")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat_disc("MAT_Disc_" + name, wipe_obj, disc_r))
    disc = bpy.data.objects.new(name + "_Disc", me)
    link(disc, col)
    disc.parent = head
    disc.location = (0, 0, 0.004)
    # ---- calyx + stem (stem is a bent tube built in root space under the head)
    stem_mat = mat_stem("MAT_Stem_" + name, wipe_obj)
    cal = lathe(name + "_Calyx", [(0.0, -0.05), (0.014, -0.048), (0.03, -0.028), (disc_r * 0.95, -0.004), (disc_r * 0.7, 0.0), (0.0, 0.0)],
                segs=20, col=col, mat=stem_mat)
    cal.parent = head
    out = dict(root=root, head=head, wipe=wipe_obj, petals=pet, disc=disc)
    if stem_len > 0:
        segs, ring = 28, 10
        sv, sf = [], []
        for i in range(segs + 1):
            t = i / segs
            c = Vector((stem_bend * stem_len * t * t, 0.03 * math.sin(t * 5 + seed), -0.045 - stem_len * t))
            r = 0.0115 * (1 + 0.25 * t)
            for k in range(ring):
                a = 2 * math.pi * k / ring
                sv.append(c + Vector((r * math.cos(a), r * math.sin(a), 0)))
        for i in range(segs):
            for k in range(ring):
                a = i * ring + k
                b = i * ring + (k + 1) % ring
                sf.append((a, b, b + ring, a + ring))
        st = mesh_obj(name + "_Stem", sv, sf, col, True, stem_mat)
        st.parent = head
        out["stem"] = st
    return out


# =================================================================================
# BEE
# =================================================================================
def mat_bee_body(name="MAT_BeeBody"):
    m = NT(name)
    co = m.coord("Object")
    n = m.noise(co, scale=60.0, detail=3.0)
    col = m.mix(m.math("MULTIPLY", n, 0.4), hexc("#1B120B"), hexc("#3A2412"))
    p = m.principled(Base_Color=col, Roughness=0.38, Coat_Weight=0.3, Normal=m.bump(n, strength=0.3, distance=0.001))
    m.surface(p.outputs[0])
    return m.mat


def mat_bee_abdomen(name="MAT_BeeAbdomen"):
    """Amber / dark-brown bands along the abdomen axis (object X), slightly uneven."""
    m = NT(name)
    co = m.coord("Object")
    x = m.sep(co)[0]
    n = m.noise(co, scale=30.0, detail=2.0)
    ph = m.math("ADD", m.math("MULTIPLY", x, 62.0), m.math("MULTIPLY", n, 0.9))
    band = m.math("SMOOTHSTEP", -0.25, 0.35, m.math("SINE", ph))
    col = m.mix(band, hexc("#22150B"), hexc("#C98A1E"))
    # tail end darker
    col = m.mix(m.math("SMOOTHSTEP", -0.02, -0.05, x), col, hexc("#1B110A"))
    p = m.principled(Base_Color=col, Roughness=0.32, Coat_Weight=0.4, Subsurface_Weight=0.15, Subsurface_Scale=0.004,
                     Normal=m.bump(band, strength=0.25, distance=0.001))
    m.surface(p.outputs[0])
    return m.mat


def mat_bee_fuzz(name="MAT_BeeFuzz", root="#6B4416", tip="#E0AE55"):
    m = NT(name)
    hi = m.node("ShaderNodeHairInfo")
    col = m.mix(hi.outputs["Intercept"], hexc(root), hexc(tip))
    p = m.principled(Base_Color=col, Roughness=0.55, Sheen_Weight=0.3)
    m.surface(p.outputs[0])
    return m.mat


def mat_bee_wing(name="MAT_BeeWing"):
    """Membrane: mostly see-through with a glossy, faintly iridescent film; dark veins from Voronoi edges."""
    m = NT(name)
    co = m.coord("Object")
    vd = m.voronoi(m.mapping(co, scale=(1.0, 2.6, 1.0)), scale=42.0, feature="DISTANCE_TO_EDGE", out=0, randomness=0.85)
    x, y, z = m.sep(co)
    vein = m.math("LESS_THAN", vd, 0.035)
    lead = m.math("GREATER_THAN", y, 0.0105)   # thick leading-edge vein
    vein = m.math("MAXIMUM", vein, lead)
    film = m.principled(Base_Color=hexc("#F3E3C2"), Roughness=0.12, Transmission_Weight=1.0, IOR=1.3)
    film.inputs["Thin Film Thickness"].default_value = 320.0
    film.inputs["Thin Film IOR"].default_value = 1.4
    lw = m.node("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    membrane = m.mixs(m.mixf(lw.outputs["Fresnel"], 0.10, 0.75), m.transparent((1.0, 0.97, 0.9, 1)), film.outputs[0])
    veinsh = m.principled(Base_Color=hexc("#3B2614"), Roughness=0.4).outputs[0]
    veinsh = m.mixs(0.25, veinsh, m.transparent())
    m.surface(m.mixs(vein, membrane, veinsh))
    return m.mat


def _ellipsoid(name, col, mat, loc, scale, taper=None, segs=28, rings=18):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=1.0, matrix=Matrix.Rotation(math.pi / 2, 4, "Y"))
    for v in bm.verts:
        x = v.co.x
        if taper:
            k = 1 + taper * (-x)      # narrower toward +x or -x
            v.co.y *= k
            v.co.z *= k
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    link(ob, col)
    return ob


def _tube(name, col, mat, pts, radius, taper=0.6, parent=None):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.resolution_u = 6
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for i, (bp, p) in enumerate(zip(sp.bezier_points, pts)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = 1.0 - (1 - taper) * i / (len(pts) - 1)
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu)
    link(ob, col)
    if parent:
        ob.parent = parent
    return ob


def _fuzz(ob, mat_index, count, length, seed, children=5, radius=0.00045):
    md = ob.modifiers.new("Fuzz", "PARTICLE_SYSTEM")
    ps = ob.particle_systems[-1]
    s = ps.settings
    s.type = "HAIR"
    s.count = count
    s.hair_length = length
    s.hair_step = 3
    s.material = mat_index
    s.child_type = "INTERPOLATED"
    s.rendered_child_count = children
    s.child_percent = children
    s.child_length = 1.0
    s.roughness_1 = 0.02
    s.roughness_2 = 0.06
    s.roughness_endpoint = 0.01
    s.length_random = 0.45
    s.radius_scale = 1.0
    s.root_radius = radius
    s.tip_radius = radius * 0.2
    s.use_hair_bspline = True
    s.render_step = 3
    ps.seed = seed
    return ps


def build_bee(col=None, name="BEE", seed=2, fuzz=True, scale=1.0):
    """Bee faces +X, up is +Z, feet at z ~ -0.036. Returns dict(root, wings=[FL, FR, HL, HR])."""
    rng = random.Random(seed)
    root = empty(name + "_Root", col=col)
    dark = mat_bee_body()
    fz = mat_bee_fuzz()
    thorax = _ellipsoid(name + "_Thorax", col, dark, (0, 0, 0), (0.030, 0.027, 0.026))
    thorax.data.materials.append(fz)
    thorax.parent = root
    head = _ellipsoid(name + "_Head", col, dark, (0.038, 0.001, -0.005), (0.014, 0.019, 0.017))
    head.data.materials.append(fz)
    head.parent = root
    head.rotation_euler = (0.05, 0.25, 0.04)     # head slightly cocked: no perfect symmetry
    eye_m = mat_simple("MAT_BeeEye", "#120C08", 0.12, Coat_Weight=1.0)
    for sy in (-1, 1):
        e = _ellipsoid(name + "_Eye", col, eye_m, (0.004, sy * 0.0135, 0.002), (0.0075, 0.0058, 0.0105), segs=16, rings=10)
        e.parent = head
        e.rotation_euler = (sy * 0.25, 0, sy * 0.3)
        ant = _tube(name + "_Antenna", col, dark,
                    [(0.011, sy * 0.005, 0.008), (0.02, sy * 0.009, 0.02), (0.034, sy * (0.013 + rng.uniform(-0.003, 0.003)), 0.014 + rng.uniform(-0.003, 0.003)),
                     (0.046, sy * 0.016, 0.004 + rng.uniform(-0.003, 0.003))], 0.0013, 0.7, parent=head)
    abd = _ellipsoid(name + "_Abdomen", col, mat_bee_abdomen(), (-0.066, 0, -0.008), (0.046, 0.027, 0.025), taper=0.38)
    abd.data.materials.append(mat_bee_fuzz("MAT_BeeFuzzAbd", "#4A300F", "#C99A4A"))
    abd.parent = root
    abd.rotation_euler = (0.03, -0.16, 0.02)
    # legs: three pairs, slightly different each side
    for i, (x0, reach, fwd, zf) in enumerate([(0.016, 0.040, 0.030, -0.036), (0.0, 0.050, 0.0, -0.036), (-0.016, 0.052, -0.040, -0.036)]):
        for sy in (-1, 1):
            j = lambda a: a * rng.uniform(0.85, 1.15)
            pts = [(x0, sy * 0.012, -0.016), (x0 + fwd * 0.3, sy * j(reach * 0.55), -0.004 + j(0.006)),
                   (x0 + fwd * 0.75, sy * j(reach * 0.95), -0.022), (x0 + fwd, sy * j(reach * 1.1), zf)]
            leg = _tube(name + "_Leg", col, dark, pts, 0.0028 if i < 2 else 0.0034, 0.45, parent=root)
    # pollen baskets on the hind legs
    pol = mat_simple("MAT_Pollen", "#E8A917", 0.9, Subsurface_Weight=0.3, Subsurface_Scale=0.003)
    for sy in (-1, 1):
        pb = _ellipsoid(name + "_PollenBasket", col, pol, (-0.046, sy * 0.05, -0.022), (0.0075, 0.0055, 0.0085), segs=12, rings=8)
        pb.parent = root
    # wings: pivot at the hinge, wing extends along local +X
    wm = mat_bee_wing()
    wings = []
    for (kind, L, W, hx, hz) in (("F", 0.092, 0.030, 0.006, 0.021), ("H", 0.064, 0.022, -0.004, 0.019)):
        for sy in (1, -1):
            nu, nv = 14, 6
            verts, faces = [], []
            for iu in range(nu + 1):
                u = iu / nu
                w = W * (0.18 + 0.82 * math.sin(math.pi * min(1.0, u * 0.62 + 0.12)) ** 0.8) * math.sqrt(max(0.0, 1 - max(0, (u - 0.7) / 0.3) ** 2))
                for iv in range(nv + 1):
                    v = iv / nv
                    # leading edge straight-ish at +y, trailing edge bulges to -y
                    verts.append((u * L, 0.011 - v * w, 0.002 * math.sin(u * 3)))
            for iu in range(nu):
                for iv in range(nv):
                    b = iu * (nv + 1) + iv
                    faces.append((b, b + 1, b + nv + 2, b + nv + 1))
            w_ob = mesh_obj("%s_Wing%s%s" % (name, kind, "L" if sy > 0 else "R"), verts, faces, col, True, wm)
            w_ob.parent = root
            w_ob.location = (hx, sy * 0.011, hz)
            w_ob["side"] = sy
            w_ob["kind"] = kind
            wings.append(w_ob)
    if fuzz:
        _fuzz(thorax, 1, 1400, 0.015, seed + 1, 6)
        _fuzz(head, 1, 500, 0.007, seed + 2, 4)
        _fuzz(abd, 1, 1300, 0.006, seed + 3, 4)
    root.scale = (scale, scale, scale)
    return dict(root=root, wings=wings, thorax=thorax, abdomen=abd, head=head)


def pose_wings(bee, f, flap=1.0, fold=0.0, phase=0.0):
    """flap=1: flying (wings out, beating every frame; motion blur smears them).
    fold=1: wings folded back over the abdomen. Keyframes rotation at frame f."""
    for w in bee["wings"]:
        sy = w["side"]
        hind = w["kind"] == "H"
        beat = math.sin(f * 2.4 + phase + (0.5 if hind else 0.0)) * 0.95 + 0.25 * math.sin(f * 5.1 + phase)
        sweep_open = math.radians(78 if not hind else 100)       # wing points sideways (slightly back)
        sweep_fold = math.radians(158 if not hind else 166)      # folded back along the body
        yaw = sy * lerp(sweep_open, sweep_fold, fold)
        stroke = sy * (flap * (1 - fold)) * (beat * math.radians(52) + math.radians(18))
        pitch = flap * (1 - fold) * math.cos(f * 2.4 + phase) * 0.5 + fold * (0.10 if not hind else 0.05)
        # yaw about Z puts the wing out to the side; roll about its own X = stroke; pitch = feathering
        w.rotation_euler = Euler((stroke * 0.0, pitch * 0.0, yaw), "XYZ")
        w.rotation_mode = "ZYX"
        w.rotation_euler = Euler((pitch, -abs(stroke) * 0 + (beat * math.radians(52) + math.radians(20)) * flap * (1 - fold) * -1 + fold * 0.06, yaw), "ZYX")
        w.keyframe_insert("rotation_euler", frame=f)


# =================================================================================
# HONEYCOMB
# =================================================================================
def hex_ring(r, z, rot=0.0, jitter=0.0, rng=None):
    pts = []
    for k in range(6):
        a = rot + math.pi / 6 + k * math.pi / 3
        rr = r * (1 + (rng.uniform(-jitter, jitter) if rng else 0.0))
        pts.append(Vector((rr * math.cos(a), rr * math.sin(a), z)))
    return pts


def add_cell(bm, centre, r_out, wall, depth, rng=None, jitter=0.04, floor=True, lip=0.006):
    """One hexagonal wax cell, open toward +Z, mouth at z=0, floor at z=-depth. r_out = circumradius.
    Walls lean a little and vary in thickness so no two cells match."""
    c = Vector(centre)
    lean = Vector(((rng.uniform(-1, 1) if rng else 0) * 0.004, (rng.uniform(-1, 1) if rng else 0) * 0.004, 0))
    r_in = r_out - wall * (1 + (rng.uniform(-0.25, 0.25) if rng else 0))
    rings = [
        [c + p for p in hex_ring(r_out, -depth)],                       # outer bottom
        [c + lean + p for p in hex_ring(r_out, -lip)],                  # outer near top
        [c + lean + p for p in hex_ring((r_out + r_in) / 2, lip * 0.35, jitter=jitter * 0.5, rng=rng)],   # rounded rim
        [c + lean + p for p in hex_ring(r_in, -lip, jitter=jitter, rng=rng)],  # inner near top
        [c + p for p in hex_ring(r_in * 0.92, -depth + wall * 1.2)],    # inner bottom edge
    ]
    vs = [[bm.verts.new(p) for p in ring] for ring in rings]
    for a, b in zip(vs[:-1], vs[1:]):
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((a[k], a[k2], b[k2], b[k]))
    if floor:
        apex = bm.verts.new(c + Vector((0, 0, -depth + wall * 0.5)))   # cells have a pyramidal floor
        for k in range(6):
            bm.faces.new((vs[-1][k], vs[-1][(k + 1) % 6], apex))
        bm.faces.new(list(reversed(vs[0])))


def add_cell_honey(bm, centre, r_in, depth, level, rng=None, bulge=0.004):
    """Honey plug inside a cell: hex prism with a slightly domed / dimpled meniscus at z = level."""
    c = Vector(centre)
    top = [bm.verts.new(c + p) for p in hex_ring(r_in, level - 0.003)]
    top2 = [bm.verts.new(c + p) for p in hex_ring(r_in * 0.7, level + bulge * 0.6)]
    bot = [bm.verts.new(c + p) for p in hex_ring(r_in * 0.9, -depth + 0.012)]
    apex = bm.verts.new(c + Vector((0, 0, level + bulge)))
    for k in range(6):
        k2 = (k + 1) % 6
        bm.faces.new((bot[k], bot[k2], top[k2], top[k]))
        bm.faces.new((top[k], top[k2], top2[k2], top2[k]))
        bm.faces.new((top2[k], top2[k2], apex))
    bm.faces.new(list(reversed(bot)))


def build_cell(name, col=None, r=0.07, wall=0.011, depth=0.16, level=-0.03, wax=None, honey=None, seed=0, capped=False):
    """Single cell object for instancing in the tunnel. Local +Z = mouth direction."""
    rng = random.Random(seed)
    bm = bmesh.new()
    add_cell(bm, (0, 0, 0), r, wall, depth, rng)
    me = bpy.data.meshes.new(name + "_Wax")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(wax)
    ob = bpy.data.objects.new(name, me)
    link(ob, col)
    add_mod(ob, "SUBSURF", levels=1, render_levels=1)
    parts = [ob]
    if level is not None:
        bm = bmesh.new()
        add_cell_honey(bm, (0, 0, 0), r - wall * 0.9, depth, level, rng, bulge=(-0.006 if not capped else 0.004))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + "_Honey")
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(honey)
        hb = bpy.data.objects.new(name + "_Honey", me)
        link(hb, col)
        hb.parent = ob
        add_mod(hb, "SUBSURF", levels=1, render_levels=1)
        parts.append(hb)
    return parts


def build_comb_chunk(name="COMB", col=None, cells_across=7, r=0.034, wall=0.0055, depth=0.085, seed=0,
                     wax=None, honey=None, fill=0.8):
    """Broken piece of honeycomb: an irregular blob of cells, honey in most of them, a few empty."""
    rng = random.Random(seed)
    wax = wax or mat_wax("MAT_WaxChunk")
    honey = honey or mat_honey("MAT_HoneyCell", density=7.0)
    bw, bh = bmesh.new(), bmesh.new()
    placed = []
    dx = r * math.sqrt(3)
    dy = r * 1.5
    R = cells_across * dx / 2
    from mathutils import noise as mn
    for j in range(-cells_across, cells_across + 1):
        for i in range(-cells_across, cells_across + 1):
            x = (i + 0.5 * (j % 2)) * dx
            y = j * dy
            ang = math.atan2(y, x)
            rad = R * (0.78 + 0.3 * mn.noise(Vector((math.cos(ang) * 1.3 + seed * 3.1, math.sin(ang) * 1.3, seed))))
            if math.hypot(x, y * 1.15) > rad:
                continue
            d = depth * rng.uniform(0.92, 1.05)
            placed.append((x, y))
            add_cell(bw, (x, y, 0), r * 1.03, wall, d, rng)
            if rng.random() < fill:
                add_cell_honey(bh, (x, y, 0), r - wall * 0.9, d, -rng.uniform(0.004, 0.02), rng, bulge=-0.003)
    root = empty(name + "_Root", col=col)
    for bm, nm, mt in ((bw, "_Wax", wax), (bh, "_Honey", honey)):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(name + nm)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.materials.append(mt)
        ob = bpy.data.objects.new(name + nm, me)
        link(ob, col)
        ob.parent = root
        if nm == "_Honey":
            add_mod(ob, "SUBSURF", levels=1, render_levels=1)
        else:
            me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))   # crisp wax facets
            add_mod(ob, "BEVEL", width=wall * 0.35, segments=2, limit_method="ANGLE")
    return root
