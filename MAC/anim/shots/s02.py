"""Shot 2 (f90-210, 0:03-0:07) "Macro glide + mist".

100 mm macro dolly up the sweating can: condensation beads + wet trails, rime frost patches,
cold mist creeping down the body. The frost melts back from the logo and the mist thins while
the camera rises and eases back, so the vertical "MAC" logo emerges and reads by the last frame.
Helpers (condensation, frost shell, fog sheets) live in shots/s01.py.
"""
from mathutils import Vector

import lib
from shots.s01 import (LOGO_DEG, add_condensation, add_fog_cards, add_frost_shell, add_glint_light, ldir,
                       mat_bead_fast, to_world, world_glow, world_transmission_taupe)

SHOT = dict(id=2)


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[2]
    sc = ctx.sc
    last = e - 1

    def lid_ex(x, y):
        return abs(x) < 0.0095 and -0.0075 < y < 0.0195

    world_transmission_taupe()
    # the eased-back end frame sees the studio backdrop: widen the warm-taupe glow so the top of the
    # frame stays mid taupe like the approved hero (client: no dark colour)
    world_glow(center=(0.5, 0.62), spread=1.45)
    # macro beads: same scatter as shots 1/3 plus a heavier class of merged 1-2 mm beads
    beads = add_condensation(ctx, seed=11, density=1.3, lid_exclude=lid_ex, lid_density=0.5, trails=24,
                             classes=[(420, 0.0009, 0.0019), (2600, 0.00033, 0.0009), (7000, 0.0001, 0.00033)])
    # real IOR transmission beads dissolve in the 8 spp denoise at this macro scale: animatic bead shader
    fast = mat_bead_fast("MAT_S2_Bead")
    for o in beads:
        lib.link(o, fast)
    # frost: same state as shot 1 at f90, melting back from the logo over the glide
    add_frost_shell(ctx, clear_keys=[(s, 0.05), (s + 25, 0.22), (s + 95, 1.0), (last - 10, 1.35)], haze=0.05)

    # ---- cold mist: curved fog sheets hugging the can, sinking slowly and thinning out
    # (two sheets, gone by FOG_END: the sheets cover the whole macro frame and cost ~2 s/frame while shown)
    FOG_END = s + 82
    fog = add_fog_cards(ctx, [(0.034, 0.62), (0.046, 0.48)], LOGO_DEG, 160.0,
                        0.0, 0.135, alpha_keys=[(s, 0.45), (s + 40, 0.30), (s + 70, 0.08), (FOG_END, 0.0)],
                        drift=[(s, (0.0, 0.0, 0.0)), (e, (0.25, 0.0, 2.6))], name="FX_S2_Fog")
    for o in fog:
        lib.show_between(o, s, FOG_END)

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
