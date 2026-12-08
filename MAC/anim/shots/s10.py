"""Shot 10 (f1200-1410, 0:40-0:47) "Landing on podium".

The can drops into frame (gravity ease-in, tiny residual tilt + spin), lands upright on a wet,
glossy PEARL podium (light look, no black): heavy thud = rigid micro-bounce + damped rim rock
(no squash), camera/aim micro-shake, two water ripple rings racing out across the wet top
(Wave modifiers on a polar water film), a little crown of droplets kicked off the film, then a
peach light sweep wraps around the can while the 85 mm low hero camera eases in.

This file also holds the podium / set helpers shared by shots 10-13 (s11/s12/s13 import them),
so the four closing shots sit in the same world: pearl podium, wet film, lights lifted to it.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import lib
from shots import s04
from shots.s01 import add_condensation, add_glint_light, mat_water_drop, world_glow, world_transmission_taupe

SHOT = dict(id=10)

POD_H = 0.050            # podium height (top surface z, where the can stands)
POD_R = 0.085            # podium radius
FILM_R = 0.0815          # wet film radius on the podium top
FILM_T = 0.0006          # wet film thickness
IMPACT_F = 1233          # landing frame (beat 62 after the drop at f361)


# ---------------------------------------------------------------- shared set helpers (shots 10-13)
def closing_look(ctx, center=(0.5, 0.62), spread=1.45):
    """Common start for shots 10-13: refraction sees the taupe set, the screen-space taupe glow is
    widened (client: no dark colour; same trick as shot 1) and the can is the OPENED can of shots
    3-9 (tab up, continuity: shot 9 ends on the open can falling out of the wave)."""
    world_transmission_taupe()
    world_glow(center=center, spread=spread)
    s04.open_can(ctx)


def can_condensation(ctx, seed, density, trails, name):
    """Condensation on the open can: beads kept off the lifted tab / rivet and the opening."""
    return add_condensation(ctx, seed=seed, density=density, trails=trails, lid_exclude=s04.lid_exclude, name=name)


def mat_pearl(name="MAT_Podium_Pearl"):
    """Warm pearl lacquer: light warm base, clear coat, faint thin-film sheen (never black)."""
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.47, 0.385, 0.325, 1)
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.03
    if "Thin Film Thickness" in b.inputs:
        b.inputs["Thin Film Thickness"].default_value = 260.0
        b.inputs["Thin Film IOR"].default_value = 1.45
    nt = m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0
    nz.inputs["Detail"].default_value = 3.0
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["To Min"].default_value = 0.10; mr.inputs["To Max"].default_value = 0.18
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    return m


def polar_disc(name, radius, rings=110, segs=160):
    """Flat disc as a polar grid (rings x segs): ideal for radial ripples."""
    rr = radius * (np.linspace(0, 1, rings + 1)[1:] ** 0.85)
    aa = np.linspace(0, 2 * math.pi, segs, endpoint=False)
    xs = (rr[:, None] * np.cos(aa)[None, :]).ravel(); ys = (rr[:, None] * np.sin(aa)[None, :]).ravel()
    verts = [(0.0, 0.0, 0.0)] + list(zip(xs.tolist(), ys.tolist(), [0.0] * len(xs)))
    faces = []
    for j in range(segs):
        faces.append((0, 1 + j, 1 + (j + 1) % segs))
    for i in range(rings - 1):
        a0 = 1 + i * segs; a1 = 1 + (i + 1) * segs
        for j in range(segs):
            j1 = (j + 1) % segs
            faces.append((a0 + j, a1 + j, a1 + j1, a0 + j1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    me.shade_smooth()
    return me


def build_podium(ctx, film=True, lift_lights=True, name="SET_Podium"):
    """Pearl podium at the origin (can stands on top at z=POD_H), optional wet water film.
    Lifts the studio light rig by POD_H so the can keeps the approved hero lighting."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=POD_R, depth=POD_H, location=(0, 0, POD_H / 2))
    pod = bpy.context.active_object; pod.name = name
    bv = pod.modifiers.new("bevel", "BEVEL"); bv.width = 0.0035; bv.segments = 4; bv.limit_method = "ANGLE"
    pod.data.shade_smooth()
    try:
        pod.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    except Exception:
        pass
    lib.link(pod, mat_pearl())
    out = dict(podium=pod, film=None)
    if film:
        fo = bpy.data.objects.new(name + "_WetFilm", polar_disc(name + "_WetFilm", FILM_R))
        ctx.sc.collection.objects.link(fo)
        fo.location = (0, 0, POD_H + FILM_T + 0.00005)
        wm = mat_water_drop("MAT_Podium_Film")
        lib.link(fo, wm)
        fo.visible_shadow = False
        out["film"] = fo
    if lift_lights:
        for o in ctx.lights + [bpy.data.objects["SET_Card_Overhead"]]:
            o.location.z += POD_H
    return out


def add_film_solidify(film):
    s = film.modifiers.new("thick", "SOLIDIFY"); s.thickness = FILM_T; s.offset = -1.0
    s.use_even_offset = True
    return s


def add_ripple(film, frame, height, speed, narrow=320.0, width=0.014, falloff=0.16, name="ripple"):
    """One expanding ring crest (Wave modifier) on the polar film, born at `frame` under the can."""
    w = film.modifiers.new(name, "WAVE")
    w.time_offset = frame; w.speed = speed; w.height = height
    w.narrowness = narrow; w.width = width; w.falloff_radius = falloff
    w.use_cyclic = False; w.use_normal = False
    w.start_position_x = 0.0; w.start_position_y = 0.0
    return w


def add_ripple_ring(ctx, f0, speed, r0, r1, b0=0.0011, kz=0.45, z=None, mat=None, name="FX_RippleRing"):
    """Expanding water torus riding a ripple crest (curve circle + bevel). Radius r0 -> r1 at `speed`
    m/frame; the tube thins and flattens as it travels, then vanishes."""
    z = POD_H + FILM_T if z is None else z
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("NURBS"); n = 16
    sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * i / n
        sp.points[i].co = (math.cos(a), math.sin(a), 0, 1)
    sp.use_cyclic_u = True; sp.order_u = 4; sp.resolution_u = 12
    cu.bevel_resolution = 3; cu.fill_mode = "FULL"
    o = bpy.data.objects.new(name, cu); ctx.sc.collection.objects.link(o)
    lib.link(o, mat or mat_water_drop(name + "_MAT")); o.visible_shadow = False
    o.location = (0, 0, z)
    T = int(math.ceil((r1 - r0) / speed))
    for t in range(0, T + 1, 2):
        f = f0 + t
        r = r0 + speed * t
        u = t / T
        b = b0 * (1 - 0.75 * u) * min(1.0, (t + 1) / 3.0)
        o.scale = (r, r, r * kz)
        cu.bevel_depth = b / r
        o.keyframe_insert("scale", frame=f); cu.keyframe_insert("bevel_depth", frame=f)
    lib.set_interp(o, "LINEAR"); lib.set_interp(cu, "LINEAR")
    lib.show_between(o, f0, f0 + T + 1)
    return o


def cam_shake_rig(ctx, cam, aim):
    """Parent camera and aim to static empties so lib.shake can add noise without fighting their keys."""
    rigs = []
    for o, nm in ((cam, "CAM_ShakeRig"), (aim, "AIM_ShakeRig")):
        e = bpy.data.objects.new(nm, None); ctx.sc.collection.objects.link(e)
        o.parent = e
        rigs.append(e)
    return rigs


def key_world(ctx, f, cam_loc, aim_loc, cam, aim):
    cam.location = cam_loc; cam.keyframe_insert("location", frame=f)
    aim.location = aim_loc; aim.keyframe_insert("location", frame=f)


def add_light_sweep(ctx, f0, f1, a0, a1, radius=0.34, z=None, energy=22.0, color=lib.PEACH,
                    size=(0.035, 0.55), name="LGT_PeachSweep", fade=True, receivers=None):
    """Tall soft strip light orbiting the can axis from azimuth a0 to a1 (deg, 0 = behind the can,
    +Y; + toward +X) between f0 and f1 with ease in/out -> a highlight that slides around the can."""
    z = POD_H + 0.07 if z is None else z
    piv = bpy.data.objects.new(name + "_Pivot", None); ctx.sc.collection.objects.link(piv)
    piv.location = (0, 0, z)
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = "RECTANGLE"
    ld.size = size[0]; ld.size_y = size[1]; ld.energy = energy; ld.color = color
    lo = bpy.data.objects.new(name, ld); ctx.sc.collection.objects.link(lo)
    lo.parent = piv; lo.location = (0, radius, 0)
    lo.rotation_euler = (math.radians(-90), 0, 0)     # emit toward the can axis (-Y), long side vertical
    lo.visible_camera = False
    lib.key(piv, "rotation_euler", f0, (0, 0, math.radians(-a0)))
    lib.key(piv, "rotation_euler", f1, (0, 0, math.radians(-a1)))
    if fade:                                            # light ramps on / off with the sweep
        fm = (f0 + f1) // 2
        for f, k in ((f0, 0.0), (f0 + (fm - f0) // 2, 0.8), (fm, 1.0), (f1 - (f1 - fm) // 2, 0.8), (f1, 0.0)):
            ld.energy = energy * k; ld.keyframe_insert("energy", frame=f)
    ctx.lights.append(lo)
    if receivers:                                       # light linking: no hot box reflected in the floor
        col = bpy.data.collections.new(name + "_Receivers")
        for o in receivers:
            col.objects.link(o)
        lo.light_linking.receiver_collection = col
    return piv, lo


# ---------------------------------------------------------------- shot 10
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[10]
    sc = ctx.sc
    closing_look(ctx)
    set_ = build_podium(ctx)
    film = set_["film"]

    # ripple rings: crest born under the can at impact, races to the podium edge (~1 s)
    add_ripple(film, IMPACT_F, height=0.0016, speed=0.0030, narrow=210.0, name="ripple_A")
    add_ripple(film, IMPACT_F + 6, height=0.0010, speed=0.0026, narrow=260.0, name="ripple_B")
    add_ripple(film, IMPACT_F + 13, height=0.0006, speed=0.0022, narrow=320.0, name="ripple_C")
    add_film_solidify(film)
    ring_mat = mat_water_drop("MAT_S10_Ring")
    rings = [None, None]
    rings[0] = add_ripple_ring(ctx, IMPACT_F, 0.0030, lib.CAN_R + 0.001, FILM_R - 0.002, b0=0.0013, mat=ring_mat, name="FX_S10_RingA")
    rings[1] = add_ripple_ring(ctx, IMPACT_F + 6, 0.0026, lib.CAN_R + 0.001, FILM_R - 0.002, b0=0.0009, mat=ring_mat, name="FX_S10_RingB")

    # back kicker that only the water sees: crests of the ripple rings catch a bright line
    ld = bpy.data.lights.new("LGT_S10_RippleKick", "AREA"); ld.shape = "RECTANGLE"
    ld.size = 0.40; ld.size_y = 0.06; ld.energy = 9.0; ld.color = (1.0, 0.88, 0.78)
    kick = bpy.data.objects.new("LGT_S10_RippleKick", ld); sc.collection.objects.link(kick)
    kick.location = (0.0, 0.30, POD_H + 0.10)
    kick.rotation_euler = (Vector((0, 0, POD_H)) - kick.location).to_track_quat("-Z", "Y").to_euler()
    kick.visible_camera = False
    col = bpy.data.collections.new("LGT_S10_RippleKick_Receivers")
    for o in rings + [film]:
        col.objects.link(o)
    kick.light_linking.receiver_collection = col

    # the can is wet (it just surfed out of the wave in shot 9)
    can_condensation(ctx, seed=23, density=0.55, trails=10, name="FX_S10_Wet")

    can = ctx.can
    rz0 = can.rotation_euler.z                 # hero orientation (logo to camera)
    R = lib.CAN_R

    # ---- fall with a speed ramp: slow-mo float in from the top of frame (the can is just past
    # the apex of its jump out of the wave), then time snaps back to real speed for the last
    # frames so it slams down -> the thud reads heavy. Residual tilt + spin settle to upright.
    zA = POD_H + 0.165                         # can base at f1200 (lower part of the can in frame)
    RAMP = 7                                   # real-speed frames before impact
    fB = IMPACT_F - RAMP
    v0, vB = 0.0026, 0.0042                    # slow-mo speed eases 2.6 -> 4.2 mm/frame (gravity, slowed)
    zB = zA - (fB - s) * (v0 + 0.5 * (vB - v0))
    v1 = 2 * (zB - POD_H) / RAMP - vB          # impact speed (constant accel over the ramp)
    for f in range(s, IMPACT_F + 1):
        if f <= fB:
            u = (f - s) / (fB - s)
            d = (fB - s) * (v0 * u + 0.5 * (vB - v0) * u * u)
            z = zA - d
        else:
            t = f - fB
            z = zB - (vB * t + 0.5 * (v1 - vB) / RAMP * t * t)
        u = (f - s) / (IMPACT_F - s)
        tilt = math.radians(5.0) * (1 - u) ** 1.6
        spin = rz0 - math.radians(70.0) * (1 - u) ** 2
        can.location = (0.0, 0.0, max(POD_H, z) + R * math.sin(tilt))
        can.rotation_euler = (tilt * 0.6, -tilt * 0.8, spin)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    # ---- thud: rigid micro-bounce + damped rock on the rim (no squash), contact-corrected
    for f in range(IMPACT_F + 1, IMPACT_F + 34):
        t = f - IMPACT_F
        bounce = 0.0016 * abs(math.sin(math.pi * t / 5.0)) * math.exp(-t / 3.0) if t < 10 else 0.0
        rock = math.radians(0.9) * math.sin(2 * math.pi * t / 7.5) * math.exp(-t / 6.0)
        can.location = (0.0, 0.0, POD_H + bounce + R * abs(math.sin(rock)))
        can.rotation_euler = (rock, rock * 0.35, rz0)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    can.location = (0, 0, POD_H); can.rotation_euler = (0, 0, rz0)
    can.keyframe_insert("location", frame=e - 1); can.keyframe_insert("rotation_euler", frame=e - 1)
    lib.set_interp(can, "LINEAR")

    # ---- crown of droplets kicked off the wet film at the base
    water = mat_water_drop("MAT_S10_Drop")
    rnd = random.Random(10)
    for i in range(22):
        a = 2 * math.pi * i / 22 + rnd.uniform(-0.12, 0.12)
        r = rnd.uniform(0.0006, 0.0013)
        vh = rnd.uniform(0.0016, 0.0034); vz = rnd.uniform(0.0022, 0.0042); g = 0.00042
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=r)
        d = bpy.context.active_object; d.name = f"FX_S10_Crown_{i:02d}"; d.data.shade_smooth()
        lib.link(d, water); d.visible_shadow = False
        r0 = R + 0.0012
        land = None
        for f in range(IMPACT_F, IMPACT_F + 26):
            t = f - IMPACT_F
            rad = r0 + vh * t
            zz = POD_H + FILM_T + r + vz * t - 0.5 * g * t * t
            if t > 0 and zz <= POD_H + FILM_T + r * 0.5:
                land = f; zz = POD_H + FILM_T + r * 0.3
            d.location = (rad * math.cos(a), rad * math.sin(a), zz)
            st = 1.0 + 0.6 * math.exp(-t / 2.0)
            d.scale = (1 / math.sqrt(st), 1 / math.sqrt(st), st)
            d.keyframe_insert("location", frame=f); d.keyframe_insert("scale", frame=f)
            if land:
                break
        lib.set_interp(d, "LINEAR")
        lib.show_between(d, IMPACT_F + 1, (land or IMPACT_F + 25) + 1)

    # ---- camera: 85 mm low hero. Tilts down with the fall, thud shake, then slow push-in.
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=4.0)
    cam.data.clip_start = 0.02
    cam_rig, aim_rig = cam_shake_rig(ctx, cam, aim)
    cz = POD_H + 0.078
    key_world(ctx, s, (0.05, -0.98, cz), (0.0, 0.0, POD_H + 0.098), cam, aim)
    key_world(ctx, IMPACT_F - 2, (0.045, -0.97, cz), (0.0, 0.0, POD_H + 0.074), cam, aim)
    key_world(ctx, IMPACT_F + 18, (0.043, -0.965, cz), (0.0, 0.0, POD_H + 0.070), cam, aim)
    key_world(ctx, e - 12, (-0.035, -0.765, cz - 0.004), (0.0, 0.0, POD_H + 0.071), cam, aim)
    lib.shake(cam_rig, IMPACT_F, IMPACT_F + 10, amp=0.0016, freq=3.0, seed=10)
    lib.shake(aim_rig, IMPACT_F, IMPACT_F + 10, amp=0.0030, freq=3.0, seed=11)

    # ---- peach light sweep wrapping around the landed can
    # (podium not a receiver: at 16 W it flooded the podium front peach around f1270)
    add_light_sweep(ctx, IMPACT_F + 18, e - 25, -125, 125, energy=12.0,
                    receivers=[ctx.body, film])
    add_glint_light(ctx, "LGT_S10_Glint", (-0.16, -0.22, POD_H + 0.20), (0, 0, POD_H + 0.06), energy=1.0, size=0.03)
