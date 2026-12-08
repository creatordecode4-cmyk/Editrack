"""Shot 13 (f1710-1800, 0:57-1:00) "End card plate".

Same pearl podium + wet top. The can sits on the RIGHT third (logo to camera); the LEFT two
thirds are clean warm-taupe studio for the MG CTA. Locked 85 mm with a barely-there drift
(slow truck + push, linear so it never "settles"). Nothing else moves: a calm plate.
"""
import bpy

import lib
from shots.s10 import POD_H, add_film_solidify, build_podium, can_condensation, closing_look

SHOT = dict(id=13)


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[13]
    closing_look(ctx)
    set_ = build_podium(ctx)
    add_film_solidify(set_["film"])
    ctx.can.location = (0, 0, POD_H)
    can_condensation(ctx, seed=53, density=0.7, trails=12, name="FX_S13_Cond")

    # ---- locked 85 mm; aim sits LEFT of the can so the can lands on the right third. A clear
    # size step tighter than shot 12's packshot (can ~50% of frame height vs ~43%) so the cut
    # from the packshot reads as a new end-card layout, not a sideways jump.
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=4.0)
    cam.data.clip_start = 0.05
    D = 1.13
    for f, dx, dy in ((s, 0.0, 0.0), (e - 1, 0.010, 0.018)):            # 1.0 cm truck, 1.8 cm push
        cam.location = (-0.030 + dx, -D + dy, POD_H + 0.075)
        aim.location = (-0.092 + dx, 0.0, POD_H + 0.046)
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    # focus on the can itself (the aim empty floats in empty space left of it)
    foc = bpy.data.objects.new("CAM_S13_Focus", None); ctx.sc.collection.objects.link(foc)
    foc.location = (0.0, -0.022, POD_H + 0.067)
    cam.data.dof.focus_object = foc
