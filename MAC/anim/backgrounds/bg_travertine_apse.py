"""MAC ATELIER, shots 10-11: a travertine apse with a rising halo arc that ignites on the landing.

World-fixed set (shot 11 turns the can and podium, never the set):
  - SET_BG_bg_travertine_apse_Apse : a 180 deg revolved profile about the vertical axis through
        (0, 0.10): a 1 cm floor lip (r 1.14 -> 1.15 at z 0.0005, just above SET_Floor), a wide cove
        quarter-arc (centre r 1.15 / z 0.30, radius 0.30) up to r 1.45, then a vertical wall to z 1.2. So the
        glossy floor runs into the stone through one continuous warm curve: no horizon line.
        Solidify 0.06 behind the surface. No booleans. Honed travertine in the approved rosy taupe:
        fine strata (0.12 m) plus strong broad bedding (0.33 m) that survives the defocus, a small
        cream / umber drift and stretched pores. A cove fill term (emission, Z < 0.28) keeps the wall
        foot from reading as a dark baseboard crease.
  - SET_BG_bg_travertine_apse_HaloArc : a 4 cm emissive band inlaid 3 mm proud of the apse,
        the upper half of an upright elliptical annulus (horizontal radii 0.32/0.36, vertical
        0.50/0.54) centred on the wall at (u 0, z 0), where u = arc length along the wall. The tall
        portal suits the can and its crown is cropped by the pushed-in framing (never tangent). Its legs follow the cove down to the floor, so the halo rises
        out of the floor and arches over the can, open at the bottom (it never crosses the can's
        silhouette in shot 10). Emission-only, seen by camera / glossy / transmission rays (floor,
        wet film and chrome carry it), never sampled and never seen by diffuse rays: no noise.
        The light it throws on the stone is a shader spill term in the travertine (zero noise).
  - SET_BG_bg_travertine_apse_Wash : one AREA light raking the apse from camera-left, receiver-linked
        to the BG6 collection, invisible to camera and glossy rays. The approved can rig, podium,
        floor, peach sweep, ripple kick and shot 11's strip card are untouched.

Timing (read from s10): the halo glows dimly while the can falls through it; on the landing thud
(s10.IMPACT_F = 1233) the light races up both legs (IMPACT-1 -> IMPACT+9; the visible run up to the frame top
takes ~6 frames) and holds at Glow 1.0 (no swell: the landing peak stays under the can body), then eases to
0.62 by f1409. Shot 11 opens on the same 0.62 (no pop at the cut) with the lower legs (s < 0.6) held at x0.6
while the right leg runs beside the can's edge (LegCap, freed by f1470), rises to 0.75 and ends at 0.72, so
the halo is still clearly lit at the end of the turntable (Glow x HALO_STRENGTH there 0.29 vs 0.40 at landing).

Stone (round 2): fine strata weight cut to 0.15, bed veins less stretched (Z x5) and broad bedding with a
stronger, detailed phase wobble (x4.0, Detail 2) so the beds wander in thickness, plus a large
non-horizontal mottle (+-6 %): honed travertine, not panelling / blinds.

Value budget (light look): wall ~sRGB (125-130, 97-102, 83-88), G/R ~0.78 like the old rosy taupe world;
halo peak at the landing measured 190 R (s10_f1240/1241), below the pearl can body (~225).
Cost: ~2.5 s/frame at 480x270 8 spp (bg off ~1.7 s).
"""
import math

import bpy
from mathutils import Vector

import lib
from shots import s10

SHOTS = [10, 11]
ID = "bg_travertine_apse"
PFX = f"SET_BG_{ID}_"

IMPACT = s10.IMPACT_F                    # 1233, landing thud
AXIS_Y = 0.10                            # revolve axis (0, AXIS_Y)
R_LIP0, R_WALL = 1.14, 1.45               # lip trimmed to 1 cm: the glossy floor (and its reflection) runs to the cove
COVE_Z, COVE_R = 0.30, 0.30              # widened from 0.20: no soft horizon at the wall foot
LIP_Z = 0.0005
WALL_TOP = 1.2
R_COVE0 = R_WALL - COVE_R
SOLID_T = 0.06
PROUD = 0.003                            # halo band sits 3 mm in front of the stone
# upright elliptical portal (AD fix): horizontal radii 0.34/0.38 (>= 0.18 m clear of the can's |x| <= 0.16
# projection), vertical radii 0.50/0.54 so the crown is decisively cropped by the pushed-in framing
HALO_RX0, HALO_RX1, HALO_RZ0, HALO_RZ1 = 0.32, 0.36, 0.50, 0.54
HALO_RXC, HALO_RZC = 0.34, 0.52
HALO_COLOR = (1.0, 0.68, 0.48)           # tied to the MAC peach, not neon
HALO_STRENGTH = 0.40                     # on top of HALO_BASE (frosted inlay); landing peak <= ~190 sRGB (well below the can body)
HALO_IDLE = 0.08                         # dim glow before the thud (spec 0.22: too close to lit once on HALO_BASE)
HALO_BASE = (0.21, 0.155, 0.125)         # the unlit frosted-glass inlay: a touch lighter / pearlier than the stone
TRAV_BASE = (0.47, 0.325, 0.265)         # rosy taupe (old world G/R ~0.76 sRGB), not khaki: calibrated on renders
STRATA_PERIOD = 0.12
BROAD_PERIOD = 0.33
VOID_SCALE, VOID_T = 25.0, 0.245         # Voronoi F1 pores: P(F1 < 0.245) ~ 6 %
VOID_DARK, VOID_ROUGH = 0.88, 0.6
LEG_END = 0.8
LIFT = 0.04                              # limewash glow: Base * LIFT (emission)
SPILL_RGB = (1.0, 0.70, 0.52)
SPILL_K, SPILL_W = 0.07, 0.05            # halo spill on the stone: K * Glow * exp(-(d/W)^2)
WASH_LOC, WASH_AIM = (-0.9, 0.35, 1.1), (0.2, 1.5, 0.10)
WASH_SIZE = (1.6, 0.5)
WASH_E = 3.0                             # spec start 8.5 W measured +0.09..0.11 R (albedo 0.56) -> rescaled
WASH_RGB = (1.0, 0.89, 0.84)
COVE_K, COVE_H = 0.15, 0.28               # cove fill: Base * COVE_K * (1 - smoothstep(0, COVE_H, Z)), no dark crease at the wall foot

# Halo keys per shot: Reveal (0 = only the dim idle glow, 1.1 = fully lit) and Glow (overall gain)
KEYS = {
    10: dict(reveal=[(IMPACT - 1, 0.0), (IMPACT + 9, 1.10)], reveal_interp="LINEAR",
             # small swell on the thud, settle, then ease down to the level shot 11 opens on (no pop at the cut)
             glow=[(IMPACT + 6, 1.0), (IMPACT + 8, 1.0), (IMPACT + 19, 1.0), (1340, 0.95), (1409, 0.62)],
             glow_interp="BEZIER"),
    11: dict(reveal=[(1410, 1.10)], reveal_interp="CONSTANT",
             # legs pass behind the can's top corners at the start / end of the orbit: held lower there
             glow=[(1410, 0.62), (1470, 0.75), (1560, 0.75), (1589, 0.72)], glow_interp="BEZIER",
             # the right leg sits beside the can's edge at the cut: legs (s < 0.6) held at x0.6, freed by f1470
             legcap=[(1410, 0.60), (1440, 0.60), (1470, 1.0)]),
}


# ---------------------------------------------------------------- small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _math(N, L, op, a, b=None, c=None, clamp=False):
    n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def _vm(N, L, op, a, b=None, scale=None):
    n = N.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list, Vector)):
            n.inputs[i].default_value = tuple(v)
        else:
            L(v, n.inputs[i])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            L(scale, n.inputs["Scale"])
    return n.outputs[0]


def _no_light_sampling(m):
    try:
        m.emission_sampling = "NONE"
    except (AttributeError, TypeError):
        m.cycles.emission_sampling = "NONE"


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


def _area(coll, name, loc, target, size, size_y, energy, color, receivers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy; o.visible_transmission = False
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


def _value_node(nt, name, keys, interp):
    """Animated Value node (Reveal / Glow); keyframes on its output default_value."""
    v = nt.nodes.new("ShaderNodeValue"); v.name = v.label = name
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    ad = nt.animation_data
    if ad and ad.action:
        for fc in lib._fcurves(ad.action):
            if f'nodes["{name}"]' in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
    return v.outputs[0]


# ---------------------------------------------------------------- profile / geometry
def _profile():
    """(r, z) points of the apse profile, floor lip -> cove -> wall."""
    pts = [(R_LIP0, LIP_Z), (R_COVE0, LIP_Z)]
    for k in range(1, 11):
        t = math.radians(-90.0 + 90.0 * k / 10)
        pts.append((R_COVE0 + COVE_R * math.cos(t), COVE_Z + COVE_R * math.sin(t)))
    pts.append((R_WALL, WALL_TOP))
    return pts


def _surface_r(z):
    """Radius of the apse surface at height z (cove below COVE_Z, vertical wall above)."""
    if z >= COVE_Z:
        return R_WALL
    dz = min(COVE_R, COVE_Z - max(z, 0.0))
    return R_COVE0 + math.sqrt(max(COVE_R * COVE_R - dz * dz, 0.0))


def _apse_mesh(name):
    prof = _profile()
    phis = [math.radians(-90.0 + 180.0 * i / 72) for i in range(73)]
    verts = []
    for ph in phis:
        for r, z in prof:
            verts.append((r * math.sin(ph), AXIS_Y + r * math.cos(ph), z))
    n = len(prof)
    faces = []
    for i in range(len(phis) - 1):
        for j in range(n - 1):
            a = i * n + j
            faces.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    # normals toward the room (the can): check one wall face and flip all if needed
    me.calc_loop_triangles()
    p = me.polygons[(len(phis) // 2) * (n - 1) + (n - 2)]       # behind the can, on the vertical wall
    c = p.center
    to_axis = Vector((0.0, AXIS_Y, c.z)) - c
    if p.normal.dot(to_axis) < 0:
        me.flip_normals()
    me.shade_smooth()
    return me


def _halo_mesh(name):
    """Upper half of an annulus mapped onto the apse surface (3 mm proud). UV.x = s (0 at the floor
    ends of the legs, 1 at the crown), UV.y = v (0 inner edge, 1 outer edge)."""
    angs = [180.0 * i / 64 for i in range(65)]
    verts, uvs = [], []
    for a in angs:
        ar = math.radians(a)
        s = 1.0 - abs(a - 90.0) / 90.0
        for v, rx, rz in ((0.0, HALO_RX0, HALO_RZ0), (1.0, HALO_RX1, HALO_RZ1)):
            u, z = rx * math.cos(ar), rz * math.sin(ar)
            R = _surface_r(z) - PROUD
            ph = u / (R_WALL - PROUD)                            # bearing from the arc length on the wall
            verts.append((R * math.sin(ph), AXIS_Y + R * math.cos(ph), max(z, LIP_Z + 0.0008)))
            uvs.append((s, v))
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(angs) - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    p = me.polygons[len(faces) // 2]
    if p.normal.dot(Vector((0.0, AXIS_Y, p.center.z)) - p.center) < 0:
        me.flip_normals()
    return me


# ---------------------------------------------------------------- materials
def mat_travertine(name, keys):
    """Honed travertine: horizontal strata (period 0.09 m, noise-wobbled), low sheen, a limewash
    lift (Base * LIFT) and the halo's spill as shader emission."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.60
    b.inputs["Specular IOR Level"].default_value = 0.40
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    X, Y, Z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ph = _math(N, L, "MULTIPLY_ADD", Z, 2 * math.pi / STRATA_PERIOD, _math(N, L, "MULTIPLY", nz.outputs["Fac"], 1.5))
    cs = _math(N, L, "COSINE", ph)
    # bedding: the even strata are broken up by long, thin bed veins (noise stretched along the
    # beds) so the banding reads as stone, not as a regular stripe / wood panelling
    mpv = N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (0.5, 0.5, 5.0)
    L(tc.outputs["Object"], mpv.inputs["Vector"])
    nzv = N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 1.4; nzv.inputs["Detail"].default_value = 2.0
    L(mpv.outputs["Vector"], nzv.inputs["Vector"])
    cs = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzv.outputs["Fac"], 0.5), 3.2, _math(N, L, "MULTIPLY", cs, 0.15))
    # broad bedding (~0.33 m): low-frequency tone bands that survive the background defocus
    nzb = N.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 1.6; nzb.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nzb.inputs["Vector"])
    cb = _math(N, L, "COSINE", _math(N, L, "MULTIPLY_ADD", Z, 2 * math.pi / BROAD_PERIOD, _math(N, L, "MULTIPLY", nzb.outputs["Fac"], 4.0)))
    cs = _math(N, L, "MULTIPLY_ADD", cb, 1.3, cs)
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.78; mr.inputs["To Max"].default_value = 1.15
    mr.clamp = True
    L(cs, mr.inputs["Value"])
    # (the fine scale-7 cloudiness was dropped: it never survives the background defocus and cost ~0.2 s/frame)
    cl = 1.0
    # travertine voids: horizontally stretched pores (Voronoi F1, ~6 % coverage): darker, glossier
    mpo = N.new("ShaderNodeMapping"); mpo.inputs["Scale"].default_value = (0.25, 0.25, 1.0)
    L(tc.outputs["Object"], mpo.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "F1"; vor.inputs["Scale"].default_value = VOID_SCALE
    L(mpo.outputs["Vector"], vor.inputs["Vector"])
    vm = N.new("ShaderNodeMapRange"); vm.interpolation_type = "SMOOTHSTEP"
    vm.inputs["From Min"].default_value = VOID_T - 0.05; vm.inputs["From Max"].default_value = VOID_T + 0.03
    vm.inputs["To Min"].default_value = 1.0; vm.inputs["To Max"].default_value = 0.0
    L(vor.outputs["Distance"], vm.inputs["Value"])
    void = vm.outputs["Result"]
    # large non-horizontal mottle (+-4 % value): cloudy honed-stone patches that cut across the beds
    nzm = N.new("ShaderNodeTexNoise"); nzm.inputs["Scale"].default_value = 0.9; nzm.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nzm.inputs["Vector"])
    mot = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzm.outputs["Fac"], 0.5), 0.24, 1.0)
    k = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", mr.outputs["Result"], mot),
              _math(N, L, "MULTIPLY_ADD", void, VOID_DARK - 1.0, 1.0))
    # large cream / umber drift (+-5 % on G and B) so the stone is not one flat colour
    nzc = N.new("ShaderNodeTexNoise"); nzc.inputs["Scale"].default_value = 1.2; nzc.inputs["Detail"].default_value = 0.0
    L(tc.outputs["Object"], nzc.inputs["Vector"])
    dr = _math(N, L, "MULTIPLY", _math(N, L, "SUBTRACT", nzc.outputs["Fac"], 0.5), 0.18, clamp=False)
    tint = N.new("ShaderNodeCombineXYZ"); tint.inputs[0].default_value = 1.0
    L(_math(N, L, "ADD", dr, 1.0), tint.inputs[1]); L(_math(N, L, "ADD", _math(N, L, "MULTIPLY", dr, 1.2), 1.0), tint.inputs[2])
    base = _vm(N, L, "SCALE", _vm(N, L, "MULTIPLY", TRAV_BASE, tint.outputs[0]), scale=k)
    L(base, b.inputs["Base Color"])
    L(_math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY_ADD", void, VOID_ROUGH - 1.0, 1.0), 0.60), b.inputs["Roughness"])
    # halo spill: u = R * atan2(X, Y - AXIS_Y), d = |sqrt(u^2 + Z^2) - 0.40|
    u = _math(N, L, "MULTIPLY", _math(N, L, "ARCTAN2", X, _math(N, L, "SUBTRACT", Y, AXIS_Y)), R_WALL)
    # elliptical ring: e = normalised radius, rho = plain radius; distance to the band ~ rho * |1 - 1/e|
    un = _math(N, L, "DIVIDE", u, HALO_RXC); zn = _math(N, L, "DIVIDE", Z, HALO_RZC)
    e = _math(N, L, "MAXIMUM", _math(N, L, "SQRT", _math(N, L, "ADD", _math(N, L, "MULTIPLY", un, un), _math(N, L, "MULTIPLY", zn, zn))), 0.02)
    rho = _math(N, L, "SQRT", _math(N, L, "ADD", _math(N, L, "MULTIPLY", u, u), _math(N, L, "MULTIPLY", Z, Z)))
    dd = _math(N, L, "MULTIPLY", rho, _math(N, L, "ABSOLUTE", _math(N, L, "SUBTRACT", 1.0, _math(N, L, "DIVIDE", 1.0, e))))
    d = _math(N, L, "DIVIDE", dd, SPILL_W)
    fall = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", d, d), -1.0))
    up = _math(N, L, "GREATER_THAN", Z, -0.01)                    # upper half only (the arc is open below)
    glow = _value_node(nt, "Glow", keys["glow"], keys["glow_interp"])
    sp = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", fall, up), _math(N, L, "MULTIPLY", glow, SPILL_K))
    cove = N.new("ShaderNodeMapRange"); cove.interpolation_type = "SMOOTHSTEP"
    cove.inputs["From Min"].default_value = 0.0; cove.inputs["From Max"].default_value = COVE_H
    cove.inputs["To Min"].default_value = LIFT + COVE_K; cove.inputs["To Max"].default_value = LIFT
    L(Z, cove.inputs["Value"])
    em = _vm(N, L, "ADD", _vm(N, L, "SCALE", base, scale=cove.outputs["Result"]), _vm(N, L, "SCALE", SPILL_RGB, scale=sp))
    L(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_halo(name, keys):
    """Emission-only halo band: lit = 1 - smoothstep(Reveal - 0.10, Reveal, s);
    strength = Glow * (IDLE + (1 - IDLE) lit) * (1 - (2v - 1)^2) * HALO_STRENGTH, emitted on top of
    HALO_BASE (the unlit frosted inlay), so the band never reads darker than the stone around it."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs["UV"], sep.inputs[0])
    s, v = sep.outputs["X"], sep.outputs["Y"]
    rev = _value_node(nt, "Reveal", keys["reveal"], keys["reveal_interp"])
    glow = _value_node(nt, "Glow", keys["glow"], keys["glow_interp"])
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    L(s, mr.inputs["Value"])
    L(_math(N, L, "SUBTRACT", rev, 0.10), mr.inputs["From Min"]); L(rev, mr.inputs["From Max"])
    lit = _math(N, L, "SUBTRACT", 1.0, mr.outputs["Result"])
    w = _math(N, L, "SUBTRACT", _math(N, L, "MULTIPLY", v, 2.0), 1.0)
    prof = _math(N, L, "SUBTRACT", 1.0, _math(N, L, "MULTIPLY", w, w), clamp=True)
    st = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", glow, _math(N, L, "MULTIPLY_ADD", lit, 1.0 - HALO_IDLE, HALO_IDLE)),
               _math(N, L, "MULTIPLY", prof, HALO_STRENGTH))
    # legs dissolve toward the floor (x0.8 at s = 0) into their own floor reflections
    leg = _math(N, L, "MULTIPLY_ADD", _math(N, L, "DIVIDE", s, 0.30, clamp=True), 1.0 - LEG_END, LEG_END)
    if "legcap" in keys:
        # shot 11 only: the lower legs (s < 0.6) are held down while one runs beside the can's edge
        cap = _value_node(nt, "LegCap", keys["legcap"], "BEZIER")
        sm = N.new("ShaderNodeMapRange"); sm.interpolation_type = "SMOOTHSTEP"
        sm.inputs["From Min"].default_value = 0.45; sm.inputs["From Max"].default_value = 0.65
        L(s, sm.inputs["Value"])
        L(cap, sm.inputs["To Min"]); sm.inputs["To Max"].default_value = 1.0
        st = _math(N, L, "MULTIPLY", st, sm.outputs["Result"])    # glow only: the frosted inlay keeps its value
    col = _vm(N, L, "SCALE", _vm(N, L, "ADD", HALO_BASE, _vm(N, L, "SCALE", HALO_COLOR, scale=st)), scale=leg)
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    L(col, em.inputs["Color"])
    L(em.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------- apply
def apply(ctx, shot):
    sc = ctx.sc
    f_keep = sc.frame_current
    keys = KEYS[shot]
    coll = _coll("BG6")

    apse = _obj(coll, PFX + "Apse", _apse_mesh(PFX + "Apse"))
    sol = apse.modifiers.new("solidify", "SOLIDIFY")
    sol.thickness = SOLID_T; sol.offset = -1.0; sol.use_even_offset = True
    lib.link(apse, mat_travertine("MAT_BG_Apse_Travertine", keys))

    halo = _obj(coll, PFX + "HaloArc", _halo_mesh(PFX + "HaloArc"))
    lib.link(halo, mat_halo("MAT_BG_Apse_Halo", keys))
    _emitter_vis(halo)

    wash = _area(coll, PFX + "Wash", WASH_LOC, WASH_AIM, WASH_SIZE[0], WASH_SIZE[1], WASH_E,
                 WASH_RGB, receivers=coll, glossy=False)
    sc.frame_set(f_keep)
