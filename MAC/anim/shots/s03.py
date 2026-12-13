"""Shot 3 (f210-300, 0:07-0:10) "Tab opens, pssht".

85 mm, low 3/4 angle on the lid. The tab trembles, lifts by itself, the scored tear-drop panel snaps
down into the can at POP_F ("pssht"), and cold CO2 mist vents out of the opening: a fast rising jet,
then a heavier plume that settles back, rolls over the rim and slides down the sweating body.

Phase 3 (fix item 13):
  * the tab FLEXES (fx/tab_flex): riveted island stays down, the sheet bends across the hinge web, the
    arms bow under load and ring back elastically when the score lets go (no rigid hinge rotation)
  * the mist is a real VOLUME (fx/co2_mist): numpy smoke solve with the can as obstacle, negatively buoyant
    cold gas, advected wisp detail, self-shadowing Principled Volume (replaces the camera-facing cards)
  * macro continuity with shots 1/2: lid finish (fx/lid_macro), satin rivet, water-lens beads with the
    softbox window + finer rime (fx/print_lens), same flagging of the sub-mm beads as shot 1

Tab state at the end of the shot: body hinged up by TAB_OPEN (~66 deg) - shot 4 still poses the curve tab
rigidly at CAN_Tab.rotation_euler.x = TAB_OPEN.
"""
import math
import random

import bpy
from mathutils import Vector

import lib
from shots.s01 import (LID_Z, OPEN_Y, add_condensation, add_frost_shell, add_glint_light, key_socket,
                       mesh_from_arrays, new_obj, parent_to_can, scale_light, scale_lights, to_world,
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


def build(ctx):
    from fx import co2_mist, lid_macro, print_lens, splash_crown, tab_flex
    s, e, _ = lib.SHOT_TABLE[3]
    sc = ctx.sc
    last = e - 1
    world_transmission_taupe()
    sc.cycles.transparent_max_bounces = 64          # frost shell + bead films (not set by lib)
    sc.cycles.volume_biased = True                   # ray-marched mist: clean under OIDN at 8 spp (unbiased = grain)

    def lid_ex(x, y):
        if abs(x) < 0.0095 and -0.0075 < y < 0.0195:      # tab + rivet
            return True
        return abs(x) < 0.0085 and -0.0205 < y < -0.001    # tear-drop panel (it swings away)

    # ------------------------------------------------------------ macro look shared with shots 1/2
    # same exposure trim as shot 1 (the lid read blown-out peach/white at this low angle)
    scale_lights(ctx, 0.85)
    # the peach rims wash the lid pink at this low angle; the mist has its own peach back-light below
    scale_light("LGT_Rim_Orange_L", 0.5); scale_light("LGT_Rim_Orange_R", 0.5)
    lid_macro.lid_finish()                           # seam tooling lines, the score hairline, micro scratches
    rv = bpy.data.objects.get("CAN_Rivet")
    if rv is not None:                               # satin staked rivet (shot 1), not a mirror bead
        rm = bpy.data.materials.new("MAT_S3_Rivet"); rm.use_nodes = True
        rb = rm.node_tree.nodes["Principled BSDF"]
        rb.inputs["Base Color"].default_value = (0.80, 0.81, 0.82, 1); rb.inputs["Metallic"].default_value = 1.0
        rb.inputs["Roughness"].default_value = 0.25
        rv.material_slots[0].material = rm

    # camera direction in CAN_Root space: from local -X, 22 deg toward -Y (opening a bit toward us)
    cdir_l = Vector((-math.cos(math.radians(22)), -math.sin(math.radians(22)), 0.0))
    cdir = (to_world(ctx, cdir_l) - to_world(ctx, (0, 0, 0))).normalized()
    side = Vector((-cdir.y, cdir.x, 0.0))
    # water-lens beads with the macro softbox 'window' (shot 2), sub-mm class flagged like shot 1
    win = dict(direction=cdir * 0.17 - side * 0.05 + Vector((0, 0, 0.20)), half=(0.30, 0.21), radiance=150.0)
    bead = print_lens.mat_water_bead("MAT_S3_WaterBead", rim_amt=0.7, shade_top=0.95, caustic_bot=1.35,
                                     skin_rough=0.06, window=win)
    bead_s = print_lens.mat_water_bead("MAT_S3_WaterBeadSmall", rim_amt=0.85, shade_top=0.95, caustic_bot=1.35,
                                       skin_rough=0.06, window=dict(win, radiance=40.0))
    splash_crown.lens_tint(bead_s, core=0.74, edge=0.30)
    splash_crown.bead_flagged(bead_s)
    for o in add_condensation(ctx, seed=11, lid_exclude=lid_ex, lid_density=1.0):
        lib.link(o, bead_s if o.name.endswith("_Small") else bead)
    frost = add_frost_shell(ctx, clear_keys=[(s, 1.35)], haze=0.08)   # frost already melted back in shot 2
    print_lens.clear_frost_under_water(frost)
    print_lens.frost_rime_fine(frost)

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
    # the nose loads the score (panel dips a hair), then the panel tears free and swings down into the can
    for f, a in [(s + 19, 0.0), (POP_F - 1, 0.035), (POP_F, 0.12), (POP_F + 2, 0.75), (POP_F + 4, 1.35),
                 (POP_F + 6, 1.45)]:
        flap.rotation_euler = (a, 0, 0); flap.keyframe_insert("rotation_euler", frame=f)
    lib.show_between(flap, s, POP_F + 7)

    # ------------------------------------------------------------ tab: tremble -> load (flex) -> pop -> ring
    ftab, fmd = tab_flex.make_flex_tab(ctx)
    rest = ftab.rotation_euler.x                       # = TAB_REST in every shot; the island stays riveted
    rnd = random.Random(3)
    A = [(s, 0.0), (s + 8, 0.0)]
    Bf = [(s, 0.0), (s + 8, 0.0)]
    for f in range(s + 9, s + 18):                     # nervous tremble: the arm flutters as well as lifting
        A.append((f, 0.012 + rnd.uniform(-0.012, 0.012)))
        Bf.append((f, rnd.uniform(-0.012, 0.012)))
    # body angle about the hinge (total = rest + A); same beats as the old rigid lever
    A += [(s + 19, 0.03), (POP_F - 6, 0.30 - rest), (POP_F - 1, 0.42 - rest),
          (POP_F + 2, 0.95 - rest), (POP_F + 5, 1.24 - rest), (POP_F + 9, 1.10 - rest), (POP_F + 14, 1.17 - rest),
          (POP_F + 20, TAB_OPEN - rest), (last, TAB_OPEN - rest)]
    # finger arm curls up under the load, whips back past straight when the score lets go, rings out
    Bf += [(s + 19, 0.0), (POP_F - 6, 0.06), (POP_F - 1, 0.10), (POP_F, 0.10), (POP_F + 1, -0.07),
           (POP_F + 3, 0.04), (POP_F + 5, -0.02), (POP_F + 8, 0.008), (POP_F + 11, 0.0), (last, 0.0)]
    # nose held down by the score (nose arm bent back) until it ruptures, then snaps through
    Bn = [(s, 0.0), (s + 19, 0.0), (POP_F - 6, 0.12), (POP_F - 1, 0.20), (POP_F, 0.20), (POP_F + 1, -0.06),
          (POP_F + 2, 0.03), (POP_F + 4, -0.012), (POP_F + 6, 0.0), (last, 0.0)]
    tab_flex.key_flex(ftab, fmd, "A", A)
    tab_flex.key_flex(ftab, fmd, "Bf", Bf)
    tab_flex.key_flex(ftab, fmd, "Bn", Bn)

    # ------------------------------------------------------------ camera: 85 mm low 3/4 on the lid
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=5.6)
    cam.data.clip_start = 0.01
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

    # ------------------------------------------------------------ CO2 mist: real volume (fx/co2_mist)
    mist = co2_mist.add_mist(ctx, density=MIST_DENSITY, color=MIST_COLOR, anisotropy=0.45, show_from=POP_F)
    mist.hide_viewport = True                         # read from the bake at render only

    # ------------------------------------------------------------ peach/orange back-light for the mist
    # kept just above lid level behind the can: lights the mist from behind without mirroring in the lid
    back = to_world(ctx, (0, -0.004, LID_Z)) - cdir * 0.16 + Vector((0, 0, 0.012))
    bl = add_glint_light(ctx, "LGT_S3_Back", back, to_world(ctx, (0, -0.006, LID_Z + 0.02)),
                         energy=1.0, size=0.05, color=(1.0, 0.72, 0.56))
    for f, en in [(s, 0.7), (POP_F - 1, 0.8), (POP_F + 1, 1.6), (POP_F + 8, 1.2), (last, 1.0)]:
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


MIST_DENSITY = 260.0                 # extinction per metre at visual density 1 (sim d ** 0.55)
MIST_COLOR = (0.93, 0.94, 0.96)      # cold condensate: a touch cool against the warm set, not peach powder
