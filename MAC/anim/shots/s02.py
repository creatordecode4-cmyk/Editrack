"""Shot 2 (f90-210, 0:03-0:07) "Macro glide + mist".

100 mm macro dolly up the sweating can: condensation beads + wet trails, rime frost patches,
cold mist creeping down the body. The frost melts back from the logo and the mist thins while
the camera rises and eases back, so the vertical "MAC" logo emerges and reads by the last frame.
Helpers (condensation, frost shell, fog sheets) live in shots/s01.py; the phase-3 realism layer
(translucent-ink print + varnish, water-lens beads with softbox window, trail films, finer rime) lives in
fx/print_lens.py.
"""
from mathutils import Vector

import lib
from fx import print_lens
from shots.s01 import (LOGO_DEG, add_condensation, add_fog_cards, add_frost_shell, add_glint_light,
                       key_socket, ldir, to_world, world_glow, world_transmission_taupe)

SHOT = dict(id=2)


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[2]
    sc = ctx.sc
    last = e - 1

    def lid_ex(x, y):
        return abs(x) < 0.0095 and -0.0075 < y < 0.0195

    R_CAN = lib.CAN_R
    world_transmission_taupe()
    # the eased-back end frame sees the studio backdrop: widen the warm-taupe glow so the top of the
    # frame stays mid taupe like the approved hero (client: no dark colour)
    world_glow(center=(0.5, 0.62), spread=1.45)
    # macro beads: same scatter as shots 1/3 plus a heavier class of merged 1-2 mm beads
    beads = add_condensation(ctx, seed=11, density=1.3, lid_exclude=lid_ex, lid_density=0.5, trails=24,
                             classes=[(420, 0.0009, 0.0019), (2600, 0.00033, 0.0009), (7000, 0.0001, 0.00033)])
    # PRINT, NOT OVERLAY (fix item 12): the MAC mark and the Mach-cone lines are the label texture itself
    # (lib's *_pearl maps). The coloured inks are translucent over the pearl flake, so the studio highlight
    # bands run continuously across ink and ground; a thin satin over-varnish (coat 0.15: a full 1.0 coat
    # mirrors a strip light straight over the white ENERGY side text and erases it) and a hairline
    # ink-film step at the letter edges.
    print_lens.varnish_label(coat=0.15, coat_rough=0.13)
    # beads are real water lenses over the print (delta refraction, no extra noise): each one magnifies and
    # bends the letters / cone lines under it, so the mark is visibly ON the cylinder under the water.
    # bead window: a real macro set hangs a big softbox over the lens; each drop mirrors it as a soft
    # rectangular highlight high in its cap (convex read), and focuses it into the lower caustic crescent.
    # Evaluated analytically in the bead skin (noise-free at 8 spp); the card sits above / in front of camera.
    face0 = to_world(ctx, ldir(LOGO_DEG)) - to_world(ctx, (0, 0, 0)); face0.z = 0.0; face0.normalize()
    side0 = Vector((-face0.y, face0.x, 0.0))
    win = dict(direction=face0 * 0.17 - side0 * 0.05 + Vector((0, 0, 0.20)), half=(0.30, 0.21), radiance=220.0)
    # shade_top stays mild (a bead over ink is at most a few % darker than the ink around it: no 'holes')
    water = print_lens.mat_water_bead("MAT_S2_WaterBead", rim_amt=0.7, shade_top=0.95, caustic_bot=1.35,
                                      skin_rough=0.06, window=win)
    # the sub-mm class (FX_Condensation_Small): same water, window at half strength. At full strength the
    # camera-move motion blur drew every 0.1-0.3 mm bead's clipped highlight as a white dash ('sleet').
    water_s = print_lens.mat_water_bead("MAT_S2_WaterBeadSmall", rim_amt=0.7, shade_top=0.95, caustic_bot=1.35,
                                        skin_rough=0.06, window=dict(win, radiance=110.0))
    # wet trails = thin flat film: swept path through the frost (slightly re-misted), no rim, no tint
    film = print_lens.mat_water_bead("MAT_S2_TrailFilm", rim_amt=0.0, shade_top=1.0, caustic_bot=1.0,
                                     skin_rough=0.06, window=dict(win, radiance=140.0), haze=0.22)
    # the gaffer flags the card down as the lens pulls back: on the wide, hundreds of sub-mm beads each
    # mirroring a full-strength card read as glitter / scratches over the logo
    for mt, full in ((water, 220.0), (water_s, 110.0), (film, 140.0)):
        sk = mt.node_tree.nodes["WindowRadiance"].inputs[1]
        key_socket(sk, s + 66, full); key_socket(sk, last - 8, full * 0.35)
    for o in beads:
        lib.link(o, water_s if o.name.endswith("_Small") else water)
        if o.name.endswith("_Big"):
            # big beads + trails use add_condensation's 14x8 UV-sphere template: 14 * 7 + 2 verts per drop
            print("S02 trails:", print_lens.split_trails(o, 14 * 7 + 2, film))
    # frost: same state as shot 1 at f90, melting back from the logo over the glide
    frost = add_frost_shell(ctx, clear_keys=[(s, 0.05), (s + 25, 0.22), (s + 95, 1.0), (last - 10, 1.35)], haze=0.05)
    print_lens.clear_frost_under_water(frost)
    print_lens.frost_rime_fine(frost)        # shot-local: whiter, mm-scale crystalline rime (s01 untouched)

    # ---- cold mist: the chilled boundary layer sinking down the can. At 7.5 / 19.5 mm (original) the sheets
    # vanished (1-2 % grey wash); in the focal plane (1.3 / 3.2 mm) combed noise rendered as sharp hairlines
    # that read as scratches. At 5 / 8 mm the f/8 100 mm macro defocuses them ~0.8-1.3 mm: soft, isotropic
    # 3-6 mm vapour curls, opacity capped at 0.4, sinking ~4 mm/s and thinning out as the frost melts.
    FOG_END = s + 82
    fog = add_fog_cards(ctx, [(R_CAN + 0.005, 1.0), (R_CAN + 0.008, 0.8)], LOGO_DEG, 150.0,
                        0.004, 0.128, alpha_keys=[(s, 0.4), (s + 40, 0.3), (s + 66, 0.1), (FOG_END, 0.0)],
                        drift=[(s, (0.0, 0.0, 0.0)), (e, (0.0, 0.0, 3.2))], name="FX_S2_Fog")
    for o in fog:
        lib.show_between(o, s, FOG_END)
        nt = o.active_material.node_tree
        mp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMapping"][0]
        mp.inputs["Scale"].default_value = (260.0, 260.0, 260.0)    # isotropic 3-6 mm curls (no combed hairlines)
        nz = [n for n in nt.nodes if n.bl_idname == "ShaderNodeTexNoise"][0]
        nz.inputs["Detail"].default_value = 3.0; nz.inputs["Distortion"].default_value = 1.8
        nz.inputs["Roughness"].default_value = 0.55
        th = [n for n in nt.nodes if n.bl_idname == "ShaderNodeMapRange" and n.interpolation_type == "SMOOTHSTEP"
              and abs(n.inputs["From Min"].default_value - 0.5) < 1e-6][0]
        th.inputs["From Min"].default_value = 0.35; th.inputs["From Max"].default_value = 0.90   # soft veils, no hard edges

    # ---- camera: 100 mm, macro on the base text -> rise along the logo -> ease back to read MAC
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=4.5)
    cam.data.clip_start = 0.01
    face = to_world(ctx, ldir(LOGO_DEG)) - to_world(ctx, (0, 0, 0))
    face.z = 0.0; face.normalize()
    side = Vector((-face.y, face.x, 0.0))                     # screen-right-ish tangent

    def place(f, cam_r, cam_z, aim_r, aim_z, lat=0.0, fstop=None):
        cam.location = face * cam_r + side * lat + Vector((0, 0, cam_z))
        aim.location = face * aim_r + side * lat * 0.4 + Vector((0, 0, aim_z))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
        if fstop:
            cam.data.dof.aperture_fstop = fstop
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)

    R = lib.CAN_R
    place(s, 0.112, 0.024, R, 0.028, lat=0.003, fstop=8.0)    # macro: base text + frost + beads
    place(s + 66, 0.112, 0.060, R, 0.064, lat=0.001)           # gliding up through the letters
    place(last - 8, 0.60, 0.079, 0.012, 0.0795, lat=0.0, fstop=9.0)   # eased back: whole logo reads
    place(last, 0.615, 0.0792, 0.012, 0.0797, lat=0.0, fstop=9.0)

    # catch-lights for the beads / frost glints, slightly above camera-left
    tgt = Vector((0, 0, 0.07))
    # (high above camera: beads catch it, the cylinder's own reflection of it falls below frame)
    add_glint_light(ctx, "LGT_S2_Glint", tgt + face * 0.16 - side * 0.08 + Vector((0, 0, 0.30)), tgt,
                    energy=2.5, size=0.02)
