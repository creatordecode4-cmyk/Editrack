"""Shot 11 (f1410-1590, 0:47-0:53) "Turntable".

Same pearl podium + wet top as shot 10. The can (and podium, like a real turntable) turns a full
360 deg with ease in/out, ending back on the logo; 100 mm camera on a slow orbit arc + rise + push-in.

Phase-3 fix item 20 (realism):
  * CONDENSATION that reads at this framing (fx/can_beads): clustered, mixed-size water lenses (big
    coalesced drops low on the body with dry halos, mid / small / tiny beads re-nucleating between them),
    a few old run trails, and three drops that RUN during the turn (stick-slip) drawing a growing clear
    trail. Water = print_lens.mat_water_bead (same water as shots 1-3: delta refraction, Fresnel skin,
    contact rim) with the analytic softbox window -> stable glints at 8 spp.
  * STRIP HIGHLIGHT (fx/strip_sweep): a tall white strip softbox travels on a big arc behind the camera,
    so its long, clean mirror image slides across the body from the right silhouette to the left one in
    one eased move (against the label's own motion, so it reads as light, not print). Evaluated
    analytically in the label varnish, the alu rims and the water (noise-free at 8 spp, nothing in the floor).
"""
import math

import bpy

import lib
from fx import can_beads, print_lens, strip_sweep
from shots.s10 import POD_H, add_film_solidify, build_podium, closing_look

SHOT = dict(id=11)

# softbox 'window' the water mirrors (world direction bead -> box): high, camera-left, in front of the can
WINDOW = dict(direction=(-0.42, -0.62, 0.66), half=(0.70, 0.50), soft=0.6)
X_EDGE = 0.96                  # strip highlight starts / ends this far out on the body (x / R; 1 = silhouette)


def _cam_az(cam, f):
    """World azimuth of the camera seen from the can axis (deg, from +Y toward +X; ~180 = front)."""
    fc = {c.array_index: c for c in lib._fcurves(cam.animation_data.action) if c.data_path == "location"}
    return math.degrees(math.atan2(fc[0].evaluate(f), fc[1].evaluate(f))) % 360.0


def _facing(can, cam, f):
    """Label azimuth (s01.ldir convention, deg) that faces the camera at frame f."""
    rz = [fc for fc in lib._fcurves(can.animation_data.action)
          if fc.data_path == "rotation_euler" and fc.array_index == 2][0].evaluate(f)
    cx = [fc for fc in lib._fcurves(cam.animation_data.action) if fc.data_path == "location"]
    x = [fc for fc in cx if fc.array_index == 0][0].evaluate(f)
    y = [fc for fc in cx if fc.array_index == 1][0].evaluate(f)
    return math.degrees(math.atan2(x, -y)) - math.degrees(rz)


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[11]
    closing_look(ctx)
    set_ = build_podium(ctx)
    pod, film = set_["podium"], set_["film"]
    add_film_solidify(film)

    can = ctx.can
    rz0 = can.rotation_euler.z
    can.location = (0, 0, POD_H)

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

    # ---- water: one lens material per size class (window strength falls with size: sub-mm beads mirroring
    # a full-strength box twinkle as sub-pixel sparkle at 8 spp; the big drops carry the clean glints)
    def water(nm, rad, rim=0.92, shade=0.90, caustic=1.25, rough=0.05):
        return print_lens.mat_water_bead(nm, rim_amt=rim, shade_top=shade, caustic_bot=caustic, skin_rough=rough,
                                         window=dict(WINDOW, radiance=rad) if rad else None)
    mats = {"big": water("MAT_S11_BeadBig", 85.0), "mid": water("MAT_S11_BeadMid", 60.0),
            "small": water("MAT_S11_BeadSmall", 0.0, rim=0.30, caustic=1.1), "tiny": water("MAT_S11_BeadTiny", 0.0, rim=0.2, caustic=1.05)}
    drip_m = water("MAT_S11_Drip", 85.0)
    trail_m = can_beads.mat_trail("MAT_S11_Trail", window=dict(WINDOW, radiance=160.0), wet=0.72, skin=0.35)

    # ---- running drips: placed on the face that is turning toward the camera while each one runs
    # (stick-slip: creep, hold, quick slide, hold). Label az relative to the camera-facing az at mid-run.
    # Each drop: (name, frame of its main slide, label offset from the camera-facing azimuth at that frame,
    # radius, [(frame, z)]). The main slide happens just off centre-front, where it reads best.
    runs = [
        ("A", s + 38, -12.0, 0.0031, [(s, 0.1060), (s + 10, 0.1050), (s + 18, 0.0990), (s + 30, 0.0980),
                                      (s + 46, 0.0780), (s + 56, 0.0770), (s + 66, 0.0700), (s + 90, 0.0690)]),
        ("B", s + 92, 10.0, 0.0029, [(s + 56, 0.1040), (s + 66, 0.1030), (s + 74, 0.0970), (s + 84, 0.0960),
                                    (s + 100, 0.0740), (s + 110, 0.0730), (s + 120, 0.0660)]),
        ("C", s + 153, 14.0, 0.0032, [(s + 120, 0.1080), (s + 130, 0.1070), (s + 138, 0.1010), (s + 146, 0.1000),
                                      (s + 160, 0.0820), (s + 168, 0.0810), (e - 1, 0.0770)]),
    ]
    corridors = []
    for nm, fm, doff, r, path in runs:
        deg = _facing(can, cam, fm) + doff
        top = min(path[0][1] + 0.010, can_beads.BODY_Z[1])   # it had already run ~1 cm before its first key
        corridors.append((deg, r * 1.5, path[-1][1] - r * 1.2, top, 0.00016))
        can_beads.add_running_drip(ctx, f"FX_S11_Drip{nm}", deg, r, path, drip_m, trail_m, trail_top=top,
                                   trail_w=r * 1.2)
    # old run trails (static): drops that slid before the shot, a clear path above each, (label deg, z of the
    # drop, trail length)
    old = [(-120.0, 0.040, 0.030), (150.0, 0.055, 0.022), (75.0, 0.032, 0.034), (-60.0, 0.050, 0.018)]
    for deg, zb, ln in old:
        corridors.append((deg, 0.0016, zb - 0.0025, zb + ln, 0.00016))
    groups = can_beads.scatter(ctx, seed=31, corridors=corridors)
    for k, (deg, hw, z0, z1, _) in enumerate(corridors):       # beads pushed aside along every run path
        can_beads.line_corridor(ctx, groups, deg, z0 + 0.003, z1, hw, seed=40 + k)
    for i, (deg, zb, ln) in enumerate(old):
        can_beads.add_old_trail(ctx, groups, f"FX_S11_OldTrail{i}", deg, zb, ln, 0.0017 + 0.0003 * (i % 2), trail_m,
                                seed=i)
    can_beads.build_beads(ctx, groups, mats, name="FX_S11_Bead")

    # ---- strip highlight sweep
    grp = strip_sweep.strip_group("NG_S11_Strip", width=0.15, soft=0.35, sheen_width=0.22)
    # Keyed by where the highlight should SIT on screen (x / R across the body: +0.96 = right silhouette ->
    # -0.96 = left), not by the light's angle: an eased light angle made the highlight park on the edges for
    # ~40 frames each and whip across the middle. x(u) = mild ease (speed 0.5x at the ends, 1.5x mid-shot);
    # the light azimuth that puts the mirror image there follows from the camera at that frame.
    f0, f1 = s + 4, e - 14
    az_keys = []
    for f in range(f0, f1 + 1, 4) if (f1 - f0) % 4 == 0 else list(range(f0, f1, 4)) + [f1]:
        u = (f - f0) / (f1 - f0)
        x = X_EDGE * (1 - 2 * (u - 0.08 * math.sin(2 * math.pi * u)))
        az_keys.append((f, _cam_az(cam, f) - 2 * math.degrees(math.asin(x))))
    strip_sweep.key_sweep(grp, az_keys, [(f0, 0.0), (f0 + 14, 1.0), (f1 - 14, 1.0), (f1, 0.0)])
    label = bpy.data.materials["MAT_Label_Print"]
    strip_sweep.add_strip(label, grp, core=110.0, sheen=3.0, ior=1.5)
    for mn in ("MAT_Alu_Lid", "MAT_Alu_Bottom"):
        strip_sweep.add_strip(bpy.data.materials[mn], grp, core=1.6, sheen=1.2, ior=None)
    for m in (mats["big"], mats["mid"], drip_m, trail_m):
        strip_sweep.add_strip(m, grp, core=150.0, sheen=12.0, ior=1.333)
    strip_sweep.add_strip(mats["small"], grp, core=40.0, sheen=0.0, ior=1.333)
