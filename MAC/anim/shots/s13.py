"""Shot 13 (f1710-1800, 0:57-1:00) "End card plate" (fix item 22).

A new LAYOUT after shot 12's packshot (85 mm, eye level, can dead centre, giant letters behind): a
long-lens end card over a wet floor. 135 mm f/6.3 from 2.5 m, camera 0.25 m high (~4.5 deg down, so the
podium's wet marble top still reads), can ~1/3 frame height on the RIGHT third. The wall/floor line sits
~27 % from the frame top, so the cove-gallery wall (bg_cove_gallery, shot 13 portal) shows and its two lit
reveals stand either side of the can (the niche is centred on the can's wall projection, which is why the
camera stays square to the wall; the lintel is above frame with this lens). f/6.3 keeps the reveals
readable as lines, not blurred bands. The studio floor is WET (fx/wet_floor.py: smooth water skin =
zero-roughness coat, IOR 1.333, over a DARKER floor albedo), so the podium and the can stand on their own
crisp mirror image; a water fillet rings the podium foot. The water relief is large and shallow so long
reflections stay straight (no oily smear). A soft 30 W ceiling bounce lights the floor AND the podium
(so the podium never reads darker than the floor beside it); the can keeps the approved rig. The left half
(MG CTA "MAC ENERGY - Coming soon", added in compositing) is plain wall + floor sheen.
Locked camera with a barely-there linear push (2.4 %); nothing else moves.
MAC_S13_* environment variables override the layout for look-dev only."""
import os

import bpy

import lib
from fx import wet_floor
from shots.s10 import POD_H, add_film_solidify, build_podium, can_condensation, closing_look

SHOT = dict(id=13)


def _env(name, default):
    v = os.environ.get(name)
    return type(default)(v) if v is not None else default


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[13]
    closing_look(ctx)
    set_ = build_podium(ctx)
    add_film_solidify(set_["film"])
    ctx.can.location = (0, 0, POD_H)
    can_condensation(ctx, seed=53, density=0.7, trails=12, name="FX_S13_Cond")
    foot = None
    if _env("MAC_S13_WET", 1):
        wet_floor.make_wet(ctx.floor, wet_dark=_env("MAC_S13_WD", 0.78), wet_sat=_env("MAC_S13_WS", 1.0),
                           undulation=_env("MAC_S13_UND", 0.004),
                           relief=_env("MAC_S13_REL", 0.00015), relief_scale=_env("MAC_S13_RELS", 70.0))
        foot = wet_floor.podium_foot(ctx, set_["podium"].dimensions.x / 2)
    FILL = _env("MAC_S13_FILL", 30.0)
    if FILL > 0:
        wet_floor.floor_fill(ctx, ctx.floor, energy=FILL,
                             extra_receivers=(set_["podium"], set_["film"], foot) if _env("MAC_S13_FILLPOD", 1) else ())

    LENS = _env("MAC_S13_LENS", 135.0)
    D = _env("MAC_S13_D", 2.50)                   # camera -> can distance
    CZ = _env("MAC_S13_CZ", 0.25)                 # camera height (podium top 0.05, can centre 0.117): ~4.5 deg down
    AZ = _env("MAC_S13_AZ", 0.040)                # aim height at the can plane (frame centre): wall/floor line ~27 %
                                                  # from the top, reflected podium + "MA" inside the frame bottom
    CX = _env("MAC_S13_CX", 0.000)                # camera x (can -> wall projection = -CX)
    AX = _env("MAC_S13_AX", -0.12)                # aim x at the can plane: can lands on the right third
    PUSH = _env("MAC_S13_PUSH", 0.06)             # metres of push over the shot
    cam, aim = lib.camera_rig(ctx, lens=LENS, fstop=_env("MAC_S13_FSTOP", 6.3))
    cam.data.clip_start = 0.05
    for f, k in ((s, 0.0), (e - 1, 1.0)):
        cam.location = (CX + 0.004 * k, -D + PUSH * k, CZ)
        aim.location = (AX + 0.004 * k, 0.0, AZ)
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    foc = bpy.data.objects.new("CAM_S13_Focus", None); ctx.sc.collection.objects.link(foc)
    foc.location = (0.0, -0.022, POD_H + 0.067)
    cam.data.dof.focus_object = foc
