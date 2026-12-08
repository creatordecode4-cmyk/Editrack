"""Shot 3 (f210-300, 0:07-0:10) "Tab opens, pssht".

85 mm, low 3/4 angle on the lid. The tab trembles, lifts by itself (lever about the rivet), the
scored tear-drop panel snaps down into the can at POP_F ("pssht"), and a cold CO2 fog puff
bursts out of the opening: a fast rising jet, then a heavier plume that rolls over the rim and
slides down the sweating body. Peach/orange back-light makes the fog glow.

Tab state at the end of the shot: CAN_Tab.rotation_euler.x = TAB_OPEN (opened, ~66 deg).
"""
import math
import random

import bpy
from mathutils import Vector

import lib
from shots.s01 import (LID_Z, OPEN_Y, add_condensation, add_frost_shell, add_glint_light, key_socket,
                       mat_bead_fast, mesh_from_arrays, new_obj, parent_to_can, scale_light, to_world,
                       world_transmission_taupe)

SHOT = dict(id=3)

POP_F = 243
TAB_REST = 0.052
TAB_OPEN = 1.15


def _teardrop(n=48, y_narrow=-0.0026, y_wide=-0.0186, w=0.0062):
    """Tear-drop outline of the scored opening (CAN_Root xy), narrow end toward the rivet."""
    pts = []
    L = y_narrow - y_wide
    for i in range(n):
        t = 2 * math.pi * i / n
        # egg curve: x = w*sin(t)*(0.55+0.45*(1-cos t)/2 ...), y from narrow (t=0) to wide (t=pi)
        u = (1 - math.cos(t)) / 2                      # 0 at narrow end, 1 at wide end
        x = w * math.sin(t) * (0.35 + 0.65 * u ** 0.6)
        y = y_narrow - L * u
        pts.append((x, y))
    return pts


def _flat_poly(name, pts, z, pivot_y=None):
    """Flat n-gon (fan-triangulated) at height z; optional pivot (origin) at y=pivot_y."""
    import numpy as np
    py = pivot_y if pivot_y is not None else 0.0
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    V = [(cx, cy - py, 0.0)] + [(x, y - py, 0.0) for x, y in pts]
    F = [(0, 1 + i, 1 + (i + 1) % len(pts)) for i in range(len(pts))]
    me = mesh_from_arrays(name, np.array(V), np.array(F))
    return me, (0.0, py, z)


def mat_puff_card(name, seed=0.0, color=(0.97, 0.955, 0.94)):
    """Soft round wisp for a camera-facing card: noise alpha * radial falloff * Opacity (animated)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed, seed * 0.7, 0)
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.4; nz.inputs["Detail"].default_value = 4.0
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.9
    key_socket(nz.inputs["W"], 0, seed); key_socket(nz.inputs["W"], 400, seed + 4.0)
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    sh = N.new("ShaderNodeMapRange"); sh.inputs["From Min"].default_value = 0.40
    sh.inputs["From Max"].default_value = 0.80; sh.interpolation_type = "SMOOTHSTEP"
    L.new(nz.outputs["Fac"], sh.inputs["Value"])
    # radial falloff (object xy), distorted by the noise so the outline is ragged
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    dl = N.new("ShaderNodeMath"); dl.operation = "MULTIPLY_ADD"; dl.inputs[1].default_value = -0.55
    L.new(nz.outputs["Fac"], dl.inputs[0]); L.new(ln.outputs["Value"], dl.inputs[2])
    fo = N.new("ShaderNodeMapRange"); fo.inputs["From Min"].default_value = 0.55
    fo.inputs["From Max"].default_value = -0.15; fo.interpolation_type = "SMOOTHSTEP"
    L.new(dl.outputs[0], fo.inputs["Value"])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY"; L.new(sh.outputs["Result"], a.inputs[0]); L.new(fo.outputs["Result"], a.inputs[1])
    # fade out where the card dips below the lid inside the rim (fog comes out of the hole softly)
    geo = N.new("ShaderNodeNewGeometry")
    sp = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Position"], sp.inputs[0])
    zf = N.new("ShaderNodeMapRange"); zf.inputs["From Min"].default_value = LID_Z - 0.0002
    zf.inputs["From Max"].default_value = LID_Z + 0.0008; zf.interpolation_type = "SMOOTHSTEP"
    L.new(sp.outputs["Z"], zf.inputs["Value"])
    cxy = N.new("ShaderNodeCombineXYZ"); L.new(sp.outputs["X"], cxy.inputs["X"]); L.new(sp.outputs["Y"], cxy.inputs["Y"])
    rl = N.new("ShaderNodeVectorMath"); rl.operation = "LENGTH"; L.new(cxy.outputs[0], rl.inputs[0])
    rf = N.new("ShaderNodeMapRange"); rf.inputs["From Min"].default_value = 0.0262
    rf.inputs["From Max"].default_value = 0.0285; rf.interpolation_type = "SMOOTHSTEP"
    L.new(rl.outputs["Value"], rf.inputs["Value"])
    keep = N.new("ShaderNodeMath"); keep.operation = "MAXIMUM"
    L.new(zf.outputs["Result"], keep.inputs[0]); L.new(rf.outputs["Result"], keep.inputs[1])
    a1 = N.new("ShaderNodeMath"); a1.operation = "MULTIPLY"; L.new(a.outputs[0], a1.inputs[0]); L.new(keep.outputs[0], a1.inputs[1])
    a = a1
    op = N.new("ShaderNodeValue"); op.name = "Opacity"; op.outputs[0].default_value = 1.0
    a2 = N.new("ShaderNodeMath"); a2.operation = "MULTIPLY"; L.new(a.outputs[0], a2.inputs[0]); L.new(op.outputs[0], a2.inputs[1])
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (*color, 1)
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (*color, 1)
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.6
    L.new(df.outputs[0], mx.inputs[1]); L.new(tl.outputs[0], mx.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mf = N.new("ShaderNodeMixShader"); L.new(a2.outputs[0], mf.inputs[0])
    L.new(tr.outputs[0], mf.inputs[1]); L.new(mx.outputs[0], mf.inputs[2])
    L.new(mf.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[3]
    sc = ctx.sc
    last = e - 1
    world_transmission_taupe()
    sc.cycles.transparent_max_bounces = 64          # stacked fog cards + frost shell (not set by lib)

    def lid_ex(x, y):
        if abs(x) < 0.0095 and -0.0075 < y < 0.0195:      # tab + rivet
            return True
        return abs(x) < 0.0085 and -0.0205 < y < -0.001    # tear-drop panel (it swings away)

    beads = add_condensation(ctx, seed=11, lid_exclude=lid_ex, lid_density=1.0)
    fast = mat_bead_fast("MAT_S3_Bead")             # same animatic bead shader as shot 2 (reads at 8 spp)
    for o in beads:
        lib.link(o, fast)
    # the peach rims wash the lid pink at this low angle; the fog has its own peach back-light below
    scale_light("LGT_Rim_Orange_L", 0.5); scale_light("LGT_Rim_Orange_R", 0.5)
    add_frost_shell(ctx, clear_keys=[(s, 1.35)], haze=0.08)   # frost already melted back in shot 2

    # ------------------------------------------------------------ opening: dark gap + swinging panel
    td = _teardrop()
    hole_me, hole_loc = _flat_poly("FX_S3_Hole", [(x * 0.97, y) for x, y in td], LID_Z + 0.00006)
    hole = new_obj(ctx, "FX_S3_Hole", hole_me); parent_to_can(ctx, hole); hole.location = hole_loc
    # inside the can: dark amber drink surface a few mm down (glossy, catches the back-light)
    lib.link(hole, lib.mat_simple("MAT_S3_Inside", (0.05, 0.018, 0.006), rough=0.12))
    lib.show_between(hole, POP_F, e + 1)

    flap_me, flap_loc = _flat_poly("FX_S3_Flap", td, LID_Z + 0.00012, pivot_y=-0.0026)
    flap = new_obj(ctx, "FX_S3_Flap", flap_me); parent_to_can(ctx, flap); flap.location = flap_loc
    lib.link(flap, bpy.data.materials["MAT_Alu_Lid"])
    # hinge at the rivet end: swings down into the can (+X rotation sends -Y end downward)
    for f, a in [(POP_F - 1, 0.0), (POP_F, 0.10), (POP_F + 2, 0.75), (POP_F + 4, 1.35), (POP_F + 6, 1.45)]:
        flap.rotation_euler = (a, 0, 0); flap.keyframe_insert("rotation_euler", frame=f)
    lib.show_between(flap, POP_F - 1, POP_F + 7)

    # ------------------------------------------------------------ tab: tremble -> lift -> pop -> settle
    tab = ctx.tab
    tab.animation_data_clear()
    rnd = random.Random(3)
    seq = [(s, TAB_REST), (s + 8, TAB_REST)]
    for f in range(s + 9, s + 18):                                   # nervous tremble
        seq.append((f, TAB_REST + 0.012 + rnd.uniform(-0.012, 0.012)))
    seq += [(s + 19, TAB_REST + 0.03), (POP_F - 6, 0.30), (POP_F - 1, 0.42),   # lever loads up
            (POP_F + 2, 0.95), (POP_F + 5, 1.24), (POP_F + 9, 1.10), (POP_F + 14, 1.17),
            (POP_F + 20, TAB_OPEN), (last, TAB_OPEN)]
    for f, a in seq:
        tab.rotation_euler.x = a
        tab.keyframe_insert("rotation_euler", index=0, frame=f)

    # ------------------------------------------------------------ CO2 fog: a burst of camera-facing puff cards
    # (cheap stand-in for volumes: wispy noise alpha, translucent so the peach back-light glows through)
    # Each puff is born at the opening, rises, expands, slows and thins; later ones are heavier and
    # roll over the near rim and slide down the can (cold fog sinks). Together they read as one plume.
    rnd = random.Random(21)
    R_rim = 0.0255
    # (birth offset, kind)  burst = pssht jet, stream = keeps the plume rooted in the hole,
    # spill = heavy cold fog rolling over the near rim and sliding down the body
    # jet = the 'pssht' itself: small dense stretched puffs shot straight up out of the hole in ~6 frames
    plan = ([(d, "jet") for d in (0, 0, 1, 1, 2)] +
            [(d, "burst") for d in (0, 0, 1, 2, 3, 5, 6)] +
            [(d, "stream") for d in (5, 8, 11, 14, 18, 22, 27, 32, 38, 44)] +
            [(d, "spill") for d in (3, 7, 12, 17, 23, 30)])
    for k, (db, kind) in enumerate(plan):
        born = POP_F + db
        bpy.ops.mesh.primitive_plane_add(size=2.0)
        o = bpy.context.active_object; o.name = f"FX_S3_Fog{k:02d}"
        parent_to_can(ctx, o)
        c = o.constraints.new("TRACK_TO"); c.target = ctx.cam; c.track_axis = "TRACK_Z"; c.up_axis = "UP_Y"
        m = mat_puff_card(f"MAT_S3_Fog{k:02d}", seed=k * 1.7)
        lib.link(o, m)
        op = m.node_tree.nodes["Opacity"].outputs[0]
        x, y = rnd.uniform(-0.0012, 0.0012), OPEN_Y + rnd.uniform(-0.0015, 0.0015)
        z = LID_Z + 0.001
        if kind == "jet":
            vz, grow, peak, life = 0.0026 * rnd.uniform(0.85, 1.15), 0.00045, 2.4, 18.0
            vx, vy = rnd.uniform(-0.00015, 0.00015), rnd.uniform(-0.0002, 0.0001)
        elif kind == "burst":
            vz, grow, peak, life = 0.00085 * rnd.uniform(0.8, 1.25), 0.0011, 1.9, 34.0
            vx, vy = rnd.uniform(-0.0002, 0.0002), rnd.uniform(-0.00025, 0.0001)
        elif kind == "stream":
            vz, grow, peak, life = 0.00045 * rnd.uniform(0.8, 1.2), 0.0005, 1.3, 30.0
            vx, vy = rnd.uniform(-0.0001, 0.0001), rnd.uniform(-0.0001, 0.00005)
        else:
            vz, grow, peak, life = 0.00025, 0.0006, 1.5, 44.0
            vx, vy = rnd.uniform(-0.00012, 0.00012), -0.0011 * rnd.uniform(0.8, 1.1)
        rad = 0.0009 if kind == "jet" else 0.0012
        f = born
        while f <= e + 1:
            t = f - born
            if kind == "spill":
                # keep the card centre outside the can once over the rim
                rr = math.hypot(x, y)
                cz = z + rad * 0.45
                if rr > R_rim - 0.001:
                    d = Vector((x, y)).normalized() * max(rr, R_rim + rad * 0.5)
                    o.location = (d.x, d.y, cz)
                else:
                    o.location = (x, y, cz)
            else:
                o.location = (x, y, z + rad * 0.8)
            if kind == "jet":
                sq = 1.3 + 1.6 * math.exp(-t / 5.0)              # stretched streak that relaxes into a puff
            else:
                sq = 1.3 if kind == "burst" else (1.1 if kind == "stream" else 0.85)
            o.scale = (rad * 1.15, rad * 1.15 * sq, 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
            key_socket(op, f, peak * max(0.0, 1.0 - t / life) ** 1.3 * min(1.0, (t + 1) / 1.5))
            for _ in range(1):                                  # one physics step per frame (keys every frame)
                x += vx; y += vy; z += vz
                vz *= (0.86 if kind == "jet" else 0.93); vx *= 0.96
                rad += grow * (0.95 ** t)
                if kind == "spill":
                    rr = math.hypot(x, y)
                    if rr > R_rim - 0.002:                       # over the rim: sink along the body
                        vy *= 0.7
                        vz = max(vz - 0.00012, -0.0009)
            f += 1
        o.visible_shadow = False
        lib.show_between(o, born, e + 2)

    # ------------------------------------------------------------ camera: 85 mm low 3/4 on the lid
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=5.6)
    cam.data.clip_start = 0.01
    # camera direction in CAN_Root space: from local -X, 22 deg toward -Y (opening a bit toward us)
    cdir_l = Vector((-math.cos(math.radians(22)), -math.sin(math.radians(22)), 0.0))
    cdir = (to_world(ctx, cdir_l) - to_world(ctx, (0, 0, 0))).normalized()
    centre = to_world(ctx, (0, -0.004, LID_Z))
    el = math.radians(17.0)

    def cam_at(f, dist, aim_dz):
        cam.location = centre + (cdir * math.cos(el) + Vector((0, 0, math.sin(el)))) * dist
        aim.location = centre + Vector((0, 0, aim_dz))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)

    cam_at(s, 0.19, 0.006)
    cam_at(POP_F - 2, 0.168, 0.007)                 # slow creep in while the tab loads up
    cam_at(last, 0.158, 0.012)                      # drift up with the plume
    # pop jolt: restricted-range noise on the existing location curves (no extra keys)
    for fc in lib._fcurves(cam.animation_data.action):
        if fc.data_path == "location":
            m = fc.modifiers.new("NOISE"); m.strength = 0.0012; m.scale = 1.5
            m.phase = 11 + fc.array_index * 13
            m.use_restricted_range = True; m.frame_start = POP_F; m.frame_end = POP_F + 6
            m.blend_in = 0.5; m.blend_out = 3

    # ------------------------------------------------------------ peach/orange back-light for the fog
    # kept just above lid level behind the can: lights the fog from behind without mirroring in the lid
    back = to_world(ctx, (0, -0.004, LID_Z)) - cdir * 0.16 + Vector((0, 0, 0.012))
    bl = add_glint_light(ctx, "LGT_S3_Back", back, to_world(ctx, (0, -0.006, LID_Z + 0.02)),
                         energy=1.0, size=0.05, color=lib.PEACH)
    for f, en in [(s, 0.7), (POP_F - 1, 0.8), (POP_F + 1, 2.0), (POP_F + 8, 1.3), (last, 1.1)]:
        bl.data.energy = en; bl.data.keyframe_insert("energy", frame=f)
    add_glint_light(ctx, "LGT_S3_BackAmber", back + (cdir.cross(Vector((0, 0, 1)))) * 0.09,
                    to_world(ctx, (0, -0.01, LID_Z + 0.015)), energy=0.6, size=0.05, color=lib.AMBER)
    add_glint_light(ctx, "LGT_S3_Glint", centre + cdir * 0.12 + Vector((0, 0, 0.2)), centre, energy=0.6, size=0.02)

    # ------------------------------------------------------------ warm-taupe backdrop (client: no dark colour)
    # at 17 deg down the whole background is studio floor 0.4-1 m behind the can, which the base rig
    # leaves near-charcoal. A big soft warm wash on that floor (diffuse only: invisible to glossy so the
    # chrome lid / opening keep their contrast) lifts it to the approved mid warm-taupe.
    fl = Vector((centre.x, centre.y, 0.0)) - cdir * 0.55
    wash = add_glint_light(ctx, "LGT_S3_FloorWash", centre - cdir * 0.75 + Vector((0, 0, 0.27)), fl,
                           energy=8.0, size=0.6, color=(1.0, 0.80, 0.68))
    wash.visible_glossy = False
