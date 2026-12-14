"""Shot 3 (f210-300, 0:07-0:10) "Tab opens, pssht".

85 mm, low 3/4 angle on the lid. The tab trembles, lifts by itself, the scored tear-drop panel snaps
down into the can at POP_F ("pssht"), and cold CO2 mist vents out of the opening: a fast rising jet that
mushrooms into a billowing cloud drifting up and to camera-right, then lingers and thins out.

Phase 3 (fix item 13):
  * the tab FLEXES (fx/tab_flex): riveted island stays down, the sheet bends across the hinge web, the
    arms bow under load and ring back elastically when the score lets go (no rigid hinge rotation)
  * the mist: option A2 (client) - the phase-2 camera-facing puff-card burst is back (c129b8b: same plan,
    timing, drift and growth, born in the tear-drop opening), recoloured cold off-white / light grey: every studio
    light skips the cards (light-linking exclusions) and two light-linked neutral-white fog lights of their own
    (back-light through the translucent cards, key from above camera-left) replace the peach glow; they stay low
    while the young puffs are dense (no clipped puffball) and rise as the plume thins (body to f300); grey
    bellies, a thin-veil extinction on the front-most card only (fringes greyer over the warm set without a blue
    core), finer torn outlines, and a thin tail so the cloud lingers and thins to f300. (The volumetric fx/co2_mist puff cloud of option A is no longer used.)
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
    from fx import lid_macro, print_lens, splash_crown, tab_flex
    s, e, _ = lib.SHOT_TABLE[3]
    sc = ctx.sc
    last = e - 1
    world_transmission_taupe()
    sc.cycles.transparent_max_bounces = 64          # stacked fog cards + frost shell + bead films (not set by lib)

    def lid_ex(x, y):
        if abs(x) < 0.0095 and -0.0075 < y < 0.0195:      # tab + rivet
            return True
        return abs(x) < 0.0085 and -0.0205 < y < -0.001    # tear-drop panel (it swings away)

    # ------------------------------------------------------------ macro look shared with shots 1/2
    # same exposure trim as shot 1 (the lid read blown-out peach/white at this low angle)
    scale_lights(ctx, 0.85)
    # the peach rims wash the lid pink at this low angle (the fog cards skip them, see the fog lights below)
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
    # (critic r2: 0.06-0.10 rad did not read at 85 mm; the tab is seen near face-on, so ~0.28 rad bow, -0.15 whip-through)
    Bf += [(s + 19, 0.0), (POP_F - 6, 0.14), (POP_F - 1, 0.28), (POP_F, 0.29), (POP_F + 1, -0.15),
           (POP_F + 3, 0.07), (POP_F + 5, -0.03), (POP_F + 7, 0.012), (POP_F + 10, 0.0), (last, 0.0)]
    # nose held down by the score (nose arm bent back) until it ruptures, then snaps through
    Bn = [(s, 0.0), (s + 19, 0.0), (POP_F - 6, 0.16), (POP_F - 1, 0.28), (POP_F, 0.28), (POP_F + 1, -0.10),
          (POP_F + 2, 0.04), (POP_F + 4, -0.015), (POP_F + 6, 0.0), (last, 0.0)]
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

    # ------------------------------------------------------------ CO2 fog: a burst of camera-facing puff cards
    # Option A2 (client): the big billowing plume of phase 2 is back, as the phase-2 puff cards (same plan,
    # timing, drift and growth), recoloured cold off-white / light grey. Each puff is born in the tear-drop
    # opening (OPEN_Y, unchanged since phase 2), rises, expands, slows and thins; later ones are heavier and roll
    # over the near rim and slide down the can (cold fog sinks). Together they read as one plume.
    fog = add_fog_cards(ctx, cam)

    # ------------------------------------------------------------ back-lights (lid / opening; the fog skips them, see below)
    # kept just above lid level behind the can: lights the lid from behind without mirroring in it
    back = to_world(ctx, (0, -0.004, LID_Z)) - cdir * 0.16 + Vector((0, 0, 0.012))
    bl = add_glint_light(ctx, "LGT_S3_Back", back, to_world(ctx, (0, -0.006, LID_Z + 0.02)),
                         energy=1.0, size=0.05, color=(1.0, 0.90, 0.82))
    for f, en in [(s, 0.7), (POP_F - 1, 0.8), (POP_F + 1, 1.0), (POP_F + 8, 0.9), (last, 0.8)]:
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

    # ------------------------------------------------------------ the condensate's own lights (fog cards only)
    # In phase 2 the peach/amber back-lights and the warm floor wash glowed through the translucent cards: that
    # is what made the fog peach. Every studio light now skips the cards (one exclusion collection per light;
    # the background adds its own exclusions to those collections later) and the fog is lit by two
    # light-linked lights of its own: a neutral-white back-light in the old peach back-light's place (the
    # translucent glow that made the old plume dramatic) and a neutral key from high above camera-left (lit tops).
    fcol = bpy.data.collections.new("S3_FogOnly")
    for o in fog:
        fcol.objects.link(o)
    for lo in [o for o in bpy.data.objects if o.type == "LIGHT"]:
        rc = lo.light_linking.receiver_collection
        if rc is None:
            rc = bpy.data.collections.new("S3_NoFog_" + lo.name)
            lo.light_linking.receiver_collection = rc
        for o in fog:
            if rc.objects.get(o.name) is None:          # shared receiver sets (e.g. LL_Can_Only) once only
                rc.objects.link(o)
            rc.collection_objects[list(rc.objects).index(o)].light_linking.link_state = "EXCLUDE"
    mb = add_glint_light(ctx, "LGT_S3_FogBack", back + Vector((0, 0, 0.01)), to_world(ctx, (0, -0.006, LID_Z + 0.02)),
                         energy=FOG_BACK, size=0.06, color=FOG_BACK_COL)
    # no flash at the pop (it blew the young dense puffs out to clipped white); instead the fog lights rise as
    # the plume thins (POP_F+12 -> +27), so the older, thinner cloud keeps the body and contrast of phase 2
    for f, en in [(s, FOG_BACK), (POP_F + FOG_RAMP[0], FOG_BACK), (POP_F + FOG_RAMP[1], FOG_BACK * FOG_LATE), (last, FOG_BACK * FOG_LATE)]:
        mb.data.energy = en; mb.data.keyframe_insert("energy", frame=f)
    left_l = Vector((math.sin(math.radians(22)), -math.cos(math.radians(22)), 0.0)) * -1.0
    kdir = (cdir_l * 0.45 + left_l * 0.9).normalized()
    kel = math.radians(FOG_KEY_EL)
    kpos_l = Vector((0, -0.012, LID_Z + 0.012)) + (kdir * math.cos(kel) + Vector((0, 0, math.sin(kel)))) * 0.22
    key = add_glint_light(ctx, "LGT_S3_FogKey", to_world(ctx, kpos_l), to_world(ctx, (0, -0.012, LID_Z + 0.012)),
                          energy=FOG_KEY, size=0.10, color=FOG_KEY_COL)
    for f, en in [(s, FOG_KEY), (POP_F + FOG_RAMP[0], FOG_KEY), (POP_F + FOG_RAMP[1], FOG_KEY * FOG_LATE), (last, FOG_KEY * FOG_LATE)]:
        key.data.energy = en; key.data.keyframe_insert("energy", frame=f)
    for lo in (mb, key):
        lo.light_linking.receiver_collection = fcol
        lo.visible_glossy = False
    p4b_neutral_lid()


# phase 4b (lid colour only, mist untouched): shot 1 reads the lid as neutral aluminium, shot 3 still washed it
# peach / pink. Render tests (f225 / f270): the wash is the two peach rims (mirrored by the flat lid at this
# 17 deg angle) plus the amber and warm back glints. Those three lights now skip the can, lid, tab, rivet, flap,
# beads and frost (EXCLUDE entries added to the per-light receiver sets that already exclude the fog cards; the
# rims are can-only, so they are simply off). Nothing else changes: the fog cards, their materials, their two
# lights and their light linking, the timing, POP_F and the camera are as locked (A2); the floor / set keep
# every light. The lid then shows the neutral key / top / strip, like shot 1, and the tab its own anodised peach.
P4B_LID_OFF = ("LGT_S3_Back", "LGT_S3_BackAmber")
# r2 (lid panel near-clipped at f250-270): per-light test at f270 (crop 220-760 x 180-460, 960 px): the panel's
# clipped pixels are the key softbox's mirror image (3.3 % clipped with it, 0.25 % without). The key keeps lighting
# everything else as before; the can / lid / tab get a can-only twin at this fraction of it
P4B_LID_KEY = 0.7


def p4b_neutral_lid():
    can = [o for o in bpy.data.objects if o.name.startswith(("CAN_", "FX_S3_TabFlex", "FX_S3_Flap",
                                                                "FX_Condensation", "FX_FrostShell")) and o.type != "EMPTY"]
    for nm in ("LGT_Rim_Orange_L", "LGT_Rim_Orange_R"):
        lo = bpy.data.objects.get(nm)
        if lo is not None:                       # can-only receivers (LL_Can_Only): off = off the can only
            lo.data.energy = 0.0
    for nm in P4B_LID_OFF:
        lo = bpy.data.objects.get(nm)
        if lo is None:
            continue
        rc = lo.light_linking.receiver_collection
        if rc is None:
            rc = bpy.data.collections.new("S3_NoCan_" + nm)
            lo.light_linking.receiver_collection = rc
        for o in can:
            if rc.objects.get(o.name) is None:
                rc.objects.link(o)
            rc.collection_objects[list(rc.objects).index(o)].light_linking.link_state = "EXCLUDE"
    key = bpy.data.objects.get("LGT_Key_Softbox")
    if key is not None and key.light_linking.receiver_collection is not None:
        rc = key.light_linking.receiver_collection
        for o in can:
            if rc.objects.get(o.name) is None:
                rc.objects.link(o)
            rc.collection_objects[list(rc.objects).index(o)].light_linking.link_state = "EXCLUDE"
        d2 = key.data.copy()
        if d2.animation_data:
            d2.animation_data_clear()
        d2.energy = key.data.energy * P4B_LID_KEY
        tw = bpy.data.objects.new("LGT_Key_Softbox_Can", d2); bpy.context.scene.collection.objects.link(tw)
        for a in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission",
                  "visible_volume_scatter"):
            setattr(tw, a, getattr(key, a))
        c = tw.constraints.new("COPY_TRANSFORMS"); c.target = key
        cc = bpy.data.collections.new("S3_KeyCanOnly")
        for o in can:
            cc.objects.link(o)
        tw.light_linking.receiver_collection = cc


# stream (rooted column) birth offsets after POP_F: phase 2 started it at +5; +0/+1/+3 root the jet in the opening
STREAM_D = (0, 0, 1, 2, 3, 5, 8, 11, 14, 18, 22, 27, 32, 38, 44)
LINGER = dict(burst=(0.28, 70.0), stream=(0.12, 60.0))   # (tail opacity x peak, tail length in frames)
FOG_KEY = 0.8                         # W, light-linked neutral key on the fog cards only (rig is macro-scaled)
FOG_KEY_EL = 70.0                     # deg above the lid: lit tops
FOG_KEY_COL = (1.0, 1.0, 1.0)
FOG_BACK = 0.45                       # W, light-linked back-light through the translucent cards (was peach)
FOG_BACK_COL = (1.0, 1.0, 1.0)
FOG_LATE = 1.6                        # fog-light gain once the plume has thinned
FOG_CULL = 0.03                       # opacity under which a card is no longer rendered
FOG_RAMP = (12, 27)                   # frames after POP_F: start / end of that rise
FOG_COL = (0.86, 0.86, 0.865)          # card albedo, lit tops: off-white (phase 2: 0.97, 0.955, 0.94)
FOG_UNDER = (0.57, 0.57, 0.58)        # card albedo, bellies: neutral self-shadow grey at the bottom of each puff
# chromatic extinction of the thin veils (see mat_puff_card): transmission tint at a = 0.5, applied only on the
# front-most FOG_EXT_DEPTH cards and only once a puff has thinned (Opacity FOG_EXT_AGE[0] -> [1]: none -> full)
FOG_EXT = (0.84, 0.91, 1.0)
FOG_EXT_DEPTH = 1.5
FOG_EXT_AGE = (0.8, 0.4)


def mat_puff_card(name, seed=0.0, color=FOG_COL, under=FOG_UNDER, ext=FOG_EXT):
    """Soft round wisp for a camera-facing card: noise alpha * radial falloff * Opacity (animated).

    Phase-2 shader (same noise, falloff, lid fade) plus a soft top-to-bottom grey (object y = screen up, the
    card tracks the camera with up = Y) so each puff has a lit top and a greyer, self-shadowed belly."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (seed, seed * 0.7, 0)
    mp.inputs["Scale"].default_value = (1.6, 1.6, 1.6)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
    nz.inputs["Scale"].default_value = 1.8; nz.inputs["Detail"].default_value = 4.0
    nz.inputs["Roughness"].default_value = 0.62; nz.inputs["Distortion"].default_value = 0.5
    key_socket(nz.inputs["W"], 0, seed); key_socket(nz.inputs["W"], 400, seed + 4.0)
    L.new(mp.outputs["Vector"], nz.inputs["Vector"])
    sh = N.new("ShaderNodeMapRange"); sh.name = "FogSh"; sh.inputs["From Min"].default_value = 0.40
    sh.inputs["From Max"].default_value = 0.80; sh.interpolation_type = "SMOOTHSTEP"
    L.new(nz.outputs["Fac"], sh.inputs["Value"])
    # radial falloff (object xy), distorted by the noise so the outline is ragged
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L.new(tc.outputs["Object"], ln.inputs[0])
    dl = N.new("ShaderNodeMath"); dl.operation = "MULTIPLY_ADD"; dl.inputs[1].default_value = -0.45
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
    # top-to-bottom grey: object y (screen up) nudged by the same noise so the shadow line follows the lobes
    so = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], so.inputs[0])
    gy = N.new("ShaderNodeMath"); gy.operation = "MULTIPLY_ADD"; gy.inputs[1].default_value = 0.8
    L.new(nz.outputs["Fac"], gy.inputs[0]); L.new(so.outputs["Y"], gy.inputs[2])
    gr = N.new("ShaderNodeMapRange"); gr.inputs["From Min"].default_value = -0.1
    gr.inputs["From Max"].default_value = 0.9; gr.interpolation_type = "SMOOTHSTEP"
    L.new(gy.outputs[0], gr.inputs["Value"])
    cm = N.new("ShaderNodeMix"); cm.data_type = "RGBA"; cm.name = "FogTint"
    cm.inputs["A"].default_value = (*under, 1); cm.inputs["B"].default_value = (*color, 1)
    L.new(gr.outputs["Result"], cm.inputs["Factor"])
    df = N.new("ShaderNodeBsdfDiffuse"); L.new(cm.outputs["Result"], df.inputs["Color"])
    tl = N.new("ShaderNodeBsdfTranslucent"); L.new(cm.outputs["Result"], tl.inputs["Color"])
    mx = N.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.45
    L.new(df.outputs[0], mx.inputs[1]); L.new(tl.outputs[0], mx.inputs[2])
    # chromatic extinction: what the set shows THROUGH a thin veil loses a little red (cold condensate
    # scatters out the warm light), so semi-transparent fringes read light grey, not tan, over the warm set.
    # Only the veils (4 a (1-a), peak at a = 0.5): near-opaque lobes keep their own colour, so stacked cards
    # do not compound the tint into a blue core
    tr = N.new("ShaderNodeBsdfTransparent")
    ac = N.new("ShaderNodeClamp"); L.new(a2.outputs[0], ac.inputs["Value"])
    a1m = N.new("ShaderNodeMath"); a1m.operation = "SUBTRACT"; a1m.inputs[0].default_value = 1.0
    L.new(ac.outputs[0], a1m.inputs[1])
    ef = N.new("ShaderNodeMath"); ef.operation = "MULTIPLY"; L.new(ac.outputs[0], ef.inputs[0]); L.new(a1m.outputs[0], ef.inputs[1])
    ef2 = N.new("ShaderNodeMath"); ef2.operation = "MULTIPLY"; ef2.use_clamp = True; ef2.name = "FogExtGain"
    ef2.inputs[1].default_value = 7.0; L.new(ef.outputs[0], ef2.inputs[0])
    lp = N.new("ShaderNodeLightPath")                 # and only the front-most few cards: no compounding into a blue core
    td = N.new("ShaderNodeMath"); td.operation = "LESS_THAN"; td.name = "FogExtDepth"
    td.inputs[1].default_value = FOG_EXT_DEPTH; L.new(lp.outputs["Transparent Depth"], td.inputs[0])
    ef3 = N.new("ShaderNodeMath"); ef3.operation = "MULTIPLY"; L.new(ef2.outputs[0], ef3.inputs[0]); L.new(td.outputs[0], ef3.inputs[1])
    og = N.new("ShaderNodeMapRange"); og.name = "FogExtAge"          # young dense puffs (Opacity > 1.2) untinted
    og.inputs["From Min"].default_value = FOG_EXT_AGE[0]; og.inputs["From Max"].default_value = FOG_EXT_AGE[1]
    L.new(op.outputs[0], og.inputs["Value"])
    ef4 = N.new("ShaderNodeMath"); ef4.operation = "MULTIPLY"; L.new(ef3.outputs[0], ef4.inputs[0]); L.new(og.outputs["Result"], ef4.inputs[1])
    ef = ef4
    et = N.new("ShaderNodeMix"); et.data_type = "RGBA"; et.name = "FogExt"
    et.inputs["A"].default_value = (1, 1, 1, 1); et.inputs["B"].default_value = (*ext, 1)
    L.new(ef.outputs[0], et.inputs["Factor"]); L.new(et.outputs["Result"], tr.inputs["Color"])
    mf = N.new("ShaderNodeMixShader"); L.new(a2.outputs[0], mf.inputs[0])
    L.new(tr.outputs[0], mf.inputs[1]); L.new(mx.outputs[0], mf.inputs[2])
    L.new(mf.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def add_fog_cards(ctx, cam):
    """Phase-2 CO2 fog burst (c129b8b): jet / burst / stream / spill puff cards born in the opening."""
    s, e, _ = lib.SHOT_TABLE[3]
    rnd = random.Random(21)
    R_rim = 0.0255
    # (birth offset, kind)  jet = the 'pssht' itself: small dense stretched puffs shot straight up out of the
    # hole in ~6 frames; burst = the mushrooming cap; stream = keeps the plume rooted in the hole;
    # spill = heavy cold fog rolling over the near rim and sliding down the body
    plan = ([(d, "jet") for d in (0, 0, 1, 1, 2)] +
            [(d, "burst") for d in (0, 0, 1, 2, 3, 5, 6)] +
            [(d, "stream") for d in STREAM_D] +
            [(d, "spill") for d in (3, 7, 12, 17, 23, 30)])
    cards = []
    for k, (db, kind) in enumerate(plan):
        born = POP_F + db
        me = bpy.data.meshes.new(f"FX_S3_Fog{k:02d}")
        # a 16-gon, not a square: the ragged falloff never reaches past r ~ 0.93, and the square's corners were
        # ~30% of the card area costing transparent bounces for nothing (the plume stacks 20+ cards late)
        me.from_pydata([(0.96 * math.cos(i * math.pi / 8), 0.96 * math.sin(i * math.pi / 8), 0) for i in range(16)],
                       [], [tuple(range(16))])
        o = new_obj(ctx, f"FX_S3_Fog{k:02d}", me)
        parent_to_can(ctx, o)
        c = o.constraints.new("TRACK_TO"); c.target = cam; c.track_axis = "TRACK_Z"; c.up_axis = "UP_Y"
        m = mat_puff_card(f"MAT_S3_Fog{k:02d}", seed=k * 1.7)
        lib.link(o, m)
        op = m.node_tree.nodes["Opacity"].outputs[0]
        x, y = rnd.uniform(-0.0012, 0.0012), OPEN_Y + rnd.uniform(-0.0015, 0.0015)
        z = LID_Z + 0.001
        if kind == "jet":
            vz, grow, peak, life = 0.0026 * rnd.uniform(0.85, 1.15), 0.00045, 2.1, 18.0
            vx, vy = rnd.uniform(-0.00015, 0.00015), rnd.uniform(-0.0002, 0.0001)
        elif kind == "burst":
            vz, grow, peak, life = 0.00085 * rnd.uniform(0.8, 1.25), 0.0011, 1.7, 42.0
            vx, vy = rnd.uniform(-0.0002, 0.0002), rnd.uniform(-0.00025, 0.0001)
        elif kind == "stream":
            vz, grow, peak, life = 0.00045 * rnd.uniform(0.8, 1.2), 0.0005, (1.8 if db < 6 else 1.3), 30.0
            vx, vy = rnd.uniform(-0.0001, 0.0001), rnd.uniform(-0.0001, 0.00005)
        else:
            vz, grow, peak, life = 0.00025, 0.0006, 1.5, 44.0
            vx, vy = rnd.uniform(-0.00012, 0.00012), -0.0011 * rnd.uniform(0.8, 1.1)
        rad = 0.0009 if kind == "jet" else 0.0012
        tail, tail_life = LINGER.get(kind, (0.0, 1.0))
        f = born; seen = born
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
                # stream puffs sit lower so their base straddles the lid (the lid fade hides what is below)
                o.location = (x, y, z + rad * (0.5 if kind == "stream" else 0.8))
            if kind == "jet":
                sq = 1.2 + 0.8 * math.exp(-t / 4.0)              # stretched streak that relaxes into a puff
            else:
                sq = 1.3 if kind == "burst" else (1.1 if kind == "stream" else 0.85)
            o.scale = (rad * 1.15, rad * 1.15 * sq, 1)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
            # phase-2 fade, plus a long thin tail so the cloud lingers and thins to f300 instead of vanishing
            fade = max(max(0.0, 1.0 - t / life) ** 1.3, tail * max(0.0, 1.0 - t / tail_life))
            val = peak * fade * min(1.0, (t + 1) / 1.5)
            key_socket(op, f, val)
            if val >= FOG_CULL:
                seen = f
            x += vx; y += vy; z += vz                           # one physics step per frame (keys every frame)
            vz *= (0.86 if kind == "jet" else 0.93); vx *= 0.96
            rad += grow * (0.95 ** t)
            if kind == "spill":
                rr = math.hypot(x, y)
                if rr > R_rim - 0.002:                           # over the rim: sink along the body
                    vy *= 0.7
                    vz = max(vz - 0.00012, -0.0009)
            f += 1
        o.visible_shadow = False
        o.visible_diffuse = False                               # no bounce light off the fog (and cheaper)
        # render only while the card can show: once its opacity is below FOG_CULL it is invisible but would
        # still cost a transparent bounce in every pixel it covers
        lib.show_between(o, born, int(min(e + 2, seen + 2)))
        cards.append(o)
    return cards
