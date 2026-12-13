"""Shot 6 fix item 15: the orange drink helix as a VISCOUS LIQUID SHEET instead of a round plastic tube.

1. sheet_mesh(): a ribbon mesh swept along a centreline. Cross-section = a thin sheet (1.0-1.6 mm) that
   ends in two bulbous RIMS (Taylor-Culick rims of a retracting sheet, 2.6-3.6 mm across), width / sheet
   thickness / rim size vary along the length (noise + a varicose 'beads-on-a-string' swell on each rim,
   the start of Rayleigh-Plateau breakup), and the sheet twists about its own axis. Near the can opening
   the section closes to a round pour stream and fans out into the sheet.
   Rim LIGAMENTS: fingers pulled out of the rims with a pinched neck and a droplet bulb on the tip.
   Per-vertex attributes: u (arc fraction), ctr (centreline point), nn (sheet normal), lc = (arc length m,
   b m across the sheet, b/W).
2. sheet_gn(): constant-topology growth (no 'topology differs' motion-blur loss): vertices outside the
   keyed [Start, End] window collapse onto their own centreline point (zero-area -> invisible), inside it a
   rounded tail / fat leading head taper; the sheet breathes (width and thickness wobble independently,
   slow travelling undulation of the centreline), all evaluated at the ring centre so collapsed rings stay
   degenerate.
3. mat_sheet_drink(): translucent, saturated orange drink by ABSORPTION (thin sheet pale amber, rims and
   the pour stream deep orange: the thickness variation shows in the colour), clear IOR 1.345 skin with
   flowing capillary ripples + flow lines, tiny entrained BUBBLES and a little rim micro-foam that stream
   along the ribbon with the flow, an analytic camera-relative softbox highlight (noise-free at 8 spp: the
   light rig turns with the camera in shot 6, so the highlight is rig-relative), tinted transparent shadow
   (orange light through the drink instead of a black shadow) and a cheap clone for deep bounces.
4. spray(): drops / ligament fragments released from the rim fingers after the head passes
   (fx.liquid_surf.shard_drops + mat_drop) -> breakup into DROPLETS at the edges.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import lib
from fx import liquid_surf as LS


def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def _smax(a, b, k):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25


# ------------------------------------------------------------------ cross-section
def profile(W, t, rrL, rrR, n_top=22, thin_mid=0.25):
    """Closed loop [(b, y)] of a sheet with rims; b across (-W..W), y through the sheet.
    W half width, t sheet thickness (centre), rrL / rrR rim radii. Top boundary is a function of b
    (smooth union of the two rim discs and the sheet slab), resampled by ARC LENGTH so the rims get the
    vertices; bottom is the mirror. Constant vertex count: 2 * n_top - 2."""
    rrL = max(rrL, 0.5 * t * 1.02); rrR = max(rrR, 0.5 * t * 1.02)
    cL = max(0.0, W - rrL); cR = max(0.0, W - rrR)
    k = 0.35 * min(rrL, rrR)

    def y_of(b):
        dR = math.sqrt(max(0.0, rrR * rrR - (b - cR) ** 2))
        dL = math.sqrt(max(0.0, rrL * rrL - (b + cL) ** 2))
        sh = 0.0
        if -cL <= b <= cR and W > 0:
            sh = 0.5 * t * (1.0 - thin_mid * (1.0 - (b / W) ** 2))          # thinner in the middle
        return _smax(_smax(dR, dL, k), sh, k)

    fine = []
    M = 400
    for i in range(M + 1):
        th = -0.5 * math.pi + math.pi * i / M
        b = W * math.sin(th)
        y = 0.0 if i in (0, M) else y_of(b)
        fine.append((b, y))
    cum = [0.0]
    for i in range(1, len(fine)):
        cum.append(cum[-1] + math.hypot(fine[i][0] - fine[i - 1][0], fine[i][1] - fine[i - 1][1]))
    tot = cum[-1]
    top = []
    j = 0
    for i in range(n_top):
        s = tot * i / (n_top - 1)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        a = (s - cum[j]) / max(1e-12, cum[j + 1] - cum[j])
        top.append((fine[j][0] + (fine[j + 1][0] - fine[j][0]) * a, fine[j][1] + (fine[j + 1][1] - fine[j][1]) * a))
    top[0] = (-W, 0.0); top[-1] = (W, 0.0)
    bot = [(b, -y) for b, y in reversed(top[1:-1])]
    return top + bot                                 # -W .. W over the top, back under the bottom


# ------------------------------------------------------------------ centreline utilities
def resample(pts, n):
    """Uniform arc-length resample of a polyline -> (points, total length)."""
    cum = [0.0]
    for i in range(1, len(pts)):
        cum.append(cum[-1] + (pts[i] - pts[i - 1]).length)
    tot = cum[-1]
    out = []
    j = 0
    for i in range(n):
        s = tot * i / (n - 1)
        while j < len(cum) - 2 and cum[j + 1] < s:
            j += 1
        a = (s - cum[j]) / max(1e-12, cum[j + 1] - cum[j])
        out.append(pts[j].lerp(pts[j + 1], a))
    return out, tot


def frames_along(pts, twist):
    """(T, N, B) per point: N = the sheet normal, mostly radial (the sheet wraps the can like a band),
    twisted by twist[i] radians about T."""
    n = len(pts)
    out = []
    for i in range(n):
        a = pts[max(0, i - 1)]; b = pts[min(n - 1, i + 1)]
        T = (b - a).normalized()
        r = Vector((pts[i].x, pts[i].y, 0.0))
        if r.length < 1e-6:
            r = Vector((0, -1, 0))
        r.normalize()
        N0 = (r - T * r.dot(T)).normalized()
        B0 = T.cross(N0)
        c, s = math.cos(twist[i]), math.sin(twist[i])
        N = (N0 * c + B0 * s).normalized()
        B = T.cross(N).normalized()
        out.append((T, N, B))
    return out


# ------------------------------------------------------------------ mesh
def _finger(bm, verts_attr, base, d, side_n, r0, length, rnd, segs=10):
    """Ligament pulled out of a rim: tapered neck + droplet bulb at the tip, revolved about d."""
    d = d.normalized()
    e1 = side_n - d * side_n.dot(d)
    if e1.length < 1e-6:
        e1 = d.orthogonal()
    e1.normalize(); e2 = d.cross(e1)
    rb = r0 * rnd.uniform(0.45, 0.62)                  # tip droplet
    rn = r0 * rnd.uniform(0.18, 0.30)                  # pinched neck
    xb = length - rb
    rings = []
    K = 14
    for k in range(K):
        x = -r0 * 0.6 + (xb + 0.94 * rb + r0 * 0.6) * k / (K - 1)
        if x < xb - 1.6 * rb:                           # neck: rim radius -> neck
            q = (x + r0 * 0.6) / max(1e-6, xb - 1.6 * rb + r0 * 0.6)
            r = r0 * 0.9 * (1 - q) ** 1.3 + rn * (1 - (1 - q) ** 1.3)
        else:
            dx = x - xb
            r = max(rn, math.sqrt(max(0.0, rb * rb - dx * dx)))
        rings.append((x, r))
    vs = []
    for x, r in rings:
        ring = []
        for j in range(segs):
            a = 2 * math.pi * j / segs
            ring.append(bm.verts.new(base + d * x + (e1 * math.cos(a) + e2 * math.sin(a)) * r))
        vs.append(ring)
    tip = bm.verts.new(base + d * (xb + rb))
    for k in range(len(vs) - 1):
        for j in range(segs):
            jj = (j + 1) % segs
            bm.faces.new((vs[k][j], vs[k][jj], vs[k + 1][jj], vs[k + 1][j]))
    for j in range(segs):
        bm.faces.new((vs[-1][j], vs[-1][(j + 1) % segs], tip))
    allv = [v for ring in vs for v in ring] + [tip]
    verts_attr.extend(allv)
    return base + d * (xb + rb), rb


def sheet_mesh(name, centre, n_ring, width_fn, thick_fn, rim_fn, twist_fn, fingers=(), seed=0, n_top=22):
    """centre: dense polyline (Vectors, parent space). *_fn(u, s_m) -> value (s_m arc length in m).
    fingers: [(u, side +-1, length, lean)] ligaments. Returns (object, info dict)."""
    rnd = random.Random(seed)
    pts, Ltot = resample(centre, n_ring)
    us = [i / (n_ring - 1) for i in range(n_ring)]
    tw = [twist_fn(u, u * Ltot) for u in us]
    fr = frames_along(pts, tw)
    bm = bmesh.new()
    au = bm.verts.layers.float.new("u")              # layers first: adding one later invalidates BMVerts
    actr = bm.verts.layers.float_vector.new("ctr")
    ann = bm.verts.layers.float_vector.new("nn")
    alc = bm.verts.layers.float_vector.new("lc")
    rings = []
    ring_data = []
    for i, u in enumerate(us):
        sm = u * Ltot
        W = width_fn(u, sm); t = thick_fn(u, sm); rL, rR = rim_fn(u, sm)
        prof = profile(W, t, rL, rR, n_top=n_top)
        T, N, B = fr[i]
        ring = [bm.verts.new(pts[i] + B * b + N * y) for b, y in prof]
        rings.append(ring)
        ring_data.append((u, pts[i], N, [(b, b / max(W, 1e-6)) for b, _ in prof], W, rL, rR))
    m = len(rings[0])
    for i in range(n_ring - 1):
        A, Bv = rings[i], rings[i + 1]
        for j in range(m):
            k = (j + 1) % m
            bm.faces.new((A[j], A[k], Bv[k], Bv[j]))
    # attributes
    for i, ring in enumerate(rings):
        u, c, N, bb, W, rL, rR = ring_data[i]
        for v, (b, sb) in zip(ring, bb):
            v[au] = u; v[actr] = c; v[ann] = N; v[alc] = Vector((u * Ltot, b, sb))
    tips = []
    for (uf, side, length, lean) in fingers:
        i = max(1, min(n_ring - 2, int(round(uf * (n_ring - 1)))))
        u, c, N, bb, W, rL, rR = ring_data[i]
        T, Nn, B = fr[i]
        r0 = rR if side > 0 else rL
        base = c + B * (side * (W - r0))
        d = B * side + Nn * lean + T * rnd.uniform(-0.35, 0.35)
        new = []
        tip, rb = _finger(bm, new, base, d, Nn, r0, length, rnd)
        for v in new:
            v[au] = u; v[actr] = c; v[ann] = N
            v[alc] = Vector((u * Ltot, side * W, float(side)))
        tips.append(dict(u=u, p=tip, d=d.normalized(), rb=rb))
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o, dict(L=Ltot, pts=pts, frames=fr, tips=tips)


# ------------------------------------------------------------------ growth / taper / wobble (GN)
def sheet_gn(o, L, tail=0.010, head=0.012, blob=0.30, wob_w=0.10, wob_t=0.22, drift=0.0010, size=0.030,
             speed=0.35):
    """Adds the 'Sheet' GN modifier. Returns (modifier, start_id, end_id) socket identifiers to key."""
    ng = bpy.data.node_groups.new(o.name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    s_in = ng.interface.new_socket("Start", in_out="INPUT", socket_type="NodeSocketFloat")
    e_in = ng.interface.new_socket("End", in_out="INPUT", socket_type="NodeSocketFloat")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; Lk = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def na(nm, typ):
        n = N.new("GeometryNodeInputNamedAttribute"); n.data_type = typ; n.inputs["Name"].default_value = nm
        return n.outputs["Attribute"]

    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                Lk(v, n.inputs[i])
        return n.outputs[0]

    def vm(op, a, b=None, scale=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        Lk(a, n.inputs[0])
        if b is not None:
            Lk(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                Lk(scale, n.inputs["Scale"])
        return n.outputs["Vector"] if op != "DOT_PRODUCT" else n.outputs["Value"]

    u = na("u", "FLOAT"); ctr = na("ctr", "FLOAT_VECTOR"); nn = na("nn", "FLOAT_VECTOR")
    pos = N.new("GeometryNodeInputPosition").outputs[0]
    st, en = gi.outputs["Start"], gi.outputs["End"]
    tu, hu = tail / L, head / L
    a = m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", u, st), tu), 0.0), 1.0)
    b = m("MINIMUM", m("MAXIMUM", m("DIVIDE", m("SUBTRACT", en, u), hu), 0.0), 1.0)

    def round_(x):        # sqrt(1 - (1 - x)^2)
        return m("SQRT", m("MAXIMUM", m("SUBTRACT", 1.0, m("POWER", m("SUBTRACT", 1.0, x), 2.0)), 0.0))
    # the tail sits in the can opening while Start == 0: no tail rounding there
    tail_on = m("MINIMUM", m("DIVIDE", st, tu), 1.0)          # fades in over one tail length: no pop
    a2 = m("ADD", m("MULTIPLY", round_(a), tail_on), m("MULTIPLY", m("SUBTRACT", 1.0, tail_on), m("GREATER_THAN", m("SUBTRACT", u, st), -1e-6)))
    tap = m("MULTIPLY", a2, round_(b))
    # fat leading head (the flow front piles up)
    db = m("DIVIDE", m("SUBTRACT", m("SUBTRACT", en, u), 1.7 * hu), 1.3 * hu)
    tap = m("MULTIPLY", tap, m("ADD", 1.0, m("MULTIPLY", m("EXPONENT", m("MULTIPLY", m("MULTIPLY", db, db), -1.0)), blob)))
    # breathing: noise at the RING centre (same for the whole ring -> collapsed rings stay degenerate)
    tm = N.new("GeometryNodeInputSceneTime")
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.0 / size; nz.inputs["Detail"].default_value = 1.0
    Lk(ctr, nz.inputs["Vector"]); Lk(m("MULTIPLY", tm.outputs["Seconds"], speed), nz.inputs["W"])
    sepc = N.new("ShaderNodeSeparateXYZ"); Lk(nz.outputs["Color"], sepc.inputs[0])
    fw = m("ADD", 1.0, m("MULTIPLY", m("SUBTRACT", nz.outputs["Fac"], 0.5), 2 * wob_w))
    ft = m("ADD", 1.0, m("MULTIPLY", m("SUBTRACT", sepc.outputs[1], 0.5), 2 * wob_t))
    off = vm("SUBTRACT", pos, ctr)
    on = vm("SCALE", nn, scale=vm("DOT_PRODUCT", off, nn))
    ob = vm("SUBTRACT", off, on)
    new_off = vm("ADD", vm("SCALE", ob, scale=fw), vm("SCALE", on, scale=ft))
    new_off = vm("SCALE", new_off, scale=tap)
    half = N.new("FunctionNodeInputVector"); half.vector = (0.5, 0.5, 0.5)
    dv = vm("SCALE", vm("SUBTRACT", nz.outputs["Color"], half.outputs[0]), scale=2 * drift)
    newp = vm("ADD", vm("ADD", ctr, dv), new_off)
    sp = N.new("GeometryNodeSetPosition")
    Lk(gi.outputs["Geometry"], sp.inputs["Geometry"]); Lk(newp, sp.inputs["Position"])
    ss = N.new("GeometryNodeSetShadeSmooth")
    Lk(sp.outputs[0], ss.inputs["Geometry"]); Lk(ss.outputs[0], go.inputs[0])
    md = o.modifiers.new("Sheet", "NODES"); md.node_group = ng
    return md, s_in.identifier, e_in.identifier


def key_window(o, md, sid, eid, start_keys, end_keys, interp="BEZIER"):
    # Blender 5.x: modifier inputs live in md.properties.inputs.<identifier>.value
    for keys, ident in ((start_keys, sid), (end_keys, eid)):
        sock = getattr(md.properties.inputs, ident)
        for f, v in keys:
            sock.value = v; sock.keyframe_insert("value", frame=f)
    fcs = {}
    for fc in lib._fcurves(o.animation_data.action):
        if f".{sid}." in fc.data_path:
            fcs["start"] = fc
        elif f".{eid}." in fc.data_path:
            fcs["end"] = fc
        if interp != "BEZIER":
            for kp in fc.keyframe_points:
                kp.interpolation = interp
    return fcs


def head_frame(fc_end, u, f0, f1):
    """First frame at which the growing head reaches arc fraction u (None if never)."""
    for f in range(f0, f1 + 1):
        if fc_end.evaluate(f) >= u:
            return f
    return None


# ------------------------------------------------------------------ material
def mat_sheet_drink(name="MAT_S6_Sheet", tint=(1.0, 0.90, 0.74), absorb=(1.0, 0.62, 0.06), density=800.0,
                    glow=(1.0, 0.42, 0.06), glow_strength=0.15, rough=0.018, flow=0.0016, frames=(480, 660),
                    bubbles=1.0, foam=0.6, windows=None, shadow_tint=(1.0, 0.66, 0.36)):
    """Drink sheet (see module doc). lc attribute: (arc length m, b m, b/W). flow: m/frame the bubbles /
    ripples stream along the ribbon. windows: [(cam-space dir, (half_u, half_v), radiance)]."""
    if windows is None:
        windows = [((-0.42, 0.62, 0.66), (0.22, 0.15), 3.5),            # key softbox: up-left of the lens
                   ((0.80, 0.30, 0.52), (0.07, 0.30), 2.5)]             # tall strip: right
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")

    def mth(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def mr(v, a, b, c=0.0, d=1.0):
        n = N.new("ShaderNodeMapRange"); n.clamp = True; n.interpolation_type = "SMOOTHSTEP"
        L(v, n.inputs["Value"])
        for k, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            n.inputs[k].default_value = val
        return n.outputs["Result"]

    at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "lc"
    sp = N.new("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0])
    X, Bm, SB = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    T = LS._time_value(nt, frames[0], frames[1], 1.0)             # frames since shot start
    xf = mth("SUBTRACT", X, mth("MULTIPLY", T, flow))               # advected along the ribbon

    def vec(x, y, z):
        c = N.new("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            if isinstance(v, (int, float)):
                c.inputs[i].default_value = v
            else:
                L(v, c.inputs[i])
        return c.outputs[0]

    rim = mr(mth("ABSOLUTE", SB), 0.62, 0.95)                       # 1 on the rims
    # ---- surface: capillary ripples + flow lines (both advected)
    n1 = N.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 260.0; n1.inputs["Detail"].default_value = 2.0
    L(vec(xf, Bm, mth("MULTIPLY", T, 0.00012)), n1.inputs["Vector"])
    n2 = N.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 900.0; n2.inputs["Detail"].default_value = 1.0
    L(vec(mth("MULTIPLY", xf, 0.10), Bm, 0.0), n2.inputs["Vector"])
    h = mth("ADD", mth("MULTIPLY", n1.outputs["Fac"], 0.6), mth("MULTIPLY", n2.outputs["Fac"], 0.4))
    # ---- entrained bubbles (cells 3.2 mm, sparse, denser near the rims) + rim micro-foam
    vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"
    vo.inputs["Scale"].default_value = 1.0 / 0.0032
    L(vec(xf, Bm, mth("MULTIPLY", T, 0.00004)), vo.inputs["Vector"])
    rc = N.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], rc.inputs[0])
    present = mth("LESS_THAN", rc.outputs[0], mth("ADD", 0.16 * bubbles, mth("MULTIPLY", rim, 0.30 * bubbles)))
    rad = mth("ADD", 0.10, mth("MULTIPLY", rc.outputs[1], 0.20))             # 0.3 .. 1.0 mm
    dd = mth("DIVIDE", vo.outputs["Distance"], rad)
    ring = mth("MULTIPLY", mr(dd, 0.55, 0.95), mr(dd, 1.25, 0.98))           # bright bubble wall
    inside = mr(dd, 1.0, 0.85)
    bub = mth("MULTIPLY", present, mth("MAXIMUM", ring, mth("MULTIPLY", inside, 0.25)))
    v2 = N.new("ShaderNodeTexVoronoi"); v2.voronoi_dimensions = "3D"; v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Scale"].default_value = 1.0 / 0.0011
    L(vec(xf, Bm, mth("MULTIPLY", T, 0.00006)), v2.inputs["Vector"])
    nc = N.new("ShaderNodeTexNoise"); nc.inputs["Scale"].default_value = 140.0; nc.inputs["Detail"].default_value = 2.0
    L(vec(xf, Bm, 0.0), nc.inputs["Vector"])
    lace = mth("MULTIPLY", mr(v2.outputs["Distance"], 0.10, 0.0), mr(nc.outputs["Fac"], 0.52, 0.64))
    fo = mth("MULTIPLY", mth("MULTIPLY", lace, mr(mth("ABSOLUTE", SB), 0.80, 0.97)), 0.85 * foam)
    milk = mth("MINIMUM", mth("ADD", bub, fo), 1.0)
    h = mth("ADD", h, mth("MULTIPLY", milk, 0.5))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.00025
    L(h, bp.inputs["Height"])

    def drink(normal=None):
        b = N.new("ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (*tint, 1)
        b.inputs["Transmission Weight"].default_value = 1.0
        b.inputs["Roughness"].default_value = rough
        b.inputs["IOR"].default_value = 1.345
        if normal is not None:
            L(normal, b.inputs["Normal"])
        return b

    main = drink(bp.outputs[0])
    # backlit glow through the body: strongest face-on, none at the Fresnel rim
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    L(bp.outputs[0], lw.inputs["Normal"])
    main.inputs["Emission Color"].default_value = (*glow, 1)
    L(mr(lw.outputs["Facing"], 0.15, 0.85, glow_strength, 0.0), main.inputs["Emission Strength"])
    # bubbles / foam: milky, rougher, less transmissive
    # (a plain diffuse + glossy pair, not a 2nd Principled: Cycles' 64-closure limit)
    fd = N.new("ShaderNodeBsdfDiffuse"); fd.inputs["Color"].default_value = (1.0, 0.86, 0.68, 1)
    L(bp.outputs[0], fd.inputs["Normal"])
    fg = N.new("ShaderNodeBsdfGlossy"); fg.inputs["Roughness"].default_value = 0.12
    L(bp.outputs[0], fg.inputs["Normal"])
    fm = N.new("ShaderNodeMixShader"); fm.inputs[0].default_value = 0.12
    L(fd.outputs[0], fm.inputs[1]); L(fg.outputs[0], fm.inputs[2])
    mx = N.new("ShaderNodeMixShader"); L(mth("MULTIPLY", milk, 0.75), mx.inputs[0])
    L(main.outputs[0], mx.inputs[1]); L(fm.outputs[0], mx.inputs[2])
    surf = mx.outputs[0]
    # analytic camera-relative softbox reflections (noise-free at 8 spp)
    geo = N.new("ShaderNodeNewGeometry")
    nb = N.new("ShaderNodeVectorMath"); nb.operation = "NORMALIZE"; L(bp.outputs[0], nb.inputs[0])
    ng_ = N.new("ShaderNodeVectorMath"); ng_.operation = "SCALE"; ng_.inputs["Scale"].default_value = -1.0
    L(geo.outputs["Incoming"], ng_.inputs[0])
    rv = N.new("ShaderNodeVectorMath"); rv.operation = "REFLECT"
    L(ng_.outputs[0], rv.inputs[0]); L(nb.outputs[0], rv.inputs[1])
    vt = N.new("ShaderNodeVectorTransform"); vt.vector_type = "VECTOR"
    vt.convert_from = "WORLD"; vt.convert_to = "CAMERA"
    L(rv.outputs[0], vt.inputs[0])
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.345
    L(bp.outputs[0], fr.inputs["Normal"])
    for dirc, half, rad_ in windows:
        d = Vector(dirc).normalized()
        uu = d.cross(Vector((0, 1, 0)))
        uu = uu.normalized() if uu.length > 1e-4 else Vector((1, 0, 0))
        vv = uu.cross(d).normalized()

        def dot(v3):
            n = N.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; n.inputs[1].default_value = tuple(v3)
            L(vt.outputs[0], n.inputs[0]); return n.outputs["Value"]
        rd = dot(d)
        pos = mth("MAXIMUM", rd, 1e-3)
        win = None
        for ax, hh in ((uu, half[0]), (vv, half[1])):
            e = mr(mth("ABSOLUTE", mth("DIVIDE", dot(ax), pos)), hh, hh * 0.45)
            win = e if win is None else mth("MULTIPLY", win, e)
        win = mth("MULTIPLY", mth("MULTIPLY", win, mth("GREATER_THAN", rd, 0.05)), fr.outputs[0])
        win = mth("MULTIPLY", win, mth("SUBTRACT", 1.0, mth("MULTIPLY", milk, 0.6)))
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.97, 0.93, 1)
        L(mth("MULTIPLY", win, rad_), em.inputs["Strength"])
        ad = N.new("ShaderNodeAddShader"); L(surf, ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
        surf = ad.outputs[0]
    # camera rays get the full look; shadow rays: tinted transparency (orange light through the drink);
    # deep transmission / glossy bounces: plain clone
    lp = N.new("ShaderNodeLightPath")
    deep = mth("MAXIMUM", mth("GREATER_THAN", lp.outputs["Transmission Depth"], 1.5),
               mth("GREATER_THAN", lp.outputs["Glossy Depth"], 0.5))
    md_ = N.new("ShaderNodeMixShader"); L(deep, md_.inputs[0]); L(surf, md_.inputs[1]); L(drink().outputs[0], md_.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (*shadow_tint, 1)
    ms = N.new("ShaderNodeMixShader"); L(lp.outputs["Is Shadow Ray"], ms.inputs[0])
    L(md_.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2])
    L(ms.outputs[0], out.inputs["Surface"])
    va = N.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*absorb, 1); va.inputs["Density"].default_value = density
    L(va.outputs[0], out.inputs["Volume"])
    return m


# ------------------------------------------------------------------ spray from the rim fingers
def spray(name, tips, fc_end, f0, f1, mat, rnd, per_tip=(1, 3), speed=(0.00012, 0.00045), size=(0.0005, 0.0015),
          extra=(), fl=(0.75, 1.0), stretch=2.5, max_stretch=2.4, keep=None):
    """Drops (and a few stretched ligament fragments) pinch off the finger tips after the head passes.
    extra: [dict(p, v, t0, r, fl)] additional drops. Positions in the parent (helix root) space."""
    drops = list(extra)
    for tp in tips:
        fh = head_frame(fc_end, tp["u"], f0, f1)
        if fh is None:
            continue
        nk = rnd.randint(*per_tip)
        for k in range(nk):
            t0 = fh + rnd.uniform(6, 40) + 10 * k
            if t0 > f1 - 4:
                continue
            d = (tp["d"] + Vector((rnd.gauss(0, 0.25), rnd.gauss(0, 0.25), rnd.gauss(0, 0.25)))).normalized()
            r = min(tp["rb"] * rnd.uniform(0.6, 1.0), rnd.uniform(*size))
            v = d * rnd.uniform(*speed)
            lig = rnd.random() < 0.25
            drops.append(dict(p=tp["p"] + d * r * 0.5, v=v, t0=t0, r=r * (0.8 if lig else 1.0),
                              fl=rnd.uniform(*fl), roll=rnd.uniform(0, 6.28)))
    if keep is not None:                       # e.g. thin out the drops that drift far from the sheet
        drops = [dd for dd in drops if keep(dd)]
    o = LS.shard_drops(name, drops, mat, gravity=-0.000004, stretch=stretch, max_stretch=max_stretch, subdiv=2)
    grow_in(o, frames=3.0)
    return o, drops


def grow_in(o, frames=3.0):
    """Shard drops pinch off instead of popping in: scale ramps 0 -> 1 over `frames` after t0
    (graph surgery on this object's own shard_drops node group; fx.liquid_surf is untouched)."""
    ng = o.modifiers["Shards"].node_group
    N = ng.nodes; L = ng.links.new
    rad = [n for n in N if n.bl_idname == "GeometryNodeInputNamedAttribute" and n.inputs["Name"].default_value == "rad"][0]
    t0 = [n for n in N if n.bl_idname == "GeometryNodeInputNamedAttribute" and n.inputs["Name"].default_value == "t0"][0]
    rs = [lk.to_node for lk in rad.outputs["Attribute"].links
          if lk.to_node.bl_idname == "ShaderNodeMath" and lk.to_node.operation == "MULTIPLY"][0]
    alive_sock = rs.inputs[1].links[0].from_socket
    tm = N.new("GeometryNodeInputSceneTime")
    d = N.new("ShaderNodeMath"); d.operation = "SUBTRACT"; L(tm.outputs["Frame"], d.inputs[0]); L(t0.outputs["Attribute"], d.inputs[1])
    g = N.new("ShaderNodeMath"); g.operation = "DIVIDE"; g.use_clamp = True; L(d.outputs[0], g.inputs[0]); g.inputs[1].default_value = frames
    sq = N.new("ShaderNodeMath"); sq.operation = "SQRT"; L(g.outputs[0], sq.inputs[0])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L(alive_sock, mm.inputs[0]); L(sq.outputs[0], mm.inputs[1])
    L(mm.outputs[0], rs.inputs[1])


# ------------------------------------------------------------------ phase-3 step-2 additions (shot 6 only)
def bead_train(seed, L, spacing, amp=0.30, base=0.80, size_jit=0.40, space_jit=0.50, p_lig=0.22, step=0.0002):
    """Irregular Rayleigh-Plateau beading along a rim: bead spacing +-space_jit, bead size +-size_jit, and
    some neighbouring beads merged into longer even ligament runs (no necklace). Returns f(s_m) -> factor
    (about base .. base + amp*(1+size_jit)), sampled on a fine grid and linearly interpolated."""
    rnd = random.Random(seed)
    n = int(L / step) + 2
    val = [base] * n
    s = rnd.uniform(0, spacing)
    while s < L + spacing:
        d = spacing * rnd.uniform(1 - space_jit, 1 + space_jit)
        if rnd.random() < p_lig:
            # ligament run: 2-3.5 bead spacings of thick, nearly even thread with soft ends
            ln = d * rnd.uniform(2.0, 3.5)
            a = amp * rnd.uniform(0.40, 0.65)
            c, hw = s + ln / 2, ln / 2
            prof = lambda x, hw=hw: _smooth(-hw, -hw * 0.55, x) * (1 - _smooth(hw * 0.55, hw, x))
            s += ln + d * 0.5
        else:
            a = amp * rnd.uniform(1 - size_jit, 1 + size_jit)
            hw = d * rnd.uniform(0.38, 0.55)
            c = s
            prof = lambda x, hw=hw: 0.5 * (1 + math.cos(math.pi * max(-1.0, min(1.0, x / hw))))
            s += d
        i0, i1 = max(0, int((c - hw) / step)), min(n - 1, int((c + hw) / step) + 1)
        for i in range(i0, i1 + 1):
            val[i] = max(val[i], base + a * prof(i * step - c))

    def f(sm):
        x = max(0.0, min(n - 1.001, sm / step))
        i = int(x); t = x - i
        return val[i] * (1 - t) + val[i + 1] * t
    return f


def _glint_nodes(nt, normal_sock, lights, rim, rim_col, camera_only=True, near=(0.30, 0.50, 0.12)):
    """Analytic camera-relative specular glints (Blinn lobe toward each rig light, evaluated on the camera
    hit -> noise-free at 8 spp even on 2-px drops) + a thin Fresnel rim. Returns a shader socket to ADD.
    lights: [(cam-space dir to light, cos_inner, cos_outer, strength, colour)]."""
    N = nt.nodes; L = nt.links.new

    def mth(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]
    geo = N.new("ShaderNodeNewGeometry")
    nrm = normal_sock if normal_sock is not None else geo.outputs["Normal"]
    vtn = N.new("ShaderNodeVectorTransform"); vtn.vector_type = "NORMAL"
    vtn.convert_from = "WORLD"; vtn.convert_to = "CAMERA"; L(nrm, vtn.inputs[0])
    vti = N.new("ShaderNodeVectorTransform"); vti.vector_type = "VECTOR"
    vti.convert_from = "WORLD"; vti.convert_to = "CAMERA"; L(geo.outputs["Incoming"], vti.inputs[0])
    nn = N.new("ShaderNodeVectorMath"); nn.operation = "NORMALIZE"; L(vtn.outputs[0], nn.inputs[0])
    vi = N.new("ShaderNodeVectorMath"); vi.operation = "NORMALIZE"; L(vti.outputs[0], vi.inputs[0])
    # near-lens drops are big on screen (their real highlight resolves) and defocused (a boosted glint
    # blooms into white bokeh discs): fade the boost out toward the lens by camera-ray length
    lpn = N.new("ShaderNodeLightPath")
    att = N.new("ShaderNodeMapRange"); att.clamp = True
    L(lpn.outputs["Ray Length"], att.inputs["Value"])
    att.inputs["From Min"].default_value = near[0]; att.inputs["From Max"].default_value = near[1]
    att.inputs["To Min"].default_value = near[2]; att.inputs["To Max"].default_value = 1.0
    acc = None
    for d, c_in, c_out, strength, col in lights:
        d = Vector(d).normalized()
        hv = N.new("ShaderNodeVectorMath"); hv.operation = "ADD"; L(vi.outputs[0], hv.inputs[0])
        hv.inputs[1].default_value = tuple(d)
        hn = N.new("ShaderNodeVectorMath"); hn.operation = "NORMALIZE"; L(hv.outputs[0], hn.inputs[0])
        dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"
        L(nn.outputs[0], dt.inputs[0]); L(hn.outputs[0], dt.inputs[1])
        mr = N.new("ShaderNodeMapRange"); mr.clamp = True; mr.interpolation_type = "SMOOTHSTEP"
        L(dt.outputs["Value"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = c_out; mr.inputs["From Max"].default_value = c_in
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1)
        L(mth("MULTIPLY", mth("MULTIPLY", mr.outputs["Result"], strength), att.outputs["Result"]), em.inputs["Strength"])
        if acc is None:
            acc = em.outputs[0]
        else:
            ad = N.new("ShaderNodeAddShader"); L(acc, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    if rim > 0:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.10
        L(nrm, lw.inputs["Normal"])
        mr = N.new("ShaderNodeMapRange"); mr.clamp = True; mr.interpolation_type = "SMOOTHSTEP"
        L(lw.outputs["Facing"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value = 0.55; mr.inputs["From Max"].default_value = 0.92
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*rim_col, 1)
        L(mth("MULTIPLY", mth("MULTIPLY", mr.outputs["Result"], rim), att.outputs["Result"]), em.inputs["Strength"])
        ad = N.new("ShaderNodeAddShader"); L(acc, ad.inputs[0]); L(em.outputs[0], ad.inputs[1]); acc = ad.outputs[0]
    if camera_only:                     # keep the glints out of reflections / refractions of the drop
        lp = N.new("ShaderNodeLightPath")
        em0 = N.new("ShaderNodeEmission"); em0.inputs["Strength"].default_value = 0.0
        mx = N.new("ShaderNodeMixShader"); L(lp.outputs["Is Camera Ray"], mx.inputs[0])
        L(em0.outputs[0], mx.inputs[1]); L(acc, mx.inputs[2]); acc = mx.outputs[0]
    return acc


# key softbox up-left of the lens, strip right (the rig turns with the camera) - camera space (x right, y up, -z fwd)
GLINT_LIGHTS = [((-0.42, 0.62, 0.66), 0.9965, 0.9850, 8.0, (1.0, 0.97, 0.92)),
                ((0.80, 0.30, 0.52), 0.9975, 0.9900, 4.0, (1.0, 0.97, 0.93))]


def mat_spray_drop(name, tint=(1.0, 0.92, 0.78), absorb=(1.0, 0.70, 0.20), density=150.0, emit=(1.0, 0.50, 0.10),
                   emit_strength=0.22, lights=None, rim=0.25, rim_col=(1.0, 0.88, 0.72), gain=1.0,
                   near=(0.30, 0.50, 0.12)):
    """Translucent orange drink drop for the spray (fx.liquid_surf.mat_drop optics, lighter absorption so
    1-3 mm drops stay see-through orange instead of brown flakes) + analytic glint and Fresnel rim, so
    every drop carries a sharp catch-light even at 480x270 / 8 spp."""
    m = LS.mat_drop(name, tint=tint, absorb=absorb, density=density, emit=emit, emit_strength=emit_strength)
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    surf = out.inputs["Surface"].links[0].from_socket
    lights = [(d, ci, co, st * gain, c) for d, ci, co, st, c in (lights or GLINT_LIGHTS)]
    g = _glint_nodes(nt, None, lights, rim * gain, rim_col, near=near)
    ad = nt.nodes.new("ShaderNodeAddShader"); nt.links.new(surf, ad.inputs[0]); nt.links.new(g, ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs["Surface"])
    return m
