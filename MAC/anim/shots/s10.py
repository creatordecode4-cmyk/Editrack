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
from mathutils import Matrix, Vector

import lib
from fx import wet_stone
from shots import s04
from shots.s01 import add_condensation, add_glint_light, mat_water_drop, world_glow, world_transmission_taupe

SHOT = dict(id=10)

POD_H = 0.050            # podium height (top surface z, where the can stands)
POD_R = 0.085            # podium radius
FILM_R = 0.0815          # wet film radius on the podium top
FILM_T = 0.0006          # wet film thickness
IMPACT_F = 1233          # landing frame (beat 62 after the drop at f361)
POD_BEVEL = 0.0035       # rounded top edge of the podium
FILM_SKY = (0.50, 0.14, 9.0, (1.0, 0.92, 0.84))   # high soft panel only ripple-crest faces reflect (wet_stone)
# reflection-only softbox strips in the polished stone (analytic, noise-free; fx/wet_stone._strip_reflection):
# direction = podium -> softbox (world); width = Gaussian half-width in tangent units (no plateau, no hard edge);
# the boxes have a feathered lower edge, so each strip is brightest at the top of the column and fades down.
STONE_BOXES = [dict(kind="strip", direction=(-0.80, -0.50, 0.10), width=0.26, radiance=9.0, color=(1.0, 0.95, 0.90)),
               dict(kind="strip", direction=(0.88, -0.30, 0.10), width=0.18, radiance=6.0, color=(1.0, 0.90, 0.82))]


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
    """Polished pale-stone podium at the origin (can stands on top at z=POD_H), optional wet top
    (fix item 19, fx/wet_stone.py): pearl marble under a mirror clear coat, an irregular puddle with a
    rounded meniscus edge, spill points running down the side (wet runs + hanging drops), beads on the
    lip, and a contact meniscus round the can base. Film / beads are parented to the podium so they turn
    with it in shot 11. Lifts the studio light rig by POD_H so the can keeps the approved hero lighting."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=192, radius=POD_R, depth=POD_H, location=(0, 0, POD_H / 2))
    pod = bpy.context.active_object; pod.name = name
    bv = pod.modifiers.new("bevel", "BEVEL"); bv.width = POD_BEVEL; bv.segments = 6; bv.limit_method = "ANGLE"
    pod.data.shade_smooth()
    try:
        pod.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    except Exception:
        pass
    lay = wet_stone.wet_layout(POD_R, POD_H, FILM_R, POD_BEVEL)
    top_img, side_img = wet_stone.bake_masks(lay, name)
    lib.link(pod, wet_stone.mat_polished_stone("MAT_Podium_Stone", lay, top_img, side_img, boxes=STONE_BOXES))
    out = dict(podium=pod, film=None, layout=lay)
    if film:
        fo = bpy.data.objects.new(name + "_WetFilm", polar_disc(name + "_WetFilm", FILM_R, rings=150))
        ctx.sc.collection.objects.link(fo)
        fo.location = (0, 0, POD_H + FILM_T + 0.00005)
        wet_stone.shape_film(fo, lay, FILM_T)
        wm = wet_stone.mat_wet_film("MAT_Podium_Film", sky=FILM_SKY)
        lib.link(fo, wm)
        fo.visible_shadow = False
        fo.parent = pod; fo.matrix_parent_inverse = Matrix.Translation((0, 0, -POD_H / 2))
        out["film"] = fo
        out["beads"] = wet_stone.add_beads(ctx, pod, lay, name + "_Beads")
        # the contact fillet itself stays a clean bright water line (no contact darkening on it)
        men_m = wet_stone.mat_wet_film("MAT_Podium_Meniscus", contact=None, near=None)
        out["meniscus"] = wet_stone.add_meniscus(ctx, POD_H + 0.0005, 0.0216, men_m, name=name + "_Meniscus")
    if lift_lights:
        for o in ctx.lights + [bpy.data.objects["SET_Card_Overhead"]]:
            o.location.z += POD_H
    return out


def add_film_solidify(film):
    s = film.modifiers.new("thick", "SOLIDIFY"); s.thickness = FILM_T; s.offset = -1.0
    s.use_even_offset = True
    return s


def add_ripple(film, frame, height, speed, narrow=320.0, width=0.014, falloff=0.16, name="ripple", r_start=0.0,
               ramp=2):
    """One expanding ring crest (Wave modifier) on the polar film, born at `frame`. r_start > 0: the crest is
    born AT that radius (the can's rim) instead of the centre: the wave clock is shifted back by r_start/speed
    and its height keyed 0 -> full over `ramp` frames from `frame`, so nothing moves before the impact."""
    w = film.modifiers.new(name, "WAVE")
    w.time_offset = frame - (r_start / speed if r_start else 0.0); w.speed = speed; w.height = height
    w.narrowness = narrow; w.width = width; w.falloff_radius = falloff
    w.use_cyclic = False; w.use_normal = False
    w.start_position_x = 0.0; w.start_position_y = 0.0
    if r_start:
        dp = f'modifiers["{name}"].height'
        for f, v in ((frame - 1, 0.0), (frame, 0.0), (frame + ramp, height)):
            w.height = v; film.keyframe_insert(dp, frame=f)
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


def _ripple_weights(film, th_low, seed=12):
    """Vertex group scaling the Wave crests along theta: a real impact ripple is not an even ring. Stronger on
    the side of the stand ring that touched down first (th_low), with a slow irregular variation (0.45-1)."""
    me = film.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    th = np.arctan2(co[:, 1], co[:, 0])
    rnd = random.Random(seed)
    v = sum(rnd.uniform(0.4, 1.0) / k * np.sin(k * th + rnd.uniform(0, 6.283)) for k in (2, 3, 5, 7))
    v = (v - v.min()) / max(1e-6, v.max() - v.min())
    w = np.clip(0.45 + 0.35 * v + 0.20 * (0.5 + 0.5 * np.cos(th - th_low)), 0.0, 1.0)
    vg = film.vertex_groups.new(name="ripple_w")
    for i, wi in enumerate(w.tolist()):
        vg.add([i], wi, "REPLACE")
    for md in film.modifiers:
        if md.type == "WAVE":
            md.vertex_group = "ripple_w"
    return vg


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


# ---------------------------------------------------------------- phase 4 studio rig (item 23/24), shots 10-13
# Same recipe as shots 1-5 (s01.p4_*), kept local so the closing shots do not depend on another group's edits:
# the base rig's small side key becomes a LARGE softbox above camera-left, the two peach-orange rim strips sit
# BEHIND the can relative to this shot's camera, and ONE long white strip (camera-right, can-only) draws a single
# crisp highlight line down the aluminium (the cool LGT_Strip_L is switched off: one line, not two).
def _cam_basis(cam_loc, tgt):
    fwd = (Vector(tgt) - Vector(cam_loc)).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    return fwd, right, right.cross(fwd)


def _aim_light(o, loc, tgt):
    o.location = Vector(loc)
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def _rescale(o, tgt, dist, gain):
    """Area-light irradiance ~ P / d^2: keep the exposure the base rig had at its old distance (x gain)."""
    d0 = (o.matrix_world.translation - Vector(tgt)).length
    o.data.energy *= gain * (dist / max(d0, 1e-4)) ** 2


P4_DEFAULT = dict(key=dict(dist=0.65, side=1.0, front=0.40, up=0.45, size=(0.75, 0.95), gain=1.0),
                  rims=dict(dist=0.42, spread=1.0, up=0.35, gain=1.2),
                  strip=dict(dist=0.34, side=0.9, front=0.35, length=1.1, width=0.025, gain=1.6))


def p4_rig(ctx, cam_loc, tgt, key=None, rims=None, strip=None, strip_off=("LGT_Strip_L",), rim_extra=(), fill=0.75):
    """Camera-relative phase-4 rig. key/rims/strip = dicts (P4_DEFAULT keys) or False to leave that light alone;
    strip=False with strip_off=('LGT_Strip_L', 'LGT_Strip_R') leaves only a shot's own (moving) strip.
    rim_extra: objects added to the rims' receiver set (e.g. water on the can, so the rim glints in it).
    fill: scale of the base rig's top softbox + cool fill, so the big key models the can (one bright side, a
    shade valley, the strip line) instead of everything being lifted evenly."""
    tgt = Vector(tgt); cam_loc = Vector(cam_loc)
    fwd, right, upv = _cam_basis(cam_loc, tgt)
    out = {}
    if key is not False:
        k = dict(P4_DEFAULT["key"], **(key or {}))
        o = bpy.data.objects["LGT_Key_Softbox"]
        _rescale(o, tgt, k["dist"], k["gain"])
        _aim_light(o, tgt + (-right * k["side"] - fwd * k["front"] + upv * k["up"]).normalized() * k["dist"], tgt)
        o.data.shape = "RECTANGLE"; o.data.size, o.data.size_y = k["size"]
        out["key"] = o
        if k.get("can_gain"):
            # the same softbox, flagged: an extra can-only share of it (light-linked like the base rims / strips)
            # so the metal gets its exposure without over-lighting the podium and the set (a real flag / scrim)
            d2 = o.data.copy(); d2.energy = o.data.energy * k["can_gain"]
            o2 = bpy.data.objects.new("LGT_Key_Softbox_Can", d2); ctx.sc.collection.objects.link(o2)
            o2.matrix_world = o.matrix_world.copy(); o2.visible_camera = False
            o2.light_linking.receiver_collection = bpy.data.objects["LGT_Rim_Orange_L"].light_linking.receiver_collection
            out["key_can"] = o2
    if rims is not False:
        r = dict(P4_DEFAULT["rims"], **(rims or {}))
        edge = r.pop("edge", None)
        for nm, sgn in (("LGT_Rim_Orange_L", -1.0), ("LGT_Rim_Orange_R", 1.0)):
            o = bpy.data.objects[nm]
            _rescale(o, tgt, r["dist"], r["gain"])
            _aim_light(o, tgt + (fwd + right * sgn * r["spread"] + upv * r["up"]).normalized() * r["dist"], tgt)
            out[nm] = o
        col = bpy.data.objects["LGT_Rim_Orange_L"].light_linking.receiver_collection
        for ob in rim_extra:
            if ob is not None and col is not None and ob.name not in col.objects:
                col.objects.link(ob)
        if edge:
            # phase 4b (optional, shots 10 / 11 / 13; shot 12 passes none = unchanged): one small hard specular rim
            from shots.s01 import p4b_rim
            p4b_rim(**edge)
    if strip is not False:
        s_ = dict(P4_DEFAULT["strip"], **(strip or {}))
        o = bpy.data.objects["LGT_Strip_R"]
        _rescale(o, tgt, s_["dist"], s_["gain"])
        loc = tgt + (right * s_["side"] - fwd * s_["front"]).normalized() * s_["dist"]
        o.location = loc
        look = tgt - loc; look.z = 0.0
        o.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()      # long axis (local Y) = world up
        o.data.size, o.data.size_y = s_["width"], s_["length"]
        out["strip"] = o
    for nm in ("LGT_Top_Softbox", "LGT_Fill_Cool"):
        o = bpy.data.objects.get(nm)
        if o is not None:
            o.data.energy *= fill
    for nm in strip_off:
        o = bpy.data.objects.get(nm)
        if o is not None:
            o.data.energy = 0.0; o.hide_render = True
    return out


def focus_front(ctx, cam, cam_ref, z, k=0.55, name="CAM_Focus"):
    """Item 24: focus on the can's FRONT face, not its axis. A static focus target k*R in front of the can axis
    toward the camera (cam_ref = a representative camera position): the visible half-cylinder then spans
    -k*R .. +(1-k)*R around the focal plane, which halves the worst blur on the label versus focusing the axis."""
    d = Vector((cam_ref[0], cam_ref[1], 0.0)).normalized()
    foc = bpy.data.objects.new(name, None); ctx.sc.collection.objects.link(foc)
    foc.location = d * (k * lib.CAN_R) + Vector((0, 0, z))
    cam.data.dof.focus_object = foc
    return foc


def wet_read(under=0.42, near=(0.85, 0.40), near_r=(0.026, 0.060)):
    """Shot 10 note (f1300): the contact reflection on the wet top read weak. Deeper stone under the standing water
    (wet_stone darkens it by 0.18 -> `under`) and a stronger mirror term next to the can (wet film 'near' lift
    0.55/0.22 -> `near`, out to near_r[1]) so the can base mirrors crisply over a darker wet ground, like a real
    puddle at grazing incidence (water Fresnel at 85 deg is already ~0.6). Tweaks the two podium materials in
    place (all closing shots share the podium)."""
    st = bpy.data.materials.get("MAT_Podium_Stone")
    if st is not None:
        for n in st.node_tree.nodes:
            if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY" and abs(n.inputs[1].default_value - 0.18) < 1e-6:
                n.inputs[1].default_value = under
    fm = bpy.data.materials.get("MAT_Podium_Film")
    if fm is not None:
        for n in fm.node_tree.nodes:
            if n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["To Min"].default_value - 0.55) < 1e-6:
                n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = near_r
                n.inputs["To Min"].default_value, n.inputs["To Max"].default_value = near


# ---------------------------------------------------------------- shot 10
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[10]
    sc = ctx.sc
    closing_look(ctx)
    set_ = build_podium(ctx)
    film = set_["film"]

    # ripple: the impact shows as moving distortion of the mirror (broad crests that bend the reflected set and
    # can base), not as drawn lines. Crest height / narrowness give a ~8 mm wide swell; thin transmissive water
    # tori ride the first two crests (no kicker on them, so they refract instead of glowing white).
    r_rim = lib.CAN_R + 0.001                  # crests are born at the can's rim on the impact frame
    add_ripple(film, IMPACT_F, height=0.0030, speed=0.0030, narrow=120.0, width=0.022, name="ripple_A", r_start=r_rim)
    add_ripple(film, IMPACT_F + 5, height=0.0018, speed=0.0026, narrow=150.0, width=0.018, name="ripple_B",
               r_start=r_rim)                  # rebound landing
    add_ripple(film, IMPACT_F + 13, height=0.0008, speed=0.0022, narrow=200.0, width=0.014, name="ripple_C",
               r_start=r_rim)
    _ripple_weights(film, math.atan2(-0.6, -0.8))
    add_film_solidify(film)
    ring_mat = mat_water_drop("MAT_S10_Ring")
    rings = [None, None]
    rings[0] = add_ripple_ring(ctx, IMPACT_F, 0.0030, lib.CAN_R + 0.001, FILM_R - 0.002, b0=0.0006, mat=ring_mat, name="FX_S10_RingA")
    rings[1] = add_ripple_ring(ctx, IMPACT_F + 5, 0.0026, lib.CAN_R + 0.001, FILM_R - 0.002, b0=0.0004, mat=ring_mat, name="FX_S10_RingB")

    # (no physical kicker light any more: the crests catch the analytic overhead panel of the film shader,
    #  wet_stone.mat_wet_film(sky=FILM_SKY), which is soft and noise-free at 8 spp)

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
    g = (v1 - vB) / RAMP                       # the shot's (slow-mo) gravity, m/frame^2: the bounce obeys it too
    TILT0 = math.radians(1.6)                  # residual lean at touchdown: one side of the stand ring lands first
    RING = 0.0207                              # stand-ring radius (contact pivot), from the can base profile

    def lean(f):
        """Lean angle (rad) about the fall's tilt axis: residual tilt eases to TILT0 at touchdown, then a
        damped rock on the stand ring (the full can's slosh kills it in ~1 s)."""
        if f <= IMPACT_F:
            u = (f - s) / (IMPACT_F - s)
            return TILT0 + (math.radians(5.0) - TILT0) * (1 - u) ** 1.6
        t = f - IMPACT_F
        return TILT0 * math.cos(2 * math.pi * t / 8.0) * math.exp(-t / 5.5)

    # restitution hops after the slam (e = 0.25 then 0.25): hop 1 ~5 mm / ~4.6 frames, hop 2 sub-mm
    E_REST = 0.25
    hops = []; tc = float(IMPACT_F); vv = v1
    for _ in range(2):
        vv *= E_REST; T = 2 * vv / g
        hops.append((tc, vv, T)); tc += T
    SETTLE_F = tc                              # final touchdown (fractional frame)

    def height(f):
        """Base height above the podium top (m) at (fractional) frame f."""
        if f <= fB:
            u = (f - s) / (fB - s)
            return zA - (fB - s) * (v0 * u + 0.5 * (vB - v0) * u * u) - POD_H
        if f <= IMPACT_F:
            t = f - fB
            return zB - (vB * t + 0.5 * g * t * t) - POD_H
        for t0, vv_, T in hops:
            if t0 <= f < t0 + T:
                t = f - t0
                return vv_ * t - 0.5 * g * t * t
        return 0.0

    for f in range(s, IMPACT_F + 30):
        L_ = lean(f)
        u = min(1.0, (f - s) / (IMPACT_F - s))
        spin = rz0 - math.radians(70.0) * (1 - u) ** 2
        can.location = (0.0, 0.0, POD_H + max(0.0, height(f)) + RING * math.sin(abs(L_)))
        can.rotation_euler = (L_ * 0.6, -L_ * 0.8, spin)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    # sub-frame peaks of the hops (motion blur / no clipped arc)
    for t0, vv_, T in hops[:1]:
        fp = t0 + T / 2
        L_ = lean(fp)
        can.location = (0.0, 0.0, POD_H + height(fp) + RING * math.sin(abs(L_)))
        can.keyframe_insert("location", frame=fp)
    can.location = (0, 0, POD_H); can.rotation_euler = (0, 0, rz0)
    can.keyframe_insert("location", frame=e - 1); can.keyframe_insert("rotation_euler", frame=e - 1)
    lib.set_interp(can, "LINEAR")
    print(f"S10 bounce: v1={v1*1000:.1f} mm/f g={g*1000:.2f} mm/f2 hop1 h={hops[0][1]**2/(2*g)*1000:.1f} mm "
          f"T={hops[0][2]:.1f} f, settle f{SETTLE_F:.1f}")

    # contact meniscus: only while the can stands in the puddle (forms on the final touchdown)
    men = set_["meniscus"]
    for f, sc_, hide in ((s, 0.6, True), (math.ceil(SETTLE_F), 0.7, False), (math.ceil(SETTLE_F) + 3, 1.0, False)):
        men.hide_render = hide; men.keyframe_insert("hide_render", frame=f)
        men.scale = (1.0, 1.0, 0.75 * sc_); men.keyframe_insert("scale", frame=f)
    lib.set_interp(men, "CONSTANT", "hide_render")
    # contact occlusion in the stone follows the can height (none while it hangs above the podium)
    # (stone base colour + the contact line in the water mirror, wet_stone.mat_wet_film)
    for mat in (set_["podium"].active_material, film.active_material):
        cao = mat.node_tree.nodes["ContactAO"].outputs[0]
        for f in range(s, IMPACT_F + 12):
            cao.default_value = math.exp(-max(0.0, height(f)) / 0.003)
            cao.keyframe_insert("default_value", frame=f)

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
    # (wet film not a receiver either: its mirror drew the strip as flat white bars beside the can, f1251-1280)
    # phase 4b r2: a SHORT hot strip (3 x 14 cm, area / 4.6, radiance x ~2.3 -> 6 W) instead of the 3.5 x 55 cm
    # one, whose mirror image ran as an even full-height peach line down the left edge (f1270-1310): now a short
    # glint that travels round the can and breaks on the print
    # r2: and it now travels round the FRONT (az -125 -> -235, through the lens side) instead of round the back:
    # behind the can (|az| < 60) any source mirrors at the grazing edge, i.e. as the outline; in front its mirror
    # image crosses the face (0.46 R left -> centre -> 0.46 R right) as a travelling glint broken by the print
    # phase 4c: the sweep is DROPPED (P4C_S10['sweep'] = False). Even as a 3 x 14 cm source it mirrored as a ~8 mm wide
    # soft peach band (the band width is set by the print / metal roughness, not by the source size): travelling round
    # the front it washed over the MAC logo and the small print (f1290-1300). Tests at f1290 (960 px): a 3 x 3 cm source
    # high above (40 deg elevation, so only the curved shoulder could mirror it) still read as a soft peach blob on the
    # top of the print, not a glint. The light now comes from ONE short hard rim behind camera-right (P4C_EDGE).
    if P4C_S10["sweep"]:
        _piv, sweep = add_light_sweep(ctx, IMPACT_F + 18, e - 25, *P4B_SWEEP["az"], energy=P4B_SWEEP["energy"],
                                      size=P4B_SWEEP["size"], receivers=[ctx.body])
        # phase 4b: specular only. Its diffuse share lit the peach ink / frost edge-on and drew a soft peach outline
        # down the left side while it was behind the can (f1270-1310); a real swept strip only shows as a reflection
        sweep.visible_diffuse = False
    add_glint_light(ctx, "LGT_S10_Glint", (-0.16, -0.22, POD_H + 0.20), (0, 0, POD_H + 0.06), energy=1.0, size=0.03)

    # ---- phase 4 (items 23-24): big soft key upper-left, peach rims behind (also caught by the water on the can),
    # one long strip camera-right; focus on the label (not the can axis); a deeper, crisper wet top (f1300 note)
    cam_ref, tgt = (0.02, -0.90, cz), (0.0, 0.0, POD_H + 0.072)
    p4_rig(ctx, cam_ref, tgt, **P4_S10, rim_extra=[o for o in bpy.data.objects if o.name.startswith("FX_S10_Wet")])
    # phase 4b r2: while the sweep is up the kept rim drops to half, so the two peach sources never outline both
    # edges of the can at once
    rim = bpy.data.objects.get(P4C_EDGE["keep"])
    if rim is not None and P4C_S10["sweep"]:
        f0, f1 = IMPACT_F + 18, e - 25; fm = (f0 + f1) // 2; e0 = rim.data.energy
        for f, k in ((f0, 1.0), (f0 + (fm - f0) // 2, P4B_SWEEP["rim_dip"]), (f1 - (f1 - fm) // 2, P4B_SWEEP["rim_dip"]),
                     (f1, 1.0)):
            rim.data.energy = e0 * k; rim.data.keyframe_insert("energy", frame=f)
    cam.data.dof.aperture_fstop = P4_S10_FSTOP
    focus_front(ctx, cam, cam_ref, POD_H + 0.072)
    wet_read(**P4_S10_WET)


# phase 4b (peach rim): the two tall rim strips drew an even peach outline down both sides of the can (and their
# diffuse share lit the ink / beads edge-on). Shots 10 / 11 / 13: ONE small hard specular rim behind camera-right,
# a little further behind and lower (so the straight wall mirrors it), glossy only (s01.p4b_rim).
P4B_SWEEP = dict(size=(0.03, 0.14), energy=6.0, rim_dip=0.5, az=(-125, -235))
P4B_EDGE = dict(keep="LGT_Rim_Orange_R", off="LGT_Rim_Orange_L", shape="RECTANGLE", size=(0.035, 0.26), radiance=18.0)
# phase 4c (shot 10 only; shots 11 / 13 keep P4B_EDGE): the 3.5 x 26 cm rim at the can's height mirrored as an even
# full-height peach line down the right edge. A 2 x 5 cm source raised to ~24 deg (rims up 0.12 -> 0.45) is mirrored
# by the curved shoulder and only grazes the straight wall through the metal's roughness: a thin peach streak that is
# brightest at the shoulder and fades out down the edge (radiance 18 -> 30 so the streak keeps its punch)
P4C_EDGE = dict(P4B_EDGE, size=(0.02, 0.05), radiance=30.0)
P4C_S10 = dict(sweep=False)
P4_S10 = dict(key=dict(), rims=dict(gain=0.85, spread=0.5, up=0.45, edge=P4C_EDGE),    # 4b: up 0.12 (4: 0.35); 4c: 0.45
              strip=dict(side=0.9, front=0.6))
P4_S10_FSTOP = 5.6        # 85 mm at 0.77-0.98 m: f/4 left the label edge ~1.3 px soft at 960; f/5.6 keeps it < 1 px
P4_S10_WET = dict(under=0.60, near=(0.95, 0.55), near_r=(0.026, 0.090))
