"""MAC ATELIER, shots 4-5: ribbed travertine colonnade with charging peach light slots.

A curved wall of tall honed-travertine fins wraps the floor 2.3 m behind the can. Slim vertical
peach light slots sit recessed in wider bays between the fins (one fin is left out per slot, so
each slot is centred in its bay). During the charge (shot 4) the slots brighten with the cone
streak, the outer pair leading by 2 frames so the charge converges on the can. On the boom
(s05.BOOM = 361) the slots flash centre-out, and a band of light runs up every slot from the floor.
The band rides the shot's own speed-ramp clock (s05.make_tau): it races up in real time, hangs in
the slow motion, then climbs ahead of the can during the crane-up. Then the set settles.

Light hygiene: one raking wash (receiver-linked to this set only, glossy-invisible) lights the
travertine. The slots are emission-only, seen by camera / glossy / transmission rays but never
sampled as lights (emission_sampling NONE, no diffuse / shadow visibility), so they add no noise
and do not touch the can rig. The floor is left exactly as the shot set it (its reflection of the
fins and slots is half the design).

World-fixed layout, phi measured from +Y toward +X: point(r, phi) = (r sin phi, r cos phi).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import lib
from shots import s05

SHOTS = [4, 5]
ID = "bg_ribbed_light_slots"
PFX = f"SET_BG_{ID}_"

BOOM = s05.BOOM                          # 361
R_WALL, R_FIN, R_SLOT = 2.30, 2.25, 2.29
WALL_H = 7.5                             # the f479 crane-up reaches z 6.2 m on the wall
PHI_WALL = 75.0
FIN_STEP, FIN_PHI0 = 6.0, -72.0          # fins every 6 deg on R 2.25, phi -72..+72
FIN_T, FIN_R = 0.075, 0.10               # tangential x radial (m); the front is rounded (fluted)
SLOT_W, SLOT_Z0, SLOT_Z1 = 0.045, 0.02, 7.42
# Per-shot slot bearings (a slot replaces one fin, so they sit on the 4.5 deg grid). Shot 5's camera
# arc sweeps the can's wall projection from phi +16 to -16 deg: its slots stay outside +/-22.
SLOTS = {4: [-30.0, -6.0, 18.0, 42.0], 5: [-48.0, -24.0, 24.0, 48.0]}
SLOT_COLOR = (1.0, 0.70, 0.50)
# Display gain per shot (sized to the measured defocus; shot 4's push blurs the slots ~4x)
GAIN = {4: [(300, 0.66), (330, 0.68), (345, 0.72), (359, 0.80)],
        5: [(360, 0.66), (479, 0.66)]}
WASH_E = 27.0


def point(r, phi_deg, z=0.0):
    p = math.radians(phi_deg)
    return Vector((r * math.sin(p), r * math.cos(p), z))


# ---------------------------------------------------------------- small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _math(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def _value(N, name, keys, interp=None):
    v = N.new("ShaderNodeValue"); v.name = v.label = name
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    return v


def _set_interp(nt, node_name, interp, frames=None):
    """Interpolation for the keys of one Value node (all keys, or only those at `frames`)."""
    ad = nt.animation_data
    if not ad or not ad.action:
        return
    for fc in lib._fcurves(ad.action):
        if f'nodes["{node_name}"]' in fc.data_path:
            for kp in fc.keyframe_points:
                if frames is None or int(round(kp.co.x)) in frames:
                    kp.interpolation = interp


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        try:
            m.emission_sampling = "NONE"
        except (AttributeError, TypeError):
            m.cycles.emission_sampling = "NONE"


def _area(coll, name, loc, target, size, size_y, energy, color, receivers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


# ---------------------------------------------------------------- materials
def mat_travertine(name, base):
    """Honed travertine: horizontal strata (period 0.11 m, noise-wobbled), low sheen, plus a
    height ramp of self-lift so the upper wall stays at field value in the crane-up frames."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.40
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    z = sep.outputs["Z"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ph = _math(N, L, "MULTIPLY_ADD", z, 2 * math.pi / 0.11, _math(N, L, "MULTIPLY", nz.outputs["Fac"], 7.0))
    cs = _math(N, L, "COSINE", ph)
    # bedding veins: noise stretched along the strata (long in x/y, thin in z), so the banding reads
    # as stone, not as a tile grid against the fin rhythm
    mpv = N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (0.6, 0.6, 9.0)
    L(tc.outputs["Object"], mpv.inputs["Vector"])
    nzv = N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 1.6; nzv.inputs["Detail"].default_value = 3.0
    L(mpv.outputs["Vector"], nzv.inputs["Vector"])
    cs = _math(N, L, "MULTIPLY_ADD", nzv.outputs["Fac"], 3.0, _math(N, L, "MULTIPLY", cs, 0.35))
    cs = _math(N, L, "SUBTRACT", cs, 1.5)
    # fine pitting / cloudiness so big faces are not flat CG grey
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 9.0; nz2.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz2.inputs["Vector"])
    cl = _math(N, L, "MULTIPLY_ADD", nz2.outputs["Fac"], 0.08, 0.96)     # 0.96..1.04
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.95; mr.inputs["To Max"].default_value = 1.03
    L(cs, mr.inputs["Value"])
    k = _math(N, L, "MULTIPLY", mr.outputs["Result"], cl)
    base_rgb = N.new("ShaderNodeRGB"); base_rgb.outputs[0].default_value = (*base, 1.0)
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    L(base_rgb.outputs[0], mix.inputs["A"])
    cmb = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L(k, cmb.inputs[i])
    L(cmb.outputs[0], mix.inputs["B"])
    L(mix.outputs["Result"], b.inputs["Base Color"])
    lift = N.new("ShaderNodeMapRange"); lift.clamp = True
    lift.inputs["From Min"].default_value = 1.5; lift.inputs["From Max"].default_value = 6.0
    lift.inputs["To Min"].default_value = 0.10; lift.inputs["To Max"].default_value = 0.30
    L(z, lift.inputs["Value"])
    L(mix.outputs["Result"], b.inputs["Emission Color"])
    L(lift.outputs["Result"], b.inputs["Emission Strength"])
    return m


def mat_slot(name, s_keys, gain_keys, pulse_z_keys, pulse_gain_keys, const_frames):
    """Emission-only light slot. Strength = G * (S * (1 - 0.35 z/7.4) + Pg * exp(-((z - Pz)/0.35)^2)),
    z = Object Z (every slot has its origin at its base, so Object Z = height)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    z = sep.outputs["Z"]
    S = _value(N, "S", s_keys)
    G = _value(N, "G", gain_keys)
    Pz = _value(N, "PulseZ", pulse_z_keys)
    Pg = _value(N, "PulseGain", pulse_gain_keys)
    fall = _math(N, L, "MULTIPLY_ADD", z, -0.35 / 7.4, 1.0)
    steady = _math(N, L, "MULTIPLY", S.outputs[0], fall)
    d = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", z, Pz.outputs[0]), 0.35)
    band = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", d, d), -1.0))
    tot = _math(N, L, "MULTIPLY_ADD", band, Pg.outputs[0], steady)
    # soft ends so the slot reads as a recessed LED channel, not a cut quad
    u = sep.outputs["X"]
    edge = N.new("ShaderNodeMapRange"); edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value = SLOT_W * 0.5; edge.inputs["From Max"].default_value = SLOT_W * 0.18
    L(_math(N, L, "ABSOLUTE", u), edge.inputs["Value"])
    core = _math(N, L, "MULTIPLY_ADD", edge.outputs["Result"], 0.55, 0.45)    # 0.45 at the lip, 1 in the core
    tot = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", tot, core), G.outputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*SLOT_COLOR, 1.0)
    L(tot, em.inputs["Strength"])
    L(em.outputs[0], N["Material Output"].inputs["Surface"])
    _set_interp(nt, "S", "BEZIER")
    _set_interp(nt, "S", "CONSTANT", const_frames)
    _set_interp(nt, "G", "LINEAR")
    _set_interp(nt, "PulseZ", "LINEAR")
    _set_interp(nt, "PulseGain", "LINEAR")
    return m


# ---------------------------------------------------------------- geometry
def _wall_mesh(name):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs = 96
    lo, hi = [], []
    for i in range(segs + 1):
        phi = -PHI_WALL + 2 * PHI_WALL * i / segs
        lo.append(bm.verts.new(point(R_WALL, phi, 0.0)))
        hi.append(bm.verts.new(point(R_WALL, phi, WALL_H)))
    for i in range(segs):
        bm.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    f0 = bm.faces[0]
    c = f0.calc_center_median()
    if f0.normal.dot(-Vector((c.x, c.y, 0.0))) < 0:         # normals toward the origin
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return me


def _fins_mesh(name, slots):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = int(round((-2 * FIN_PHI0) / FIN_STEP))
    for k in range(n + 1):
        phi = FIN_PHI0 + FIN_STEP * k
        if any(abs(phi - s) < 2.3 for s in slots):
            continue
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        tmp.normal_update()
        bmesh.ops.scale(tmp, verts=tmp.verts, vec=(FIN_T, FIN_R, WALL_H))
        # caps are never seen (floor / above 6.2 m): drop them so smooth shading stays clean
        bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if abs(f.normal.z) > 0.5], context="FACES_ONLY")
        front = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0
                 and e.verts[0].co.y < 0]                      # local -Y = the face toward the can
        bmesh.ops.bevel(tmp, geom=front, offset=0.030, segments=4, affect="EDGES", profile=0.5)
        back = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0 and e.verts[0].co.y > 0.04]
        bmesh.ops.bevel(tmp, geom=back, offset=0.006, segments=1, affect="EDGES", profile=0.5)
        M = Matrix.Translation(point(R_FIN, phi, WALL_H / 2)) @ Matrix.Rotation(-math.radians(phi), 4, "Z")
        bmesh.ops.transform(tmp, matrix=M, verts=tmp.verts)
        tme = bpy.data.meshes.new("tmp"); tmp.to_mesh(tme); tmp.free()
        bm.from_mesh(tme); bpy.data.meshes.remove(tme)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    return me


def _slot_mesh(name):
    """Quad in local XZ (x across, z up), origin at its base, facing local -Y."""
    me = bpy.data.meshes.new(name)
    h = SLOT_Z1 - SLOT_Z0
    w = SLOT_W / 2
    me.from_pydata([(-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    me.update()
    return me


# ---------------------------------------------------------------- animation
def _slot_keys(outer):
    """S keys. Outer slots lead the charge by 2 frames (converging) and flash 1 frame later (centre-out)."""
    lead = 2 if outer else 0
    flash = BOOM + (1 if outer else 0)
    keys = [(300, 1.0), (330 - lead, 1.0), (358 - lead, 1.6), (360 - lead, 1.8)]
    if outer:
        keys.append((BOOM, 1.8))
    keys += [(flash, 2.6), (BOOM + 3 + (1 if outer else 0), 1.2), (380, 0.95), (479, 0.95)]
    const = {flash - 1}
    return keys, const


def _pulse_keys():
    """The pulse rides the shot's speed-ramp clock: it races up in real time (f361-367), hangs in the
    0.1x slow motion (f378-450) high on the slots, and climbs on ahead of the can in the 1.6x ramp."""
    s, e, _ = lib.SHOT_TABLE[5]
    tau = s05.make_tau(s, e)
    t0 = tau[BOOM]
    zk = [(BOOM - 1, 0.0), (BOOM, 0.0)]
    gk = [(BOOM - 1, 0.0), (BOOM, 1.4)]
    for f in range(BOOM + 1, e):
        t = tau[f] - t0
        if t < 5.0:
            z = 0.20 * t                              # real time: the band leaps off the floor
        elif t < 20.0:
            z = 1.0 + 0.035 * (t - 5.0)               # 0.1x: it hangs, glowing, high on the slots
        else:
            z = 1.525 + 0.12 * (t - 20.0)             # 1.6x: it runs on up, ahead of the can
        zk.append((f, z))
        gk.append((f, 0.22 + 1.18 * math.exp(-t / 3.0)))
    return zk, gk


# ---------------------------------------------------------------- apply
def apply(ctx, shot):
    sc = ctx.sc
    f_keep = sc.frame_current
    coll = _coll("BG2")
    slots = SLOTS[shot]

    wall = _obj(coll, PFX + "Wall", _wall_mesh(PFX + "Wall"))
    lib.link(wall, mat_travertine("MAT_BG2_Travertine", (0.62, 0.47, 0.37)))
    fins = _obj(coll, PFX + "Fins", _fins_mesh(PFX + "Fins", slots))
    lib.link(fins, mat_travertine("MAT_BG2_Fin", (0.66, 0.51, 0.40)))

    zk, gk = _pulse_keys()
    inner_s, inner_c = _slot_keys(False)
    outer_s, outer_c = _slot_keys(True)
    m_in = mat_slot("MAT_BG2_Slot", inner_s, GAIN[shot], zk, gk, inner_c)
    m_out = mat_slot("MAT_BG2_SlotOuter", outer_s, GAIN[shot], zk, gk, outer_c)
    order = sorted(slots, key=abs)
    sme = _slot_mesh(PFX + "Slot")
    for i, phi in enumerate(slots):
        o = _obj(coll, PFX + f"Slot_{i}", sme.copy())
        o.location = point(R_SLOT, phi, SLOT_Z0)
        o.rotation_euler = (0.0, 0.0, -math.radians(phi))     # local -Y faces the origin
        lib.link(o, m_out if phi in order[2:] else m_in)
        n = o.matrix_world.to_3x3() @ Vector((0, -1, 0))
        assert n.dot(-o.location.normalized()) > 0
        _emitter_vis(o)

    wash = _area(coll, "LGT_BG2_Wash", (-1.6, 0.4, 2.6), (0.3, 2.2, 0.9), 2.4, 0.8, WASH_E,
                 (1.0, 0.91, 0.82), receivers=coll, glossy=False)
    wash.name = PFX + "Wash"
    wash.visible_transmission = False
    ld = wash.data
    for f, e_ in [(300, WASH_E), (BOOM - 1, WASH_E), (BOOM, WASH_E * 45 / 27), (BOOM + 3, WASH_E)]:
        ld.energy = e_; ld.keyframe_insert("energy", frame=f)
    if ld.animation_data and ld.animation_data.action:
        for fc in lib._fcurves(ld.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == BOOM - 1:
                    kp.interpolation = "CONSTANT"
    sc.frame_set(f_keep)
