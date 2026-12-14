"""Shot 6 (f480-660, 0:16-0:22) "Spiral + liquid helix".

The can (opened, sweating, as in shots 3-5) rises into frame from below at the top of its
boom launch, decelerates into slow motion and hangs in the warm-taupe void, spiralling:
it spins about its own axis while its axis rolls / precesses.  A thick ribbon of orange drink
pours out of the opening and wraps around the can in a helix (bevelled curve, mapped taper so
both ends stay rounded, displaced surface wobble, mat_liquid), a thinner second strand and loose
globs follow.  Ice cubes (rounded, mat_ice), orange + lemon slices (peel / pith / membrane /
translucent segmented flesh) and fine droplets float around it, frozen mid-air, slowly turning.
Camera: 50 mm, a 180 deg orbit (eased, never fully stops so it cuts in motion), light rig turns
with the camera so the can keeps its approved lighting.  Clean upper-left space for MG "WAKE".
Ends with an ice cube drifting toward the can's flank -> shot 7 (shatter).

Builders for citrus slices / ice cubes / droplets live here; shot 7 imports them.

Phase 3 fix item 15 (shot 6 only; s07 still uses build_helix / make_citrus unchanged):
  - build_helix_sheet(): the helix is a viscous drink SHEET (fx.helix_sheet) with bulbous varicose rims,
    rim ligaments + pinching tip drops, spray breaking off the rims, entrained bubbles / rim micro-foam,
    absorption-coloured translucent orange, analytic rig-relative softbox highlights.
  - citrus: fx.citrus_real slices (oil-gland pores, pith, membranes, juice vesicles, SSS, natural colours)
    + a hero orange wedge floating beside the can near the focal plane + juice spray off slices / wedge.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import lib
from fx import citrus_real as CR
from shots import s01, s04

SHOT = dict(id=6)

CAN_ROT_Z = -0.14             # base rotation that turns the MAC logo to a camera at -Y
LIGHT_GAIN = 0.80
Z0 = 0.50                     # hang height of the can base (world), floor hidden: pure taupe void


# =============================================================== small utilities
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def obj_from_bm(name, bm, smooth_shade=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth_shade:
        me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def child(o, parent):
    o.parent = parent
    o.matrix_parent_inverse.identity()
    return o


def new_empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.location = loc
    return e


def key_matrix(o, f, M, prev=None):
    """Keyframe a world-space matrix (object without parent). Returns the euler for compat."""
    loc, rot, scl = M.decompose()
    eul = rot.to_euler("XYZ", prev) if prev is not None else rot.to_euler("XYZ")
    o.location = loc; o.rotation_euler = eul; o.scale = scl
    o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f)
    o.keyframe_insert("scale", frame=f)
    return eul


def random_axis(rnd):
    v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
    return v.normalized()


# =============================================================== materials
def _bump(nt, height_socket, strength, distance=0.0004):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    nt.links.new(height_socket, b.inputs["Height"])
    return b.outputs["Normal"]


def mat_peel(name, color, dimple_scale=900.0):
    """Citrus rind (flavedo): waxy, dimpled, a little subsurface."""
    m, b = lib._principled(name)
    nt = m.node_tree
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.34
    b.inputs["Subsurface Weight"].default_value = 0.25
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.45, 0.15)
    b.inputs["Subsurface Scale"].default_value = 0.0015
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.12
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = dimple_scale
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    nt.links.new(_bump(nt, vo.outputs["Distance"], 0.35, 0.0003), b.inputs["Normal"])
    return m


def mat_pith(name, color):
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Subsurface Weight"].default_value = 0.8
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.85, 0.6)
    b.inputs["Subsurface Scale"].default_value = 0.0025
    b.inputs["Coat Weight"].default_value = 0.4
    b.inputs["Coat Roughness"].default_value = 0.08
    return m


def mat_flesh(name, color, color2):
    """Translucent, juicy citrus pulp: SSS + some transmission + wet coat; vesicle cells are
    radially elongated voronoi cells in polar object coordinates (slice centre = origin)."""
    m, b = lib._principled(name)
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b.inputs["Roughness"].default_value = 0.18
    b.inputs["IOR"].default_value = 1.36
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.55, 0.2)
    b.inputs["Subsurface Scale"].default_value = 0.004
    b.inputs["Transmission Weight"].default_value = 0.25
    b.inputs["Coat Weight"].default_value = 0.7
    b.inputs["Coat Roughness"].default_value = 0.04
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    at = N.new("ShaderNodeMath"); at.operation = "ARCTAN2"
    L(sp.outputs["Y"], at.inputs[0]); L(sp.outputs["X"], at.inputs[1])
    cx = N.new("ShaderNodeCombineXYZ"); L(sp.outputs["X"], cx.inputs["X"]); L(sp.outputs["Y"], cx.inputs["Y"])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(cx.outputs[0], ln.inputs[0])
    mr = N.new("ShaderNodeMath"); mr.operation = "MULTIPLY"; mr.inputs[1].default_value = 260.0
    L(ln.outputs["Value"], mr.inputs[0])
    ma = N.new("ShaderNodeMath"); ma.operation = "MULTIPLY"; ma.inputs[1].default_value = 22.0
    L(at.outputs[0], ma.inputs[0])
    pv = N.new("ShaderNodeCombineXYZ"); L(mr.outputs[0], pv.inputs["X"]); L(ma.outputs[0], pv.inputs["Y"])
    L(sp.outputs["Z"], pv.inputs["Z"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.0
    L(pv.outputs[0], vo.inputs["Vector"])
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*color, 1); mix.inputs["B"].default_value = (*color2, 1)
    sx = N.new("ShaderNodeSeparateColor"); L(vo.outputs["Color"], sx.inputs[0])
    L(sx.outputs[0], mix.inputs["Factor"])
    L(mix.outputs["Result"], b.inputs["Base Color"])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L(vo.outputs["Distance"], inv.inputs[1])
    L(_bump(nt, inv.outputs[0], 0.45, 0.0005), b.inputs["Normal"])
    return m


_MATS = {}


def citrus_mats(kind):
    if kind in _MATS:
        return _MATS[kind]
    if kind == "orange":
        d = dict(peel=mat_peel("MAT_Peel_Orange", (0.92, 0.25, 0.012)),
                 pith=mat_pith("MAT_Pith_Orange", (0.93, 0.80, 0.58)),
                 memb=mat_pith("MAT_Memb_Orange", (0.95, 0.70, 0.42)),
                 flesh=mat_flesh("MAT_Flesh_Orange", (1.0, 0.36, 0.035), (0.95, 0.22, 0.015)))
    else:
        d = dict(peel=mat_peel("MAT_Peel_Lemon", (0.90, 0.62, 0.02)),
                 pith=mat_pith("MAT_Pith_Lemon", (0.93, 0.90, 0.70)),
                 memb=mat_pith("MAT_Memb_Lemon", (0.94, 0.88, 0.62)),
                 flesh=mat_flesh("MAT_Flesh_Lemon", (1.0, 0.80, 0.16), (0.96, 0.66, 0.07)))
    _MATS[kind] = d
    return d


def _depth_escape(m, max_depth):
    """Past `max_depth` transmission bounces the surface turns into a clear Transparent BSDF, so
    deep internal-reflection paths in ice (rounded cube + core = many interfaces) see the taupe set
    instead of dying black at the render's bounce limit (the 'dark ice' look)."""
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = N.new("ShaderNodeLightPath")
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = max_depth
    L(lp.outputs["Transmission Depth"], gt.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    L(gt.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


def mat_ice_clear(name):
    m = lib.mat_ice(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.04
    for n in m.node_tree.nodes:                     # lib's melt bump (0.25) frosts the refraction -> grey
        if n.bl_idname == "ShaderNodeBump":         # 'sugar cube' ice; keep only a hint of it
            n.inputs["Strength"].default_value = 0.12
    return _depth_escape(m, 3.5)


def mat_ice_core(name):
    """Cloudy frozen core inside a cube: milky white subsurface (trapped air). The clear ice around
    it casts no shadow (see make_ice_cube), so the core is lit and reads white, not grey."""
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.6
    b.inputs["Subsurface Weight"].default_value = 1.0
    b.inputs["Subsurface Radius"].default_value = (1.0, 1.0, 1.0)
    b.inputs["Subsurface Scale"].default_value = 0.003
    return m


def mat_drink(name="MAT_S6_Liquid", density=30.0):
    """lib.mat_liquid tuned for the light look: bright amber-orange citrus drink. Lighter
    absorption (thick parts go deep amber, never cola-brown) plus a faint orange 'backlit
    scatter' emission so the ribbon glows against the warm taupe."""
    m = lib.mat_liquid(name)
    nt = m.node_tree
    va = [n for n in nt.nodes if n.bl_idname == "ShaderNodeVolumeAbsorption"][0]
    va.inputs["Density"].default_value = density
    va.inputs["Color"].default_value = (1.0, 0.55, 0.16, 1)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1.0, 0.70, 0.40, 1)
    b.inputs["Emission Color"].default_value = (1.0, 0.38, 0.06, 1)
    b.inputs["Emission Strength"].default_value = 0.14
    return m


def add_refraction_env(ctx, radius=2.0):
    """Studio 'cyc' seen ONLY by transmission rays (ice, liquid, drops): warm-taupe walls, a soft
    bright softbox overhead, a darker floor.  The world's camera glow uses Window coordinates, which
    turn dark for bent refraction rays, so without this the ice reads black/grey (not the light look).
    Parented to the light rig so it rides with the can (and turns with the camera in shot 6)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=radius)
    o = obj_from_bm("SET_S6_RefractEnv", bm)
    m = bpy.data.materials.new("MAT_RefractEnv"); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sp.inputs[0])
    dv = N.new("ShaderNodeMath"); dv.operation = "DIVIDE"; dv.inputs[1].default_value = radius
    L(sp.outputs["Z"], dv.inputs[0])
    rp = N.new("ShaderNodeValToRGB"); L(dv.outputs[0], rp.inputs["Fac"])
    rp.color_ramp.elements[0].position = 0.0
    rp.color_ramp.elements[0].color = (0.16, 0.105, 0.08, 1)                    # warm floor / under
    rp.color_ramp.elements[1].position = 0.50
    rp.color_ramp.elements[1].color = (*lib.TAUPE_CENTER, 1)                    # horizon: the taupe set
    e3 = rp.color_ramp.elements.new(0.80); e3.color = (0.62, 0.48, 0.40, 1)
    e4 = rp.color_ramp.elements.new(0.95); e4.color = (2.2, 1.95, 1.75, 1)      # overhead softbox
    # remap z/R from [-1, 1] to [0, 1]
    ad = N.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.5
    ad.inputs[2].default_value = 0.5
    L(dv.outputs[0], ad.inputs[0]); L(ad.outputs[0], rp.inputs["Fac"])
    em = N.new("ShaderNodeEmission"); L(rp.outputs["Color"], em.inputs["Color"])
    L(em.outputs[0], N["Material Output"].inputs["Surface"])
    lib.link(o, m)
    for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_volume_scatter", "visible_shadow"):
        setattr(o, attr, False)
    o.visible_transmission = True
    if ctx.rig is not None:
        child(o, ctx.rig)
    return o


# =============================================================== citrus slice
def _revolve(prof, segs=64):
    """Closed (r, z) cross-section loop revolved about Z -> closed ring solid (bmesh)."""
    bm = bmesh.new()
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((r * ca, r * sa, z)) for r, z in prof])
    n = len(prof)
    for i in range(segs):
        A, B = rings[i], rings[(i + 1) % segs]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((A[j], B[j], B[k], A[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _rrect(r0, r1, h, c, n=3):
    """Rounded-rectangle ring cross-section: r in [r0, r1], z in [-h, h], corner radius c."""
    c = min(c, h * 0.99, (r1 - r0) * 0.49)
    pts = []
    for cx, cz, a0 in ((r1 - c, h - c, 0), (r0 + c, h - c, 90), (r0 + c, -h + c, 180), (r1 - c, -h + c, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + c * math.cos(a), cz + c * math.sin(a)))
    return pts


def _chaikin(pts, it=2):
    for _ in range(it):
        out = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            out.append(p * 0.75 + q * 0.25); out.append(p * 0.25 + q * 0.75)
        pts = out
    return pts


def _wedge_outline(a0, a1, r0, r1, gap, n_arc=8):
    g = gap / 2
    def edge(a, rho, side):
        return Vector((rho * math.cos(a), rho * math.sin(a))) + g * side * Vector((-math.sin(a), math.cos(a)))
    pts = [edge(a0, r0, 1), edge(a0, r1, 1)]
    b0, b1 = a0 + math.asin(min(0.9, g / r1)), a1 - math.asin(min(0.9, g / r1))
    for i in range(1, n_arc):
        a = b0 + (b1 - b0) * i / n_arc
        pts.append(Vector((r1 * math.cos(a), r1 * math.sin(a))))
    pts += [edge(a1, r1, -1), edge(a1, r0, -1)]
    return _chaikin(pts, 2)


def _pillow(outline, h_c, h_e, K=4):
    """Juicy segment: outline at |z| = h_e, domes to h_c at the centroid (top and bottom)."""
    bm = bmesh.new()
    c = sum(outline, Vector((0, 0))) / len(outline)
    tops, bots = [], []
    for k in range(K):
        s = math.cos(0.5 * math.pi * k / K)
        z = h_e + (h_c - h_e) * math.sqrt(max(0.0, 1 - s * s))
        ring = [c + (p - c) * s for p in outline]
        tops.append([bm.verts.new((p.x, p.y, z)) for p in ring])
        bots.append([bm.verts.new((p.x, p.y, -z)) for p in ring])
    n = len(outline)
    apex_t = bm.verts.new((c.x, c.y, h_c)); apex_b = bm.verts.new((c.x, c.y, -h_c))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bots[0][i], bots[0][j], tops[0][j], tops[0][i]))            # side band
        for k in range(K - 1):
            bm.faces.new((tops[k][i], tops[k][j], tops[k + 1][j], tops[k + 1][i]))
            bm.faces.new((bots[k + 1][i], bots[k + 1][j], bots[k][j], bots[k][i]))
        bm.faces.new((tops[-1][i], tops[-1][j], apex_t))
        bm.faces.new((bots[-1][j], bots[-1][i], apex_b))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def make_citrus(name, kind="orange", seed=0):
    """Citrus wheel in its own XY plane (thickness along local Z), origin = centre.
    Returns the root empty (animate it)."""
    rnd = random.Random(seed)
    M = citrus_mats(kind)
    if kind == "orange":
        R, T, nseg, peel_w, pith_w = 0.031, 0.0068, 10, 0.0021, 0.0024
    else:
        R, T, nseg, peel_w, pith_w = 0.025, 0.0060, 9, 0.0016, 0.0020
    h = T / 2
    root = new_empty(name)
    root.empty_display_size = R
    peel = obj_from_bm(name + "_Peel", _revolve(_rrect(R - peel_w, R, h, 0.0012, 3), 72))
    pith = obj_from_bm(name + "_Pith", _revolve(_rrect(R - peel_w - pith_w, R - peel_w + 0.0003, h * 0.90, 0.0008, 2), 72))
    memb = obj_from_bm(name + "_Memb", _revolve(_rrect(0.0004, R - peel_w - pith_w + 0.0006, h * 0.52, 0.0006, 2), 48))
    for o, mk in ((peel, "peel"), (pith, "pith"), (memb, "memb")):
        lib.link(o, M[mk]); child(o, root)
    # segments
    r0, r1 = 0.0026, R - peel_w - pith_w - 0.00035
    bm_all = bmesh.new()
    off = rnd.uniform(0, 2 * math.pi)
    for i in range(nseg):
        a0 = off + 2 * math.pi * i / nseg; a1 = off + 2 * math.pi * (i + 1) / nseg
        jit = rnd.uniform(-0.06, 0.06) * (a1 - a0)
        outl = _wedge_outline(a0 + jit, a1 + jit * 0.5, r0, r1 * rnd.uniform(0.985, 1.0), 0.00085)
        seg = _pillow(outl, h * rnd.uniform(0.86, 0.98), h * 0.62)
        me = bpy.data.meshes.new("tmp"); seg.to_mesh(me); seg.free()
        bm_all.from_mesh(me); bpy.data.meshes.remove(me)
    flesh = obj_from_bm(name + "_Flesh", bm_all)
    lib.link(flesh, M["flesh"]); child(flesh, root)
    return root


# =============================================================== ice cube
def rounded_cube_bm(size=(0.026, 0.024, 0.022), bevel=0.0034, segs=3, seed=0, jitter=0.00025):
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    bmesh.ops.bevel(bm, geom=bm.edges[:] + bm.verts[:], offset=bevel, segments=segs, profile=0.5,
                    affect="EDGES", clamp_overlap=True)
    # a hair of melt irregularity
    for v in bm.verts:
        v.co += Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * jitter
    for f in bm.faces:
        f.smooth = True
    return bm


_ICE = {}
CORE_K = (0.18, 0.155, 0.21)            # cloudy-core half-extents as a fraction of the cube size


def ice_mats():
    if not _ICE:
        _ICE["clear"] = mat_ice_clear("MAT_IceCube")
        _ICE["core"] = mat_ice_core("MAT_IceCore")
    return _ICE


def make_ice_cube(name, size=(0.026, 0.024, 0.022), seed=0, core=True):
    m = ice_mats()
    o = obj_from_bm(name, rounded_cube_bm(size, seed=seed))
    lib.link(o, m["clear"])
    o.visible_shadow = False            # clear ice: no black refraction shadow on its own core / the can
    if core:
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        rnd = random.Random(seed + 99)
        for v in bm.verts:
            v.co = Vector((v.co.x * size[0] * CORE_K[0], v.co.y * size[1] * CORE_K[1], v.co.z * size[2] * CORE_K[2]))
            v.co *= 1.0 + rnd.uniform(-0.15, 0.15)
        c = obj_from_bm(name + "_Core", bm)
        lib.link(c, m["core"]); child(c, o)
        c.visible_shadow = False
    return o


def drop_mesh(name="FX_Drop_Mesh"):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    return me


# =============================================================== liquid helix
def taper_object(name, n=64, head=0.06, tail=0.10):
    """Taper profile (mapped onto the visible part): rounded tail, fat rounded head."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "2D"
    sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    for i in range(n):
        u = i / (n - 1)
        a = min(1.0, u / tail); b = min(1.0, (1 - u) / head)
        y = math.sqrt(max(0.0, 1 - (1 - a) ** 2)) * math.sqrt(max(0.0, 1 - (1 - b) ** 2))
        y *= 1.0 + 0.25 * math.exp(-((u - 0.93) / 0.04) ** 2)          # the leading blob
        sp.points[i].co = (u, max(y, 0.0), 0.0, 1.0)
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    return o


def liquid_curve(name, pts, radii, depth, taper, mat, wobble_obj, wobble=0.0012, noise=0.010):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_mode = "ROUND"; cu.bevel_depth = depth; cu.bevel_resolution = 5
    cu.use_fill_caps = True
    cu.taper_object = taper; cu.use_map_taper = True; cu.taper_radius_mode = "MULTIPLY"
    cu.bevel_factor_mapping_start = "SPLINE"; cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, (p, r) in enumerate(zip(pts, radii)):
        sp.points[i].co = (p.x, p.y, p.z, 1.0); sp.points[i].radius = r
    o = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(o)
    lib.link(o, mat)
    md = o.modifiers.new("Wobble", "NODES"); md.node_group = wobble_group(name + "_GN", wobble, noise)
    return o


def wobble_group(name, strength, size, speed=0.35):
    """Geometry-nodes surface wobble for a bevelled curve (curve objects take no Displace):
    offset along the normal by animated 4D noise (W = scene seconds * speed), then smooth shading."""
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    pos = N.new("GeometryNodeInputPosition"); nrm = N.new("GeometryNodeInputNormal")
    tm = N.new("GeometryNodeInputSceneTime")
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.0 / size; nz.inputs["Detail"].default_value = 1.5
    L(pos.outputs[0], nz.inputs["Vector"])
    mw = N.new("ShaderNodeMath"); mw.operation = "MULTIPLY"; mw.inputs[1].default_value = speed
    L(tm.outputs["Seconds"], mw.inputs[0]); L(mw.outputs[0], nz.inputs["W"])
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = 0.5
    L(nz.outputs["Fac"], sub.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = strength * 2.0
    L(sub.outputs[0], mul.inputs[0])
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    L(nrm.outputs[0], sc.inputs[0]); L(mul.outputs[0], sc.inputs["Scale"])
    sp = N.new("GeometryNodeSetPosition")
    L(gi.outputs[0], sp.inputs["Geometry"]); L(sc.outputs[0], sp.inputs["Offset"])
    ss = N.new("GeometryNodeSetShadeSmooth")
    L(sp.outputs[0], ss.inputs["Geometry"]); L(ss.outputs[0], go.inputs[0])
    return ng


def helix_points(n, turns, r_in, r_out, z_top, z_bot, phase_deg=0.0, rise=0.028, wav=0.004, seed=0):
    """Stream from the can opening: up-and-out arc, then a descending helix around the can
    (CAN_Root space; azimuth convention of s01.ldir: 0 = local -Y)."""
    rnd = random.Random(seed)
    ph = rnd.uniform(0, 6.28)
    pts = []
    for i in range(n):
        u = i / (n - 1)
        a = math.radians(phase_deg) + turns * 2 * math.pi * u
        r = r_in + (r_out - r_in) * smooth(0.0, 0.2, u) + wav * math.sin(5 * math.pi * u + ph) * smooth(0.1, 0.3, u)
        z = z_top + (z_bot - z_top) * smooth(0.06, 1.0, u) + rise * math.sin(math.pi * min(1.0, u / 0.26))
        pts.append(Vector((r * math.sin(a), -r * math.cos(a), z)))
    return pts


def build_helix(ctx, s, e, can_root):
    """Liquid helix parented (via a spinning empty) to the can."""
    hroot = new_empty("FX_S6_HelixRoot"); child(hroot, can_root)
    for f, deg in ((s, 0.0), (s + 60, -35.0), (e, -95.0)):
        hroot.rotation_euler = (0, 0, math.radians(deg)); hroot.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(hroot, "LINEAR")
    wob = new_empty("FX_S6_WobbleTex"); child(wob, hroot)
    for f, z in ((s, 0.0), (e, 0.05)):
        wob.location = (0.0, 0.01 * (f - s) / (e - s), z); wob.keyframe_insert("location", frame=f)
    lib.set_interp(wob, "LINEAR")
    liq = mat_drink()
    tp = taper_object("FX_S6_Taper")
    # main ribbon (starts at the opening: CAN_Root local (0, -0.011, ~0.131))
    n = 240
    pts = helix_points(n, 2.1, 0.0110, 0.051, 0.1325, -0.012, phase_deg=0.0, seed=2)
    rnd = random.Random(4)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    radii = []
    for i in range(n):
        u = i / (n - 1)
        r = 0.45 + 0.55 * smooth(0.0, 0.22, u)
        r *= 1.0 + 0.16 * math.sin(19 * u + ph[0]) + 0.08 * math.sin(41 * u + ph[1])
        radii.append(r)
    main = liquid_curve("FX_S6_Helix", pts, radii, 0.0062, tp, liq, wob)
    child(main, hroot)
    # thin secondary strand, opposite phase, wider and later
    pts2 = helix_points(n, 1.6, 0.0105, 0.062, 0.1330, 0.010, phase_deg=40.0, rise=0.036, wav=0.006, seed=5)
    radii2 = [(0.5 + 0.5 * smooth(0, 0.2, i / (n - 1))) * (1 + 0.2 * math.sin(27 * i / (n - 1) + ph[2]))
              for i in range(n)]
    sec = liquid_curve("FX_S6_Helix2", pts2, radii2, 0.0026, tp, liq, wob, wobble=0.0006)
    child(sec, hroot)
    # growth: ribbon pours out and wraps (ease-out), tail detaches late
    def kf(cu, path, keys):
        for f, v in keys:
            setattr(cu, path, v); cu.keyframe_insert(path, frame=f)
    kf(main.data, "bevel_factor_end", [(s, 0.21), (s + 22, 0.52), (s + 70, 0.86), (e, 1.0)])
    kf(main.data, "bevel_factor_start", [(s, 0.0), (s + 90, 0.0), (e, 0.12)])
    kf(sec.data, "bevel_factor_end", [(s, 0.0), (s + 14, 0.0), (s + 50, 0.55), (s + 110, 0.92), (e, 1.0)])
    kf(sec.data, "bevel_factor_start", [(s, 0.0), (s + 80, 0.0), (e, 0.25)])
    # loose globs / droplets shed by the ribbon (hroot space), drifting outward
    gl = drop_mesh("FX_S6_Glob_Mesh")
    rnd = random.Random(12)
    for k in range(18):
        u = rnd.uniform(0.12, 0.95)
        i = int(u * (n - 1))
        p = pts[i]
        rad = Vector((p.x, p.y, 0)).normalized()
        out = rad * rnd.uniform(0.008, 0.02) + Vector((0, 0, rnd.uniform(-0.006, 0.006)))
        o = bpy.data.objects.new(f"FX_S6_Glob{k:02d}", gl); ctx.sc.collection.objects.link(o)
        lib.link(o, liq); child(o, hroot)
        r = rnd.uniform(0.0011, 0.0032)
        f0 = s + int(10 + 70 * u)
        for f in range(s, e + 1, 6):
            t = max(0.0, (f - f0) / (e - f0))
            o.location = p + out * (0.35 + t * 1.4)
            sq = 1.0 + 0.25 * math.sin(0.25 * f + k)
            o.scale = (r * sq, r / sq, r)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        lib.show_between(o, f0, e + 1)
    return hroot, main, sec


def build_helix_sheet(ctx, s, e, can_root):
    """Fix item 15 variant of build_helix (shot 6 only; s07 keeps build_helix): the same two pours on the
    same helix paths and growth timing, but as viscous liquid SHEETS with bulbous varicose rims, rim
    ligaments with pinching tip drops, spray breaking off the rims, entrained bubbles / rim micro-foam,
    translucent absorption-coloured drink (fx.helix_sheet)."""
    from fx import helix_sheet as HS
    from fx import liquid_surf as LS
    hroot = new_empty("FX_S6_HelixRoot"); child(hroot, can_root)
    for f, deg in ((s, 0.0), (s + 60, -35.0), (e, -95.0)):
        hroot.rotation_euler = (0, 0, math.radians(deg)); hroot.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(hroot, "LINEAR")
    # s09 drink hue: lighter green absorption so the thick overlaps stay rich orange juice, not iced-tea brown
    liq = HS.mat_sheet_drink("MAT_S6_Sheet", absorb=(1.0, 0.55, 0.12), density=480.0, frames=(s, e),
                             glow_strength=0.22)
    rnd = random.Random(4)
    ph = [rnd.uniform(0, 6.28) for _ in range(12)]
    TAU = 2 * math.pi

    # ---- main pour: round stream at the opening fans out into a ~17 mm sheet with rims
    c1 = helix_points(2400, 2.1, 0.0110, 0.051, 0.1325, -0.012, phase_deg=0.0, seed=2)

    def spread(u):
        return smooth(0.0, 0.13, u)

    def w1(u, sm):
        W = 0.0034 + (0.0086 - 0.0034) * spread(u)
        W *= 1.0 + spread(u) * (0.20 * math.sin(TAU * sm / 0.115 + ph[0]) + 0.09 * math.sin(TAU * sm / 0.047 + ph[1]))
        return W * (1.0 - 0.30 * smooth(0.86, 1.0, u))

    def t1(u, sm):
        return (0.0030 * (1 - spread(u)) + 0.0015 * spread(u)) * (1.0 + 0.25 * math.sin(TAU * sm / 0.075 + ph[2]))

    # irregular beading (spacing +-50 %, size +-40 %, some beads merged into ligament runs): no necklace
    bL = HS.bead_train(21, 1.6, 0.0112, amp=0.42, base=0.78)
    bR = HS.bead_train(22, 1.6, 0.0120, amp=0.42, base=0.78)

    def r1(u, sm):
        base = 0.0017
        vl = 0.00150 * (bL(sm) + 0.10 * math.sin(TAU * sm / 0.031 + ph[4]))
        vr = 0.00140 * (bR(sm) + 0.10 * math.sin(TAU * sm / 0.027 + ph[6]))
        k = spread(u)
        return base + (vl - base) * k, base + (vr - base) * k

    def tw1(u, sm):
        return spread(u) * (0.55 * math.sin(TAU * sm / 0.23 + ph[7]) + 0.22 * math.sin(TAU * sm / 0.081 + ph[8]))

    fr_rnd = random.Random(9)
    fingers = []
    for side in (-1, 1):
        u = fr_rnd.uniform(0.10, 0.16)
        while u < 0.985:
            fingers.append((u, side, fr_rnd.uniform(0.0025, 0.0068), fr_rnd.uniform(-0.45, 0.45)))
            u += fr_rnd.uniform(0.045, 0.10) * (0.6 if u > 0.8 else 1.0)
    main, info1 = HS.sheet_mesh("FX_S6_Helix", c1, 1000, w1, t1, r1, tw1, fingers=fingers, seed=3)
    lib.link(main, liq); child(main, hroot)
    md, sid, eid = HS.sheet_gn(main, info1["L"], tail=0.012, head=0.014, blob=0.28)
    fc1 = HS.key_window(main, md, sid, eid, [(s, 0.0), (s + 90, 0.0), (e, 0.12)],
                        [(s, 0.21), (s + 22, 0.52), (s + 70, 0.86), (e, 1.0)])

    # ---- thin second strand: a narrow sheet that necks into beads (Rayleigh-Plateau) toward its tail
    c2 = helix_points(2400, 1.6, 0.0105, 0.062, 0.1330, 0.010, phase_deg=40.0, rise=0.036, wav=0.006, seed=5)

    def w2(u, sm):
        return (0.0016 + 0.0016 * smooth(0.0, 0.2, u)) * (1.0 + 0.15 * math.sin(TAU * sm / 0.06 + ph[9]))

    def t2(u, sm):
        return 0.0010 + 0.0010 * (1 - smooth(0.0, 0.2, u))

    b2L = HS.bead_train(23, 1.6, 0.0078, amp=0.62, base=0.72)
    b2R = HS.bead_train(24, 1.6, 0.0084, amp=0.62, base=0.72)

    def r2(u, sm):
        k = smooth(0.25, 0.9, u)
        return 0.00105 * (1.0 + (b2L(sm) - 1.0) * k), 0.00100 * (1.0 + (b2R(sm) - 1.0) * k)

    def tw2(u, sm):
        return 0.9 * math.sin(TAU * sm / 0.15 + ph[3])

    fingers2 = [(fr_rnd.uniform(0.3, 0.97), fr_rnd.choice((-1, 1)), fr_rnd.uniform(0.002, 0.004),
                 fr_rnd.uniform(-0.4, 0.4)) for _ in range(9)]
    sec, info2 = HS.sheet_mesh("FX_S6_Helix2", c2, 800, w2, t2, r2, tw2, fingers=fingers2, seed=6, n_top=16)
    lib.link(sec, liq); child(sec, hroot)
    md2, sid2, eid2 = HS.sheet_gn(sec, info2["L"], tail=0.008, head=0.006, blob=0.35, wob_w=0.12, wob_t=0.25)
    fc2 = HS.key_window(sec, md2, sid2, eid2, [(s, 0.0), (s + 80, 0.0), (e, 0.25)],
                        [(s, 0.0), (s + 14, 0.0), (s + 50, 0.55), (s + 110, 0.92), (e, 1.0)])

    # ---- breakup: drops / short ligaments pinch off the rim fingers once the head has passed, plus a few
    # bigger globs shed by the sheet (drift slowly outward)
    # translucent orange drops (density 800 -> 150 read as brown flakes) with an analytic glint + Fresnel rim
    drop_mat = HS.mat_spray_drop("MAT_S6_SheetDrops", tint=(1.0, 0.92, 0.78), absorb=(1.0, 0.70, 0.20),
                                 density=160.0, emit=(1.0, 0.48, 0.09), emit_strength=0.22)
    krnd = random.Random(77)

    def keep(dd, far=0.045):
        """thin the drops that end up > ~0.12 frame widths from the sheet by ~60 % (floating-debris cue)"""
        travel = dd["v"].length * max(0.0, e - dd["t0"])
        return travel < far or krnd.random() < 0.4
    grnd = random.Random(12)
    globs = []
    pts = info1["pts"]
    for k in range(12):
        u = grnd.uniform(0.15, 0.95)
        fh = HS.head_frame(fc1["end"], u, s, e)
        if fh is None:
            continue
        p = pts[int(u * (len(pts) - 1))]
        rad = Vector((p.x, p.y, 0)).normalized()
        d = (rad + Vector((0, 0, grnd.uniform(-0.4, 0.4)))).normalized()
        globs.append(dict(p=p + d * 0.004, v=d * grnd.uniform(0.00008, 0.00022), t0=fh + grnd.uniform(4, 30),
                          r=grnd.uniform(0.0012, 0.0024), fl=grnd.uniform(0.95, 1.0), roll=grnd.uniform(0, 6.28)))
    rnd_kw = dict(fl=(0.95, 1.0), stretch=1.0, max_stretch=1.3, keep=keep)   # round beads, not flat shards
    sp1, _ = HS.spray("FX_S6_SheetSpray", info1["tips"], fc1["end"], s, e, drop_mat, grnd, extra=globs, **rnd_kw)
    sp2, _ = HS.spray("FX_S6_SheetSpray2", info2["tips"], fc2["end"], s, e, drop_mat, grnd, per_tip=(1, 2),
                      size=(0.0004, 0.0010), **rnd_kw)
    for o in (sp1, sp2):
        child(o, hroot)
    return hroot, main, sec


# =============================================================== phase 4 (items 23/24): studio rig + caustics
# Shared by shots 6-9 (s07/s08/s09 import these). All placements are in RIG_Lights space (lib.lights_follow):
# origin = the can base, the camera looks along +Y (the rig turns with the camera in shots 6, 8, 9).
#
# Caustics, measured (phase 4): Cycles MNEE shadow caustics (Light.cycles.is_caustics_light, Object.cycles.
# is_caustics_caster / is_caustics_receiver) only fire in this build when scene caustics_refractive is ON
# (lib.setup_render turns it off), need the caster opaque to shadow rays, and ignore bump / volume: on the s06
# helix (thin, nearly flat drink sheet a few cm off a mostly-dielectric label) they gave only a faint tinted
# fill inside the ribbon's shadow at 1.76x the frame cost (480x270 8 spp f560: 5.4 -> 9.5 s), and nothing
# readable on the s08 C pool (grazing lens at liquid level). Fallback used instead (cheap, sharp, moves with
# the liquid): the casters' SHADOW-RAY transparency carries a caustic pattern (bright focus lines up to ~3x,
# darker cells ~0.5x, mean ~1x the tint) in the caster's own coordinates, so every light that passes through
# the liquid / ice projects a moving caustic net onto the receivers (label, floor, citrus) with the real light's
# direction and softness. A small hard "fresnel spot" per shot makes those nets crisp where a studio would.
P4_TGT = Vector((0.0, 0.0, lib.CAN_H / 2))


def _rig_light(ctx, name, kind, loc, tgt=P4_TGT, energy=1.0, color=(1, 1, 1), size=(0.1, 0.1)):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = color
    if kind == "AREA":
        ld.shape = "RECTANGLE"; ld.size, ld.size_y = size
    elif kind == "SPOT":
        ld.shadow_soft_size = size[0]; ld.spot_size = math.radians(40.0); ld.spot_blend = 0.6
    o = bpy.data.objects.new(name, ld); ctx.sc.collection.objects.link(o)
    o.parent = ctx.rig; o.matrix_parent_inverse.identity()
    o.location = Vector(loc)
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    ctx.lights.append(o)
    return o


def p4_rig(ctx, key_gain=1.0, rim_gain=1.0, strip_gain=1.0, tgt=P4_TGT, key_up=0.75, rim_up=0.45, rim_spread=0.55):
    """Item 23 in rig space (same geometry as the shots 1-5 phase 4 rig, s01.p4_*): the base key becomes a LARGE
    75 x 95 cm softbox above camera-left (~35 deg off the lens axis); the two peach-orange rims go BEHIND the can,
    one each side; ONE long vertical strip camera-right (the cool left strip is switched off). Power is rescaled by
    the distance change only (same irradiance), then by the per-shot gain. Call after lib.lights_follow."""
    tgt = Vector(tgt)

    def place(name, v, dist, gain):
        o = bpy.data.objects.get(name)
        if o is None:
            return None
        d0 = (o.location - tgt).length
        loc = tgt + v.normalized() * dist
        o.location = loc
        o.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
        o.data.energy *= gain * (dist / max(d0, 1e-4)) ** 2
        return o

    k = place("LGT_Key_Softbox", Vector((-0.85, -0.55, key_up)), 0.62, key_gain)
    if k is not None:
        k.data.shape = "RECTANGLE"; k.data.size, k.data.size_y = 0.75, 0.95
    for nm, sg in (("LGT_Rim_Orange_L", -1.0), ("LGT_Rim_Orange_R", 1.0)):
        place(nm, Vector((sg * rim_spread, 1.0, rim_up)), 0.42, rim_gain)
    st = bpy.data.objects.get("LGT_Strip_R")
    if st is not None:
        d0 = (st.location - tgt).length
        loc = tgt + Vector((0.9, -0.35, 0.0)).normalized() * 0.34
        st.location = loc
        look = tgt - loc; look.z = 0.0
        st.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()      # local Y (length) = world up
        st.data.size, st.data.size_y = 0.03, 1.1
        st.data.energy *= strip_gain * (0.34 / max(d0, 1e-4)) ** 2
    sl = bpy.data.objects.get("LGT_Strip_L")
    if sl is not None:
        sl.data.energy = 0.0; sl.hide_render = True
    return k


def p4_back_light(ctx, loc=(0.0, 0.55, 0.10), size=(0.45, 0.40), energy=12.0, color=(1.0, 0.42, 0.10), tgt=P4_TGT,
                  name="LGT_P4_BackAmber", receivers=None):
    """Item 23: peach-orange back light BEHIND the liquid (rig space): seen by transmission rays only through the
    drink (camera -> liquid -> this panel = backlit amber), lights the liquid's far side; never seen directly.
    receivers: objects it is linked to (light linking: the drink only, so ice / beads do not light up as
    glowing panes in front of it)."""
    o = _rig_light(ctx, name, "AREA", loc, tgt, energy, color, size)
    o.visible_transmission = True
    o.visible_glossy = False
    if receivers:
        co = bpy.data.collections.new("LL_" + name)
        for r in receivers:
            if r is not None:
                co.objects.link(r)
        o.light_linking.receiver_collection = co
    return o


def p4_caustic_spot(ctx, loc, energy=6.0, radius=0.004, color=(1.0, 0.93, 0.84), tgt=P4_TGT, glossy=False,
                    name="LGT_P4_CausticSpot", cone_deg=40.0, receivers=None):
    """Small hard fresnel spot (rig space) whose light passes through the liquid / ice: crisp caustic nets and a
    hard tinted shadow on the receivers. Flagged off the glossy (no extra hot point on the polished can) and,
    with `receivers`, light-linked to them only (it does not light the drink / fruit, it only crosses them)."""
    o = _rig_light(ctx, name, "SPOT", loc, tgt, energy, color, (radius, radius))
    o.data.spot_size = math.radians(cone_deg)
    o.visible_glossy = glossy
    o.visible_transmission = False
    if receivers:
        co = bpy.data.collections.new("LL_" + name)
        for r in receivers:
            if r is not None:
                co.objects.link(r)
        o.light_linking.receiver_collection = co
    return o


def caustic_pattern(nt, vec, scale=330.0, w=None, lo=0.45, hi=3.0, width=0.10, second=0.55):
    """Shader-node caustic net: two layers of Voronoi distance-to-edge (thin bright focus lines on dark cells),
    returns the multiplier socket (lo .. hi, mean ~1)."""
    N = nt.nodes; L = nt.links.new
    acc = None
    for k, (sc_, off) in enumerate(((scale, (0.0, 0.0, 0.0)), (scale * 1.73, (0.37, 0.11, 0.53)))):
        mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = off
        mp.inputs["Scale"].default_value = (sc_, sc_, sc_)
        L(vec, mp.inputs["Vector"])
        vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "4D" if w is not None else "3D"
        vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.0
        vo.inputs["Randomness"].default_value = 0.9
        L(mp.outputs["Vector"], vo.inputs["Vector"])
        if w is not None:
            L(w, vo.inputs["W"])
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.clamp = True
        mr.inputs["From Min"].default_value = width; mr.inputs["From Max"].default_value = 0.0
        mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 1.0 if k == 0 else second
        L(vo.outputs["Distance"], mr.inputs["Value"])
        if acc is None:
            acc = mr.outputs["Result"]
        else:
            ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.use_clamp = True
            L(acc, ad.inputs[0]); L(mr.outputs["Result"], ad.inputs[1]); acc = ad.outputs[0]
    out = N.new("ShaderNodeMapRange"); out.clamp = False
    out.inputs["From Min"].default_value = 0.0; out.inputs["From Max"].default_value = 1.0
    out.inputs["To Min"].default_value = lo; out.inputs["To Max"].default_value = hi
    L(acc, out.inputs["Value"])
    return out.outputs["Result"]


def caustic_shadow(mat, tint, vec_fn, extra=None, first_only=False, **kw):
    """Shadow rays through `mat` get Transparent(tint x caustic pattern) (see the phase 4 note above).
    Re-uses an existing 'Is Shadow Ray -> Transparent' mix when the material has one, else inserts one at the
    output. vec_fn(nt) -> vector socket for the pattern; extra(nt, mult) -> optional extra multiplier socket.
    first_only: the pattern acts on the first transparent hit of a shadow ray only (later hits = plain tint), so a
    thick multi-faced caster (ice) does not compound the gain into a blown-out interior."""
    nt = mat.node_tree; N = nt.nodes; L = nt.links.new
    tr = None
    for n in N:
        if n.bl_idname == "ShaderNodeMixShader" and n.inputs[0].is_linked:
            lk = n.inputs[0].links[0]
            if lk.from_node.bl_idname == "ShaderNodeLightPath" and lk.from_socket.name == "Is Shadow Ray" \
                    and n.inputs[2].is_linked and n.inputs[2].links[0].from_node.bl_idname == "ShaderNodeBsdfTransparent":
                tr = n.inputs[2].links[0].from_node
                break
    if tr is None:
        out = [n for n in N if n.bl_idname == "ShaderNodeOutputMaterial"][0]
        src = out.inputs["Surface"].links[0].from_socket
        lp = N.new("ShaderNodeLightPath"); tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        L(lp.outputs["Is Shadow Ray"], mx.inputs[0]); L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
        L(mx.outputs[0], out.inputs["Surface"])
    mult = caustic_pattern(nt, vec_fn(nt), **kw)
    if extra is not None:
        mult = extra(nt, mult)
    if first_only:
        lp2 = N.new("ShaderNodeLightPath")
        gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
        L(lp2.outputs["Transparent Depth"], gt.inputs[0])
        a = N.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[0].default_value = 1.0
        L(mult, a.inputs[1])
        b = N.new("ShaderNodeMath"); b.operation = "MULTIPLY_ADD"
        L(a.outputs[0], b.inputs[0]); L(gt.outputs[0], b.inputs[1]); L(mult, b.inputs[2])
        mult = b.outputs[0]
    cm = N.new("ShaderNodeVectorMath"); cm.operation = "SCALE"
    cm.inputs[0].default_value = tuple(tint)
    L(mult, cm.inputs["Scale"])
    L(cm.outputs[0], tr.inputs["Color"])
    return tr


def caustics_shadow_on(objs):
    for o in objs:
        if o is not None:
            o.visible_shadow = True


def p4_caustic_gobo(ctx, receivers, keys, loc, tgt, energy, color, cone_deg, scale, lo, hi, width, rate,
                    glossy=True, blend=0.35, name="LGT_P4_CausticGobo"):
    """Caustic gobo (light-node fallback): a small hard spot whose emission is a moving caustic net (direction / z
    -> caustic_pattern, W driven by time), light-linked to `receivers`. Models light refracted / reflected by
    moving liquid onto a nearby surface. keys: [(frame, energy factor)] (CONSTANT)."""
    from fx import liquid_surf as LS
    o = p4_caustic_spot(ctx, loc, energy=energy, radius=0.002, color=color, tgt=tgt, name=name,
                        cone_deg=cone_deg, receivers=receivers, glossy=glossy)
    o.data.spot_blend = blend
    o.data.use_nodes = True
    nt = o.data.node_tree; N = nt.nodes; L = nt.links.new
    em = [n for n in N if n.bl_idname == "ShaderNodeEmission"][0]
    tc = N.new("ShaderNodeTexCoord"); sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], sp.inputs[0])
    dx = N.new("ShaderNodeMath"); dx.operation = "DIVIDE"; L(sp.outputs[0], dx.inputs[0]); L(sp.outputs[2], dx.inputs[1])
    dy = N.new("ShaderNodeMath"); dy.operation = "DIVIDE"; L(sp.outputs[1], dy.inputs[0]); L(sp.outputs[2], dy.inputs[1])
    cv = N.new("ShaderNodeCombineXYZ"); L(dx.outputs[0], cv.inputs[0]); L(dy.outputs[0], cv.inputs[1])
    w = LS._time_value(nt, keys[0][0], keys[-1][0], rate)
    L(caustic_pattern(nt, cv.outputs[0], scale=scale, w=w, lo=lo, hi=hi, width=width), em.inputs["Strength"])
    for f, v in keys:
        o.data.energy = energy * v; o.data.keyframe_insert("energy", frame=f)
    lib.set_interp(o.data, "CONSTANT")
    return o


def p4_clear_beads(clear=0.65, name="FX_Condensation_MAT"):
    """Phase 4: under the big softbox key the condensation beads (true IOR-1.33 glass) refract the dark
    underside of the studio onto the label and read as dark grime specks. Shot-local fix (shots 6-8): blend the
    glass with a clear water skin (straight-through Transparent core + Fresnel-weighted sharp glossy = a clear
    drop with a catch-light): the beads keep a little lensing and their highlights, never a dark core."""
    m = bpy.data.materials.get(name)
    if m is None or m.get("p4_clear"):
        return m
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    out = [n for n in N if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    src = out.inputs["Surface"].links[0].from_socket
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    tr = N.new("ShaderNodeBsdfTransparent")
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02
    skin = N.new("ShaderNodeMixShader"); L(fr.outputs[0], skin.inputs[0])
    L(tr.outputs[0], skin.inputs[1]); L(gl.outputs[0], skin.inputs[2])
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = clear
    L(src, mx.inputs[1]); L(skin.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    m["p4_clear"] = True
    return m


# =============================================================== shot 6
# phase 4 (item 23) tuning for this shot: gains on top of LIGHT_GAIN, rig-space positions (camera along +Y)
P4_S6 = dict(key=2.5, rim=1.0, strip=1.0, beads_clear=0.65,
             back=dict(loc=(0.0, 0.55, 0.12), size=(0.50, 0.45), energy=0.4),
             spot=dict(loc=(-0.47, -0.13, 0.30), energy=4.0, radius=0.003, cone_deg=15.0),
             caus=dict(lo=0.85, hi=2.5))


def p4_lighting_s6(ctx):
    """Big key softbox upper-left, peach rims behind, one strip camera-right, an amber back panel the helix is
    seen against (backlit drink), and a small hard spot from upper-left-front whose light crosses the front of
    the helix onto the label (caustic net + tinted shadow)."""
    p4_rig(ctx, key_gain=P4_S6["key"], rim_gain=P4_S6["rim"], strip_gain=P4_S6["strip"])
    p4_caustic_spot(ctx, receivers=[ctx.body], **P4_S6["spot"])


def p4_back_s6(ctx):
    rc = [o for o in bpy.data.objects if o.name.startswith(("FX_S6_Helix", "FX_S6_SheetSpray")) and o.type == "MESH"]
    p4_back_light(ctx, receivers=rc, **P4_S6["back"])


def p4_caustics_s6(ctx, s, e):
    """Caustic transmission on the drink sheet's shadow rays: a net advected along the ribbon (its own 'lc'
    coordinates, same flow as the bubbles) + focus lines under the bulbous rims."""
    from fx import liquid_surf as LS
    m = bpy.data.materials.get("MAT_S6_Sheet")
    if m is None:
        return

    def vec(nt):
        N = nt.nodes; L = nt.links.new
        at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "lc"
        return at.outputs["Vector"]

    def extra(nt, mult):
        N = nt.nodes; L = nt.links.new
        at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = "lc"
        sp = N.new("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0])
        ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(sp.outputs[2], ab.inputs[0])
        rim = N.new("ShaderNodeMapRange"); rim.interpolation_type = "SMOOTHSTEP"
        rim.inputs["From Min"].default_value = 0.62; rim.inputs["From Max"].default_value = 0.92
        rim.inputs["To Min"].default_value = 0.85; rim.inputs["To Max"].default_value = 1.9
        L(ab.outputs[0], rim.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
        L(mult, mu.inputs[0]); L(rim.outputs["Result"], mu.inputs[1])
        return mu.outputs[0]
    w = LS._time_value(m.node_tree, s, e, 0.04)
    caustic_shadow(m, (1.0, 0.70, 0.40), vec, extra=extra, scale=260.0, w=w, width=0.13, **P4_S6["caus"])


def can_center_path(f, s):
    """World position of the can's base (origin). Rises in from below, decelerates into float."""
    t = f - s
    z = Z0 - 0.20 * math.exp(-t / 13.0) + 0.00018 * t
    x = 0.008 * math.sin(t / 60.0)
    return Vector((x, 0.0, z))


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[6]           # 480, 660
    sc = ctx.sc
    sc.cycles.volume_biased = True
    ctx.floor.visible_camera = False       # mid-air: clean taupe void for the camera; the can still reflects the warm floor

    # continuity: the same opened, sweating can as shots 3-5 (part of the sweat shaken off)
    s04.cold_can(ctx, density=0.45)
    p4_clear_beads(P4_S6["beads_clear"])
    s04.open_can(ctx)
    fr = bpy.data.objects.get("FX_FrostShell")          # the boom shook the frost bloom off: beads only,
    if fr:                                              # and the peach MAC logo reads clean while tilted
        fr.hide_render = True

    can = ctx.can
    cam, aim = lib.camera_rig(ctx, lens=50.0, fstop=6.3)
    cam.data.clip_start = 0.01

    # ---- camera orbit: 180 deg, eased but still moving at the cuts
    def az_of(f):
        t = (f - s) / (e - 1 - s)
        ease = 0.62 * t + 0.38 * (3 * t * t - 2 * t ** 3)
        return math.radians(-100.0 + 180.0 * ease)

    def el_of(f):
        t = (f - s) / (e - 1 - s)
        return math.radians(-4.0 + 13.0 * smooth(0, 1, t))

    # ---- can: spin about its own axis (logo meets the camera mid-shot), axis rolls / precesses
    prev = None
    centers = {}
    for f in range(s, e + 1):
        t = (f - s) / (e - s)
        az = az_of(min(f, e - 1))
        # relative spin to the camera: -62 deg at the start (cone graphic + logo edge, never the barcode) -> logo to camera ~f540-600 -> +56 at the end (logo still on the right edge for the cut into shot 7)
        rel = -62.0 * (1 - smooth(0.0, 0.36, t)) + 62.0 * smooth(0.62, 1.0, t) + 8.0 * math.sin(6 * t)
        spin = CAN_ROT_Z + az + math.radians(rel)
        d = Vector((math.sin(az), -math.cos(az), 0.0))         # toward the camera (horizontal)
        rgt = Vector((math.cos(az), math.sin(az), 0.0))        # camera right
        roll = math.radians(24.0 * math.cos(math.pi * t * 0.9) - 4.0)      # screen-plane lean, swings over
        pitch = math.radians(7.0 + 4.0 * math.sin(math.pi * t))           # top toward the camera: lid + pour visible
        R = Matrix.Rotation(-roll, 4, d) @ Matrix.Rotation(pitch, 4, rgt) @ Matrix.Rotation(spin, 4, "Z")
        base = can_center_path(f, s)
        mid = Vector((0, 0, lib.CAN_H / 2))
        # rotate about the can's middle, not its base
        loc = base + mid - (R.to_3x3() @ mid)
        M = Matrix.Translation(loc) @ R
        prev = key_matrix(can, f, M, prev)
        centers[f] = loc + R.to_3x3() @ mid
    lib.set_interp(can, "LINEAR")
    lib.lights_follow(ctx)
    s01.scale_lights(ctx, LIGHT_GAIN)                 # tilted toward the key/top boxes: keep the peach logo from clipping
    for f in range(s, e + 1, 2):                   # light rig turns with the camera
        ctx.rig.rotation_euler = (0, 0, az_of(min(f, e - 1))); ctx.rig.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(ctx.rig, "LINEAR")
    p4_lighting_s6(ctx)

    # ---- camera keys
    for f in range(s, e + 1):
        az, el = az_of(min(f, e - 1)), el_of(min(f, e - 1))
        t = (f - s) / (e - s)
        dist = 0.56 - 0.05 * smooth(0, 1, t)
        c = centers[f]
        cam.location = c + dist * Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
        # frame lead: the can sits a touch right of centre -> clean upper-left space for "WAKE"
        rgt = Vector((math.cos(az), math.sin(az), 0.0))
        aim.location = c - rgt * 0.018 + Vector((0, 0, -0.004 + 0.085 * math.exp(-(f - s) / 11.0)))   # catch the rising can
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    foc = new_empty("CAM_S6_Focus"); child(foc, can); foc.location = (0, 0, lib.CAN_H * 0.55)
    cam.data.dof.focus_object = foc

    # ---- liquid helix (fix item 15: viscous sheet with rims, ligaments, spray, bubbles)
    build_helix_sheet(ctx, s, e, can)
    p4_caustics_s6(ctx, s, e)
    p4_back_s6(ctx)

    # ---- floating ice, citrus, droplets (world space around the hang point, slow drift + turn)
    C0 = Vector((0, 0, Z0 + lib.CAN_H / 2))
    rnd = random.Random(66)
    floaters = []
    # (kind, radius, azimuth deg, dz, scale)
    layout = [
        ("ice", 0.140, 35, -0.105, 1.00), ("ice", 0.165, 150, -0.045, 1.10), ("ice", 0.125, 160, 0.070, 0.90),
        ("ice", 0.205, -15, -0.080, 1.05), ("ice", 0.150, 105, 0.030, 0.95), ("ice", 0.230, 195, 0.000, 1.00),
        ("ice", 0.115, 60, -0.075, 0.85),
        ("orange", 0.150, -60, -0.100, 1.0), ("orange", 0.190, 118, -0.035, 1.0), ("orange", 0.220, 250, -0.070, 0.95),
        ("lemon", 0.150, -135, -0.045, 1.0), ("lemon", 0.170, 172, -0.060, 1.0), ("lemon", 0.160, 100, 0.105, 0.9),
    ]
    for k, (kind, rr, azd, dz, scl) in enumerate(layout):
        a = math.radians(azd)
        p0 = C0 + Vector((rr * math.sin(a), -rr * math.cos(a), dz))
        if kind == "ice":
            sz = (0.026 * scl, 0.024 * scl, 0.022 * scl)
            o = make_ice_cube(f"FX_S6_Ice{k:02d}", sz, seed=k)
        else:
            o = CR.make_citrus_real(f"FX_S6_{kind.title()}{k:02d}", kind, seed=k)
            o.scale = (scl, scl, scl)
        floaters.append((o, p0, kind))
    # the shot-7 cube: drifts in toward the can's flank at the end
    o = make_ice_cube("FX_S6_IceHero", (0.027, 0.025, 0.023), seed=77)
    floaters.append((o, None, "hero"))

    spray_src = []
    for o, p0, kind in floaters:
        ax = random_axis(rnd)
        w = math.radians(rnd.uniform(0.35, 0.9)) * (1 if rnd.random() < 0.5 else -1)
        e0 = Euler((rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28)))
        if kind != "ice" and kind != "hero":
            # slices: present a face to the camera path more often than an edge
            e0 = Euler((math.radians(rnd.uniform(55, 95)), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28)))
            w *= 0.7
        drift = random_axis(rnd) * 0.00006
        if p0 is not None:
            drift += (p0 - C0).normalized() * 0.00010            # still expanding from the boom
        prev = None
        sc_ = o.scale.copy()

        def M_of(f, kind=kind, p0=p0, drift=drift, w=w, ax=ax, e0=e0, sc_=sc_):
            t = f - s
            if kind == "hero":
                tt = (f - s) / (e - s)
                az = az_of(min(f, e - 1))
                rgt = Vector((math.cos(az), math.sin(az), 0.0))
                start = C0 + rgt * 0.30 + Vector((0, 0, 0.06))
                end_ = centers[e] + rgt * 0.105 + Vector((0, 0, 0.030))
                p = start.lerp(end_, smooth(0.45, 1.0, tt) * 0.85 + 0.15 * tt)
            else:
                p = p0 + drift * t
            R = Matrix.Rotation(w * t, 4, ax) @ e0.to_matrix().to_4x4()
            return Matrix.Translation(p) @ R @ Matrix.Diagonal((*sc_, 1.0))
        for f in range(s, e + 1, 3):
            prev = key_matrix(o, f, M_of(f), prev)
        lib.set_interp(o, "LINEAR")
        if kind in ("orange", "lemon"):
            spray_src.append((M_of, (0.031 if kind == "orange" else 0.025) * sc_.x))
    # hero orange wedge (fix item 15): floats beside the can near the focal plane (camera-relative path, like
    # the hero cube), so the real citrus build (peel pores, pith, vesicles, subsurface) reads sharp; own RNG
    WR, WA = 0.027, 58.0
    from fx import helix_sheet as HS
    # pale fresh-juice beads / spray: translucent, round, each with an analytic catch-light (fix item 15)
    juice_mat = HS.mat_spray_drop("MAT_S6_JuiceDrops", tint=(1.0, 0.95, 0.86), absorb=(1.0, 0.78, 0.36),
                                  density=70.0, emit=(1.0, 0.60, 0.20), emit_strength=0.14,
                                  gain=0.035, near=(0.32, 0.52, 0.06))
    wedge = CR.make_wedge_real("FX_S6_WedgeHero", "orange", seed=5, R=WR, alpha_deg=WA, bead_mat=juice_mat)
    # lying like a smile (fruit axis horizontal, straight edge up), first cut face toward the lens, then it
    # tumbles forward about the camera's horizontal axis and shows its pored peel
    w_base = Matrix.Rotation(math.radians(14.0), 4, "Z") @ Matrix.Rotation(math.radians(90.0), 4, "Y")

    def M_wedge(f):
        tt = (f - s) / (e - s)
        az = az_of(min(f, e - 1))
        rgt = Vector((math.cos(az), math.sin(az), 0.0))
        tow = Vector((math.sin(az), -math.cos(az), 0.0))
        p = centers[f] - rgt * (0.118 + 0.016 * tt) + Vector((0, 0, -0.070 + 0.018 * tt)) + tow * 0.012
        R = (Matrix.Rotation(az, 4, "Z") @ Matrix.Rotation(math.radians(-10.0 - 70.0 * tt), 4, "X")
             @ Matrix.Rotation(math.radians(8.0 * math.sin(3.0 * tt)), 4, "Z") @ w_base)
        return Matrix.Translation(p) @ R
    prev = None
    for f in range(s, e + 1, 2):
        prev = key_matrix(wedge, f, M_wedge(f), prev)
    lib.set_interp(wedge, "LINEAR")
    spray_src.append((M_wedge, WR, CR.wedge_emitter(WR, WA), 22))
    # juice spray flung off the slices / wedge (fix item 15)
    jk = random.Random(78)
    CR.juice_spray("FX_S6_JuiceSpray", spray_src, s, e, random.Random(31), mat=juice_mat, fl=(0.95, 1.0),
                   stretch=1.0, max_stretch=1.3,
                   keep=lambda dd: dd["v"].length * (e - dd["t0"]) < 0.045 or jk.random() < 0.4)

    # fine floating droplets (sparkle + scale cues)
    wmat = s01.mat_water_drop("MAT_S6_Drops")
    dm = drop_mesh("FX_S6_Drop_Mesh")
    for k in range(26):
        a = rnd.uniform(0, 2 * math.pi)
        rr = rnd.uniform(0.075, 0.26)
        p0 = C0 + Vector((rr * math.sin(a), -rr * math.cos(a), rnd.uniform(-0.11, 0.11)))
        r = rnd.uniform(0.0014, 0.0034)
        o = bpy.data.objects.new(f"FX_S6_Drop{k:02d}", dm); sc.collection.objects.link(o)
        lib.link(o, wmat)
        v = (p0 - C0).normalized() * rnd.uniform(0.00008, 0.0002)
        for f in (s, e):
            o.location = p0 + v * (f - s); o.scale = (r, r, r * 1.12)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        lib.set_interp(o, "LINEAR")

    # crisp catch-lights for ice/drops (ride with the light rig)
    gl = s01.add_glint_light(ctx, "LGT_S6_Glint", (0.25, -0.30, 0.30), (0, 0, 0.06), energy=2.0, size=0.04)
    child(gl, ctx.rig)                               # rig space == camera-relative space at az = 0
    add_refraction_env(ctx)
