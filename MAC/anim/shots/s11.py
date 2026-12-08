"""Shot 11 (f1410-1590, 0:47-0:53) "Turntable".

Same pearl podium + wet top as shot 10. The can (and podium, like a real turntable) turns a full
360 deg with ease in/out, ending back on the logo; glistening condensation + two drips sliding
down the body; a thin white strip light sweeps around the front so its long highlight slides
across the body from one edge to the other. 100 mm camera on a slow orbit arc + rise.
"""
import math

import bpy
from mathutils import Vector

import lib
from shots.s01 import add_glint_light, ldir, mat_water_drop, parent_to_can
from shots.s10 import POD_H, add_film_solidify, build_podium, can_condensation, closing_look

SHOT = dict(id=11)


def add_drip(ctx, name, deg, z0, z1, f0, f1, mat, seed=0):
    """Elongated water drop sliding down the label (CAN_Root space, so it turns with the can).
    Stick-slip timing: short stalls, then quicker runs."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0)
    d = bpy.context.active_object; d.name = name; d.data.shade_smooth()
    lib.link(d, mat); d.visible_shadow = False
    parent_to_can(ctx, d)
    n = ldir(deg)
    a = math.radians(deg)
    d.rotation_euler = (0, 0, a)                     # local Y of the drop -> radial direction
    d.scale = (0.0013, 0.0007, 0.0023)               # tangential, normal (flat), vertical (elongated)
    stops = [0.0, 0.18, 0.22, 0.55, 0.62, 1.0]       # fraction of travel
    times = [0.0, 0.25, 0.42, 0.62, 0.78, 1.0]       # fraction of time
    for fr, tr in zip(stops, times):
        f = int(round(f0 + (f1 - f0) * tr))
        z = z0 + (z1 - z0) * fr
        d.location = n * (lib.CAN_R + 0.0002) + Vector((0, 0, z))
        d.keyframe_insert("location", frame=f)
    return d


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[11]
    sc = ctx.sc
    closing_look(ctx)
    set_ = build_podium(ctx)
    pod, film = set_["podium"], set_["film"]
    add_film_solidify(film)

    can = ctx.can
    rz0 = can.rotation_euler.z
    can.location = (0, 0, POD_H)
    # glistening condensation (denser than shot 10: the can has chilled on the podium)
    can_condensation(ctx, seed=31, density=1.0, trails=16, name="FX_S11_Cond")
    wm = mat_water_drop("MAT_S11_Drip")
    add_drip(ctx, "FX_S11_Drip_A", -38.0, 0.112, 0.030, s + 10, e - 30, wm)
    add_drip(ctx, "FX_S11_Drip_B", 52.0, 0.100, 0.022, s + 40, e - 5, wm)

    # ---- turntable: can + podium turn 360 deg, ease in/out, start and end on the logo
    pod_rz = pod.rotation_euler.z
    for o, base in ((can, rz0), (pod, pod_rz)):
        lib.key(o, "rotation_euler", s, (0, 0, base))
        lib.key(o, "rotation_euler", e - 1, (0, 0, base + 2 * math.pi))
    for o in (can, pod):
        for fc in lib._fcurves(o.animation_data.action):
            if fc.data_path == "rotation_euler":
                for kp in fc.keyframe_points:      # gentle ease: long handles = slow start/finish
                    kp.handle_left_type = kp.handle_right_type = "FREE"
                k0, k1 = fc.keyframe_points[0], fc.keyframe_points[-1]
                span = k1.co[0] - k0.co[0]; dv = k1.co[1] - k0.co[1]
                k0.handle_right = (k0.co[0] + span * 0.30, k0.co[1] + dv * 0.12)
                k1.handle_left = (k1.co[0] - span * 0.30, k1.co[1] - dv * 0.12)

    # ---- camera: 100 mm, slow orbit arc (-8 -> +8 deg) with a gentle rise AND a slow push-in.
    # Opens a clear size step wider than shot 10's tight end frame (no jump cut: can ~55% of frame
    # height, podium in), ends tight on the logo (~80%) so shot 12's wide packshot cuts cleanly.
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=4.0)
    cam.data.clip_start = 0.05
    for f, az, D, cz, az_ in ((s, -8.0, 1.22, POD_H + 0.050, POD_H + 0.058),
                              (e - 1, 8.0, 0.86, POD_H + 0.085, POD_H + 0.072)):
        a = math.radians(az)
        cam.location = (D * math.sin(a), -D * math.cos(a), cz); cam.keyframe_insert("location", frame=f)
        aim.location = (0, 0, az_); aim.keyframe_insert("location", frame=f)
    for o in (cam, aim):                          # long, soft ease (same feel as the turntable)
        for fc in lib._fcurves(o.animation_data.action):
            k0, k1 = fc.keyframe_points[0], fc.keyframe_points[-1]
            for kp in (k0, k1):
                kp.handle_left_type = kp.handle_right_type = "FREE"
            span = k1.co[0] - k0.co[0]; dv = k1.co[1] - k0.co[1]
            k0.handle_right = (k0.co[0] + span * 0.30, k0.co[1] + dv * 0.15)
            k1.handle_left = (k1.co[0] - span * 0.30, k1.co[1] - dv * 0.15)

    # ---- strip highlight: a thin emissive strip that only GLOSSY rays see (no diffuse wash on the
    # label), orbiting through the FRONT (35 -> 325 deg from the back) so its long highlight slides
    # across the body, the chrome rims and every condensation bead.
    piv = bpy.data.objects.new("LGT_S11_Strip_Pivot", None); sc.collection.objects.link(piv)
    piv.location = (0, 0, POD_H + 0.068)
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    card = bpy.context.active_object; card.name = "LGT_S11_StripCard"
    card.scale = (0.016, 0.34, 1.0)
    card.parent = piv; card.location = (0, 0.42, 0)
    card.rotation_euler = (math.radians(90), 0, 0)          # plane normal -> -Y (toward the can), long side vertical
    lib.link(card, lib.mat_emit("MAT_S11_StripEmit", (1.0, 0.985, 0.97), 160.0))
    card.visible_camera = False; card.visible_diffuse = False; card.visible_shadow = False
    card.visible_transmission = False; card.visible_volume_scatter = False
    # (no light linking here: a linked emitter shows up BLACK in the floor's reflection)
    lib.key(piv, "rotation_euler", s + 10, (0, 0, math.radians(-35.0)))
    lib.key(piv, "rotation_euler", e - 10, (0, 0, math.radians(-325.0)))
    # fade by mixing to Transparent (an emitter at strength 0 still shows up BLACK in the glossy
    # floor reflection -> dark bar on the floor at the start / end of the shot)
    nt = card.active_material.node_tree
    emn = [n for n in nt.nodes if n.bl_idname == "ShaderNodeEmission"][0]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes["Material Output"]
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(emn.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    fac = mx.inputs["Fac"]
    for f, k in ((s + 10, 0.0), (s + 50, 1.0), (e - 50, 1.0), (e - 10, 0.0)):   # only lit while in front
        fac.default_value = k; fac.keyframe_insert("default_value", frame=f)
    # small hard glints so the beads sparkle as they turn through them
    gl = add_glint_light(ctx, "LGT_S11_GlintL", (-0.20, -0.30, POD_H + 0.22), (0, 0, POD_H + 0.07), energy=2.5, size=0.02)
    gr = add_glint_light(ctx, "LGT_S11_GlintR", (0.24, -0.18, POD_H + 0.12), (0, 0, POD_H + 0.07), energy=1.6, size=0.02)
    beads = bpy.data.collections.new("LGT_S11_Glint_Receivers")       # glints light the water only
    for o in bpy.data.objects:
        if o.name.startswith("FX_S11_"):
            beads.objects.link(o)
    for g in (gl, gr):
        g.light_linking.receiver_collection = beads
