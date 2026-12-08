"""Shot 5 (f360-480, 0:12-0:16) "SONIC BOOM launch".

f360   one frame of held breath: the charged cone lines are white-hot, the can sits on the floor.
f361   BOOM: white flash, the can blasts upward; a Prandtl-Glauert vapour cone forms around it
       (the same cone shape as the label graphic, opening downward), refractive shockwave rings
       burst out along the floor and around the can, a vapour skirt rolls out over the glossy floor,
       the condensation beads and the floor run-off explode outward.
f361-363  3-frame camera impact shake (exactly at the boom).
Speed ramp (one shared clock `tau` drives every element):
       real time f361-367 -> eases into ~0.1x slow motion (f378-450) with the can hanging in its
       vapour cone, droplets drifting -> ramps back to 1.6x (f450-472) and the can rockets out of the top of
       frame (~f472), leaving the cone / rings / mist behind -> cut to shot 6 (can in the air).
Camera: 35 mm, low and wide, cranes up and tilts to follow the can, then lets it go.
"""
import math
import random

import bmesh
import bpy
from mathutils import Vector

import lib
from shots import s01, s04

SHOT = dict(id=5)

BOOM = 361
CAN_ROT_Z = -0.14


# ---------------------------------------------------------------- the shared speed-ramp clock
def speed(f):
    """Playback speed (sim frames per real frame) at global frame f."""
    def ramp(a, b, x0, x1, x):
        t = min(1.0, max(0.0, (x - x0) / (x1 - x0)))
        t = t * t * (3 - 2 * t)
        return a + (b - a) * t
    if f < BOOM:
        return 0.0
    if f < 367:
        return 1.0
    if f < 378:
        return ramp(1.0, 0.10, 367, 378, f)
    if f < 450:
        return 0.10
    if f < 472:
        return ramp(0.10, 1.6, 450, 472, f)
    return 1.6


def make_tau(s, e):
    tau = {}
    acc = 0.0
    for f in range(s, e + 2):
        tau[f] = acc
        acc += 0.5 * (speed(f) + speed(f + 1))
    return tau


def can_height(t):
    """Launch: violent initial kick, then steady thrust (metres, t = sim frames after the boom)."""
    if t <= 0:
        return 0.0
    return 0.022 * t / (1.0 + 0.09 * t) + 0.0045 * t + 0.00022 * t * t


# ---------------------------------------------------------------- materials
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


def mat_pg_cone(name, apex_z, half_angle_deg, keys_density, keys_w, keys_open):
    """Prandtl-Glauert vapour cone as an analytic volume in the object's space (origin = can base,
    +Z = flight direction). A thin conical sheet of condensation hanging from `apex_z`,
    sharp at the leading (upper) edge, ragged and fading toward the trailing edge.
    keys_*: [(frame, value)] for density, noise evolution (w) and opening (sheet length scale)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    r = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", sep.outputs["X"], sep.outputs["X"],
                                   _math(N, L, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    zp = _math(N, L, "SUBTRACT", apex_z, sep.outputs["Z"])            # distance behind the apex
    opn = N.new("ShaderNodeValue"); opn.name = "Open"
    for f, v in keys_open:
        s01.key_socket(opn.outputs[0], f, v)
    tan = math.tan(math.radians(half_angle_deg))
    rc = _math(N, L, "MULTIPLY", zp, tan)
    # sheet thickness grows behind the apex
    th = _math(N, L, "MULTIPLY_ADD", zp, 0.07, 0.003)
    q = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", r, rc), th)
    shell = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", q, q), -1.0))
    # leading edge: hard start just behind the apex; trailing fade scaled by Open
    lead = N.new("ShaderNodeMapRange"); lead.inputs["From Min"].default_value = 0.0
    lead.inputs["From Max"].default_value = 0.007; L(zp, lead.inputs["Value"])
    # densest right behind the shock front, thinning out toward the trailing edge
    trail_len = _math(N, L, "MULTIPLY", opn.outputs[0], 0.032)
    trail = _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", _math(N, L, "MULTIPLY", zp, -1.0), trail_len))
    # wispy breakup (4D noise, evolves with the sim clock)
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 70.0; nz.inputs["Detail"].default_value = 5.0
    nz.inputs["Roughness"].default_value = 0.6; nz.inputs["Distortion"].default_value = 0.3
    L(tc.outputs["Object"], nz.inputs["Vector"])
    for f, v in keys_w:
        s01.key_socket(nz.inputs["W"], f, v)
    sh = N.new("ShaderNodeMapRange"); sh.inputs["From Min"].default_value = 0.36
    sh.inputs["From Max"].default_value = 0.80; L(nz.outputs["Fac"], sh.inputs["Value"])
    # streaks along the flow (stretched noise: radial 'rays' of condensation)
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (260.0, 260.0, 18.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 1.0; nz2.inputs["Detail"].default_value = 2.0
    L(mp.outputs["Vector"], nz2.inputs["Vector"])
    st = _math(N, L, "POWER", _math(N, L, "MULTIPLY_ADD", nz2.outputs["Fac"], 1.6, -0.2), 2.0)
    dens = _math(N, L, "MULTIPLY", shell, lead.outputs["Result"])
    dens = _math(N, L, "MULTIPLY", dens, trail)
    dens = _math(N, L, "MULTIPLY", dens, sh.outputs["Result"])
    dens = _math(N, L, "MULTIPLY", dens, st)
    dv = N.new("ShaderNodeValue"); dv.name = "Density"
    for f, v in keys_density:
        s01.key_socket(dv.outputs[0], f, v)
    dens = _math(N, L, "MULTIPLY", dens, dv.outputs[0])
    pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.96, 0.95, 0.94, 1); pv.inputs["Anisotropy"].default_value = 0.45
    L(dens, pv.inputs["Density"])
    L(pv.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def mat_shock(name, fade_keys, ior=1.12, edge=0.6):
    """Refractive shockwave shell: clear refraction + a faint white fresnel edge; fades via keys."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.0; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = ior
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.25
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.93, 0.86, 1)
    em.inputs["Strength"].default_value = edge
    add = N.new("ShaderNodeAddShader")
    me = N.new("ShaderNodeMixShader"); L(lw.outputs["Facing"], me.inputs[0])
    tr0 = N.new("ShaderNodeBsdfTransparent")
    L(tr0.outputs[0], me.inputs[1]); L(em.outputs[0], me.inputs[2])
    L(b.outputs[0], add.inputs[0]); L(me.outputs[0], add.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); mx.name = "Fade"
    for f, v in fade_keys:
        s01.key_socket(mx.inputs[0], f, v)
    L(tr.outputs[0], mx.inputs[1]); L(add.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def mat_mist(name, scale=4.0, aniso=0.3, contrast=2.2, drift=(), dens_keys=(), color=(0.95, 0.94, 0.93),
             torus_minor=None):
    """Soft rolling mist volume (own helper; shots/s01 no longer provides one): object-space noise,
    contrast-shaped, drifting via keyed mapping offset, density keyed over time."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    for f, v in drift:
        mp.inputs["Location"].default_value = v
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 4.0; nz.inputs["Roughness"].default_value = 0.55
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    sh = _math(N, L, "POWER", _math(N, L, "MAXIMUM", _math(N, L, "MULTIPLY_ADD", nz.outputs["Fac"], 2.0, -0.55), 0.0),
               contrast)
    dv = N.new("ShaderNodeValue"); dv.name = "Density"
    for f, v in dens_keys:
        s01.key_socket(dv.outputs[0], f, v)
    pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Anisotropy"].default_value = aniso
    dens = _math(N, L, "MULTIPLY", sh, dv.outputs[0])
    if torus_minor:                              # soft edge: fade toward the torus tube surface (no hard shell)
        sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
        rr = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", sp.outputs["X"], sp.outputs["X"],
                                        _math(N, L, "MULTIPLY", sp.outputs["Y"], sp.outputs["Y"])))
        dr = _math(N, L, "SUBTRACT", rr, 1.0)
        dt = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", dr, dr, _math(N, L, "MULTIPLY", sp.outputs["Z"], sp.outputs["Z"])))
        fo = N.new("ShaderNodeMapRange"); fo.interpolation_type = "SMOOTHSTEP"
        fo.inputs["From Min"].default_value = torus_minor; fo.inputs["From Max"].default_value = torus_minor * 0.25
        L(dt, fo.inputs["Value"])
        dens = _math(N, L, "MULTIPLY", dens, fo.outputs["Result"])
    L(dens, pv.inputs["Density"])
    L(pv.outputs[0], N["Material Output"].inputs["Volume"])
    return m


# ---------------------------------------------------------------- geometry
def _bounds_cylinder(name, radius, z0, z1, segs=32):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=radius, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, (z0 + z1) / 2))
    bm.to_mesh(me); bm.free()
    return me


def _sphere_mesh(name, seg=16, rings=8):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bm.to_mesh(me); bm.free(); me.shade_smooth()
    return me


def _torus(name, minor=0.06, major_segs=128, minor_segs=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=minor, major_segments=major_segs,
                                     minor_segments=minor_segs)
    o = bpy.context.active_object; o.name = name; o.data.shade_smooth()
    return o


def _cone_shell(name, apex_z, half_angle_deg, zp_max=0.17, segs=96, rings=14):
    """Closed conical shell hugging the vapour sheet (tight bounds = cheap volume)."""
    tan = math.tan(math.radians(half_angle_deg))
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    prof = []                                    # (zp, r_in, r_out)
    for j in range(rings + 1):
        zp = -0.004 + (zp_max + 0.004) * (j / rings) ** 1.3
        half = 2.6 * (0.003 + 0.07 * max(zp, 0.0)) + 0.002
        rc = tan * max(zp, 0.0)
        prof.append((zp, max(0.0005, rc - half), rc + half))
    outer, inner = [], []
    for zp, ri, ro in prof:
        z = apex_z - zp
        outer.append([bm.verts.new((ro * math.cos(2 * math.pi * i / segs), ro * math.sin(2 * math.pi * i / segs), z))
                      for i in range(segs)])
        inner.append([bm.verts.new((ri * math.cos(2 * math.pi * i / segs), ri * math.sin(2 * math.pi * i / segs), z))
                      for i in range(segs)])
    for j in range(rings):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((outer[j][i], outer[j][i2], outer[j + 1][i2], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i2], inner[j][i2]))
    for ring_o, ring_i, flip in ((outer[0], inner[0], False), (outer[-1], inner[-1], True)):
        for i in range(segs):
            i2 = (i + 1) % segs
            f = (ring_o[i], ring_i[i], ring_i[i2], ring_o[i2])
            bm.faces.new(f[::-1] if flip else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return me


# ---------------------------------------------------------------- shot 5
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[5]           # 360, 480
    sc = ctx.sc
    tau = make_tau(s, e)
    sc.cycles.volume_biased = True               # ray-marched volumes: ~3x faster than null scattering here

    # continuity with shot 4: same opened, sweating can; cone lines white-hot at f360
    s04.cold_can(ctx, density=0.6)                 # (part of it was shaken off by the boom)
    s04.open_can(ctx)
    s04.charge_label(sweeps=[], base_keys=[(s, 12.0), (BOOM, 30.0), (BOOM + 1, 4.0), (BOOM + 2, 1.2), (BOOM + 10, 0.3), (BOOM + 20, 0.0)],
                     gain=12.0)
    s04.add_bloom(sc, threshold=18.0, strength=1.0, size=0.6)

    # ---- the can: launch on the shared clock, slight spin + tilt building into shot 6's spiral
    can = ctx.can
    rnd = random.Random(5)
    for f in range(s, e):
        t = tau[f]
        h = can_height(t)
        can.location = (0.0, 0.0, h)
        spin = CAN_ROT_Z + math.radians(1.6 * t)
        tilt = math.radians(min(7.0, 0.6 * t))
        can.rotation_euler = (tilt * 0.6, -tilt, spin)
        if f == s:                                      # last instant of the rattle
            can.location = (0.0, 0.0, 0.00048)
            can.rotation_euler = (math.radians(0.9), math.radians(-0.6), CAN_ROT_Z)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(can, "LINEAR")
    lib.lights_follow(ctx)

    # ---- boom flash (bloom does the rest)
    fd = bpy.data.lights.new("LGT_S5_Flash", "POINT"); fd.color = (1.0, 0.78, 0.60); fd.shadow_soft_size = 0.05
    fl = bpy.data.objects.new("LGT_S5_Flash", fd); sc.collection.objects.link(fl)
    fl.location = (0.0, -0.03, 0.03)
    for f, w in [(s, 0.0), (BOOM, 14.0), (BOOM + 1, 2.5), (BOOM + 3, 0.3), (BOOM + 6, 0.0)]:
        fd.energy = w; fd.keyframe_insert("energy", frame=f)
    flash = bpy.data.objects.new("FX_S5_FlashBall", _sphere_mesh("FX_S5_FlashBall", 24, 12))
    sc.collection.objects.link(flash)
    lib.link(flash, lib.mat_emit("MAT_S5_Flash", (1.0, 0.85, 0.7), 18.0))
    flash.visible_shadow = False
    for f, r_ in [(BOOM, 0.022), (BOOM + 1, 0.03), (BOOM + 2, 0.01)]:
        flash.location = (0, 0, 0.012 + can_height(tau[f]) * 0.3)
        flash.scale = (r_, r_, r_ * 0.45); flash.keyframe_insert("scale", frame=f); flash.keyframe_insert("location", frame=f)
    lib.show_between(flash, BOOM, BOOM + 2)

    # ---- Prandtl-Glauert vapour cone (rides with the can, left behind when it rockets off)
    apex = 0.127                                         # just under the rim: the lid noses out of the cloud
    CONE_ANG = 42.0
    cone_o = bpy.data.objects.new("FX_S5_PGCone", _cone_shell("FX_S5_PGCone", apex, CONE_ANG))
    sc.collection.objects.link(cone_o)
    dens_keys = [(s, 0.0), (BOOM, 0.0), (BOOM + 1, 1300.0), (BOOM + 4, 1050.0), (378, 820.0), (450, 650.0),
                 (460, 420.0), (466, 160.0), (472, 40.0), (e - 1, 0.0)]
    open_keys = [(BOOM, 0.15), (BOOM + 2, 0.6), (BOOM + 6, 0.9), (450, 1.0), (e - 1, 1.8)]
    w_keys = [(f, 0.02 * tau[f]) for f in range(s, e, 2)]
    lib.link(cone_o, mat_pg_cone("MAT_S5_PGCone", apex, CONE_ANG, dens_keys, w_keys, open_keys))
    cone_o.active_material.cycles.volume_step_rate = 2.0
    cone_o.visible_shadow = False
    rel = 454                                            # after this the cone stops following
    for f in range(s, e):
        if f <= rel:
            loc = Vector((0, 0, can_height(tau[f])))
            last = loc
        else:
            dt = tau[f] - tau[rel]
            v_rel = can_height(tau[rel] + 0.5) - can_height(tau[rel] - 0.5)
            loc = last + Vector((0, 0, v_rel * 6.0 * (1 - math.exp(-dt / 6.0))))
        cone_o.location = loc
        k = 1.0 if f <= rel else 1.0 + 0.03 * (tau[f] - tau[rel])
        cone_o.scale = (k, k, 1.0)
        tl = math.radians(min(7.0, 0.6 * tau[min(f, rel)]))
        cone_o.rotation_euler = (tl * 0.6, -tl, CAN_ROT_Z + math.radians(1.6 * tau[f]))
        cone_o.keyframe_insert("location", frame=f); cone_o.keyframe_insert("scale", frame=f)
        cone_o.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(cone_o, "LINEAR")
    lib.show_between(cone_o, BOOM, e + 1)

    # ---- shockwave rings: one racing over the floor, three around the can (refractive)
    rings = [  # (t0 frame, z, R0, growth, lifetime, minor scale, ior)
        (BOOM, 0.0015, 0.035, 0.055, 22.0, 0.006, 1.10),
        (BOOM, 0.030, 0.032, 0.042, 20.0, 0.0022, 1.06),
        (BOOM + 1, 0.080, 0.030, 0.036, 19.0, 0.0018, 1.06),
        (BOOM + 2, 0.130, 0.028, 0.030, 18.0, 0.0015, 1.05),
    ]
    TUBE = 0.012                                 # torus minor radius in mesh space (major = 1)
    for i, (f0, z, R0, g, life, mn, ior) in enumerate(rings):
        o = _torus(f"FX_S5_Shock{i}", minor=TUBE, major_segs=160, minor_segs=10)
        o.visible_shadow = False
        t0 = tau[f0]
        fade = []
        for f in range(f0, e):
            tt = tau[f] - t0
            R = R0 + g * tt ** 0.72
            th = mn * (1.0 + 0.04 * tt)              # tube half-height (m)
            if i == 0:                               # floor ring: flattened, hugging the floor
                th *= 0.35
            zz = z + (can_height(tau[f0]) if i else 0.0)
            o.location = (0, 0, zz + (th if i == 0 else 0.0))
            o.scale = (R, R, th / TUBE)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
            fade.append((f, max(0.0, 1.0 - tt / life) ** 0.7))
        lib.set_interp(o, "LINEAR")
        lib.link(o, mat_shock(f"MAT_S5_Shock{i}", [(f0 - 1, 0.0)] + fade[::2], ior=ior, edge=0.25 if i == 0 else 0.12))
        lib.show_between(o, f0, e + 1)

    # ---- vapour skirt rolling out over the floor
    sk = _torus("FX_S5_Skirt", minor=0.42, major_segs=64, minor_segs=12)
    sk.visible_shadow = False
    lib.link(sk, mat_mist("MAT_S5_Skirt", scale=9.0, aniso=0.3, contrast=3.0, torus_minor=0.42,
                          drift=[(f, (0.0, 0.0, -0.03 * tau[f])) for f in range(s, e, 3)],
                          dens_keys=[(s, 0.0), (BOOM, 0.0), (BOOM + 1, 60.0), (BOOM + 5, 70.0), (420, 55.0),
                                     (458, 26.0), (466, 7.0), (472, 0.0)]))
    sk.active_material.cycles.volume_step_rate = 3.0
    for f in range(BOOM, e):
        tt = min(tau[f], 16.0)                    # stop growing once the can rockets off (never reaches camera)
        R = 0.03 + 0.050 * tt ** 0.62
        hz = 0.035 + 0.005 * tt                   # tube height = 0.42 * hz
        sk.location = (0, 0, hz * 0.42 * 0.45)
        sk.scale = (R, R, hz)
        sk.keyframe_insert("location", frame=f); sk.keyframe_insert("scale", frame=f)
    lib.set_interp(sk, "LINEAR")
    lib.show_between(sk, BOOM, e + 1)

    # ---- exploding droplets: condensation shaken off the can wall DURING the kick (they inherit part of
    #      the can's upward speed, so they hang around / below the can in the slow motion as a burst
    #      that follows the vapour cone), plus the floor run-off splashing out at the launch spot.
    water = s01.mat_water_drop("MAT_S5_Drops")
    dmesh = _sphere_mesh("FX_S5_Drop", 14, 7)
    rnd = random.Random(31)
    g = 0.00042                               # gravity, m / sim-frame^2
    t_boom = tau[BOOM]
    drops = []                                # (p0, v0, radius, emission sim time)
    for k in range(120):                      # off the can wall, emitted over the first sim frames
        te = t_boom + rnd.uniform(0.0, 2.2)
        a = rnd.uniform(0, 2 * math.pi) if k % 3 else -math.pi / 2 + rnd.uniform(-1.1, 1.1)   # bias to camera
        z0 = rnd.uniform(0.012, 0.128)
        dirr = Vector((math.cos(a), math.sin(a), 0.0))
        hc = can_height(te)
        vcan = can_height(te + 0.5) - can_height(te - 0.5)
        p0 = dirr * (lib.CAN_R + 0.0012) + Vector((0, 0, hc + z0))
        vr = rnd.uniform(0.005, 0.015)
        vz = vcan * rnd.uniform(0.35, 0.85) + rnd.uniform(-0.001, 0.002)
        drops.append((p0, dirr * vr + Vector((0, 0, vz)), rnd.uniform(0.0016, 0.0042), te))
    for k in range(60):                       # floor run-off ring
        a = rnd.uniform(0, 2 * math.pi)
        dirr = Vector((math.cos(a), math.sin(a), 0.0))
        p0 = dirr * (lib.CAN_R + rnd.uniform(0.002, 0.018)) + Vector((0, 0, 0.001))
        el = math.radians(rnd.uniform(12, 55)); sp = rnd.uniform(0.006, 0.017)
        drops.append((p0, dirr * sp * math.cos(el) + Vector((0, 0, sp * math.sin(el))),
                      rnd.uniform(0.0012, 0.0030), t_boom + rnd.uniform(0.0, 1.0)))
    for k, (p0, v0, r, te) in enumerate(drops):
        o = bpy.data.objects.new(f"FX_S5_Drop{k:03d}", dmesh); sc.collection.objects.link(o)
        lib.link(o, water)
        landed = None
        f_on = next(f for f in range(s, e + 1) if tau[f] >= te)
        for f in range(s, e):
            t = tau[f] - te
            if t < 0:
                o.location = p0; o.scale = (r, r, r * 0.6)
            else:
                p = p0 + v0 * t + Vector((0, 0, -0.5 * g * t * t))
                if p.z < r * 0.4:
                    if landed is None:
                        landed = Vector((p.x, p.y, r * 0.35))
                    p = landed
                    o.scale = (r * 1.5, r * 1.5, r * 0.45)
                else:
                    vel = v0 + Vector((0, 0, -g * t))
                    st = 1.0 + min(0.8, 25.0 * vel.length * speed(f))     # stretched while fast
                    o.scale = (r / math.sqrt(st), r / math.sqrt(st), r * st)
                    o.rotation_euler = vel.to_track_quat("Z", "Y").to_euler()   # stretch along velocity
                    o.keyframe_insert("rotation_euler", frame=f)
                o.location = p
                if math.hypot(p.x, p.y) > 0.33:      # flew past the frame / too close to the lens: gone
                    o.scale = (0.0, 0.0, 0.0)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, f_on, e + 1)

    # ---- camera: 35 mm, low and wide; 3-frame shake at the boom. Cranes with the can; during the slow
    #      motion it keeps moving in REAL time (a slow ~30 deg bullet-time arc + gentle push-in) so the
    #      hang never feels frozen; then whip-tilts after the can as it rockets out of the top of frame.
    cam, aim = lib.camera_rig(ctx, lens=35.0, fstop=4.0)
    cam.data.clip_start = 0.01
    shake = {BOOM: (0.0065, -0.004, 0.012, -0.008), BOOM + 1: (-0.0045, 0.0035, -0.008, 0.007),
             BOOM + 2: (0.0022, -0.0015, 0.004, -0.003)}               # (cam dx, cam dz, aim dx, aim dz)

    def sstep(x0, x1, x):
        t = min(1.0, max(0.0, (x - x0) / (x1 - x0)))
        return t * t * (3 - 2 * t)
    hold = 458                                   # camera crane stops following here
    for f in range(s, e):
        h = can_height(tau[min(f, hold)])
        hf = h if f <= hold else h + 0.10 * (1 - math.exp(-(f - hold) / 7.0))
        arc = sstep(364, 462, f)                 # real-time arc through the slow motion
        az_f = math.radians(-16.0 + 32.0 * arc)
        dist = 0.57 - 0.07 * arc + 0.03 * sstep(458, 476, f)
        cz = 0.055 + 0.55 * hf
        cam.location = Vector((math.sin(az_f) * dist, -math.cos(az_f) * dist, cz))
        aim.location = Vector((0.0, 0.0, 0.062 + 0.92 * hf))
        if f > hold:                             # whip-tilt up after the can as it rockets off
            k = sstep(hold, 474, f) * 0.80
            target = can_height(tau[f]) + lib.CAN_H * 0.3
            aim.location.z += (target - aim.location.z) * k
        if f in shake:
            cdx, cdz, adx, adz = shake[f]
            cam.location += Vector((cdx, 0.0, cdz)); aim.location += Vector((adx, 0.0, adz))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    # focus follows the can (not the aim) so the can stays sharp while the frame leads it
    foc = bpy.data.objects.new("CAM_S5_Focus", None); sc.collection.objects.link(foc)
    foc.parent = can; foc.location = (0, 0, lib.CAN_H / 2)
    cam.data.dof.focus_object = foc
