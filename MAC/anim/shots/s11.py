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
    analytically in the label varnish, the alu rims, the water and the polished podium wall (noise-free
    at 8 spp, nothing in the floor): a hot core with a soft roll-off, not a clipped bar.
  Round 2 (critic): bead glints cut to one small hot point + stronger dark contact rim (lenses, not white
    flecks, at 480 / 8 spp); sub-pixel beads thinned over the logo; running drops bigger elongated teardrops
    (dark meniscus, one window glint) that visibly travel frame to frame; trails = barely-darker glossy
    rivulets (wet x0.95, 1.8 r wide, crowned so their edges catch the light) instead of dark 'scratch' rules.
"""
import math

import bpy

import lib
from fx import can_beads, print_lens, strip_sweep
from shots.s01 import LOGO_DEG
from shots.s10 import P4B_EDGE, POD_H, add_film_solidify, build_podium, closing_look, focus_front, p4_rig, wet_read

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


FSTOP = 5.6                    # phase 4: 100 mm at 0.86-1.22 m; f/4 left the label edges ~1.5 px soft at 960
LOGO_OFF = 0.0                 # zone centre offset from the logo art centre (s01.LOGO_DEG)
# key carries more of the exposure here: with both fixed base strips off (the sweep is the strip), the label
# would otherwise drop well below the approved silver
P4_S11 = dict(key=dict(gain=1.1, can_gain=5.0, front=0.5), fill=1.0,
              rims=dict(gain=1.0, spread=0.5, up=0.12, edge=P4B_EDGE))     # 4b: one hard specular rim (was spread 0.8, both)
# the fixed camera-right strip (same placement as shot 12) takes over from the sweep as it fades out, so the shot
# ends on the strip line shot 12 opens with (no strip-less, dull tail and no exposure jump at the s11 -> s12 cut)
P4_S11_STRIP = dict(side=0.9, front=0.6, gain=0.8)
LOGO_HALF = 30.0               # half width (deg) of the MAC / ENERGY art column
LOGO_Z = (0.022, 0.112)        # its height band on the label (CAN_Root z)
LOGO_KEEP = {"big": 0.25, "mid": 0.35, "small": 0.25, "tiny": 0.20}
LOGO_SHRINK = {"big": 0.55, "mid": 0.6, "small": 0.75, "tiny": 1.0}


def _shrink_on_logo(groups, logo_deg):
    """Scale down the beads that sit inside the logo zone (smaller lenses = less refraction break-up)."""
    n = 0
    for cname, drops in groups.items():
        k = LOGO_SHRINK.get(cname, 1.0)
        if k >= 1.0:
            continue
        for d in drops:
            x, y, z = d["p"]
            deg = math.degrees(math.atan2(x, -y))
            dd = (deg - logo_deg + 180.0) % 360.0 - 180.0
            if abs(dd) < LOGO_HALF and LOGO_Z[0] < z < LOGO_Z[1]:
                for key_ in ("rx", "ryu", "ryd", "h", "sink"):
                    d[key_] *= k
                n += 1
    print(f"[s11] beads shrunk on the logo: {n}")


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
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=FSTOP)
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
    def water(nm, rad, rim=1.0, shade=0.75, caustic=1.0, rough=0.05, rim_lo=0.55, half=None):
        win = dict(WINDOW, radiance=rad, **({"half": half} if half else {})) if rad else None
        return print_lens.mat_water_bead(nm, rim_amt=rim, rim_lo=rim_lo, shade_top=shade, caustic_bot=caustic,
                                         skin_rough=rough, window=win)
    # Glints kept to a small hot point per bead (35 / 25), not a white fill: at 8 spp + OIDN a bright window
    # filling half a 2-px bead smeared into white flecks. The dark contact rim (rim 1.0, upper flank in the
    # drop's own shade 0.75) is what keeps each bead reading as a lens at 480 px.
    mats = {"big": water("MAT_S11_BeadBig", 35.0), "mid": water("MAT_S11_BeadMid", 25.0),
            "small": water("MAT_S11_BeadSmall", 0.0, rim=0.45, shade=0.85), "tiny": water("MAT_S11_BeadTiny", 0.0, rim=0.25, shade=0.9)}
    # the running drops: a wider dark meniscus (rim from 0.45 facing), the upper body in the drop's shade,
    # the caustic crescent low, and ONE crisp window glint (a smaller box mirrored hot)
    drip_m = water("MAT_S11_Drip", 60.0, rim=1.0, shade=0.62, caustic=1.12, rim_lo=0.42, half=(0.42, 0.30))
    trail_m = can_beads.mat_trail("MAT_S11_Trail", window=dict(WINDOW, radiance=45.0), wet=0.95, skin=0.55)

    # ---- running drips: placed on the face that is turning toward the camera while each one runs
    # (stick-slip: creep, hold, quick slide, hold). Label az relative to the camera-facing az at mid-run.
    # Each drop: (name, frame of its main slide, label offset from the camera-facing azimuth at that frame,
    # radius, [(frame, z)]). The main slide happens just off centre-front, where it reads best.
    runs = [
        ("A", s + 38, -12.0, 0.0044, [(s, 0.1000), (s + 10, 0.0990), (s + 18, 0.0935), (s + 32, 0.0925),
                                      (s + 44, 0.0660), (s + 54, 0.0650), (s + 66, 0.0580), (s + 90, 0.0570)]),
        ("B", s + 92, 10.0, 0.0041, [(s + 56, 0.0990), (s + 66, 0.0980), (s + 74, 0.0925), (s + 86, 0.0915),
                                    (s + 98, 0.0650), (s + 108, 0.0640), (s + 120, 0.0570)]),
        ("C", s + 153, 14.0, 0.0043, [(s + 120, 0.1000), (s + 130, 0.0990), (s + 138, 0.0935), (s + 148, 0.0925),
                                      (s + 160, 0.0690), (s + 168, 0.0680), (e - 1, 0.0650)]),
    ]
    TAIL = 2.3
    corridors = []
    for nm, fm, doff, r, path in runs:
        deg = _facing(can, cam, fm) + doff
        top = min(path[0][1] + r * TAIL + 0.008, can_beads.BODY_Z[1])   # it had already run ~1 cm before its first key
        tw = r * 1.8
        corridors.append((deg, tw * 0.5 + 0.0012, path[-1][1] - r * 1.2, top, 0.00016))
        can_beads.add_running_drip(ctx, f"FX_S11_Drip{nm}", deg, r, path, drip_m, trail_m, trail_top=top,
                                   trail_w=tw, tail=TAIL)
    # old run trails (static): drops that slid before the shot, a clear path above each, (label deg, z of the
    # drop, trail length)
    old = [(-120.0, 0.040, 0.030), (150.0, 0.055, 0.022), (75.0, 0.032, 0.034), (-60.0, 0.050, 0.018)]
    for deg, zb, ln in old:
        corridors.append((deg, 0.0022, zb - 0.0025, zb + ln, 0.00016))   # = trail half-width + margin
    # logo zone (faces the camera at the first and last frame): sub-pixel beads thinned there so they do not
    # break the MAC letters into white dots at 480 px; the big / mid drops stay (they read as water)
    # Phase 4 (f1570 note: beads still broke the MAC letters up): the zone is centred on the logo ART
    # (s01.LOGO_DEG, -6 deg, not the label azimuth that faces the camera) and the big / mid drops are thinned
    # there too; every bead that survives inside the letters' band is scaled down (LOGO_SHRINK) so the glyph
    # edges stay continuous. The can still reads wet (the drops beside / between the letters are untouched).
    logo_deg = LOGO_DEG + LOGO_OFF
    logo = (logo_deg, LOGO_HALF, LOGO_Z[0], LOGO_Z[1], LOGO_KEEP)
    groups = can_beads.scatter(ctx, seed=31, corridors=corridors, thin=[logo])
    _shrink_on_logo(groups, logo_deg)
    for k, (deg, hw, z0, z1, _) in enumerate(corridors):       # beads pushed aside along every run path
        can_beads.line_corridor(ctx, groups, deg, z0 + 0.003, z1, hw, seed=40 + k)
    for i, (deg, zb, ln) in enumerate(old):
        can_beads.add_old_trail(ctx, groups, f"FX_S11_OldTrail{i}", deg, zb, ln, 0.0017 + 0.0003 * (i % 2), trail_m,
                                seed=i)
    can_beads.build_beads(ctx, groups, mats, name="FX_S11_Bead")

    # ---- strip highlight sweep
    grp = strip_sweep.strip_group("NG_S11_Strip", width=0.15, soft=0.6, sheen_width=0.26)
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
    # a hot core with a visible roll-off into a halo (not a clipped flat bar): core x Fresnel(1.5) ~ 1.4 at
    # normal incidence, sheen spreads it into the pearl flake
    label = bpy.data.materials["MAT_Label_Print"]
    strip_sweep.add_strip(label, grp, core=36.0, sheen=5.0, ior=1.5)
    for mn in ("MAT_Alu_Lid", "MAT_Alu_Bottom"):
        strip_sweep.add_strip(bpy.data.materials[mn], grp, core=1.3, sheen=1.0, ior=None)
    for m in (mats["big"], mats["mid"], drip_m, trail_m):
        strip_sweep.add_strip(m, grp, core=50.0, sheen=6.0, ior=1.333)
    strip_sweep.add_strip(mats["small"], grp, core=18.0, sheen=0.0, ior=1.333)
    # the same light in the polished podium wall (coat Fresnel), so the moving strip is one physical light
    # on the whole set, not a can-only effect; low, like the podium's own fixed strip boxes
    pm = bpy.data.materials.get("MAT_Podium_Stone")
    if pm is not None:
        strip_sweep.add_strip(pm, grp, core=7.0, sheen=0.6, ior=1.5)

    # ---- phase 4 (items 23-24): big soft key upper-left + peach rims behind (also in the water on the can); the
    # moving strip above is the shot's one long strip while it runs (cool base strip off), and the fixed
    # camera-right strip only fades in as the sweep fades out. Focus on the label face.
    cam_ref, tgt = (0.0, -1.04, POD_H + 0.067), (0.0, 0.0, POD_H + 0.066)
    rig = p4_rig(ctx, cam_ref, tgt, **P4_S11, strip=P4_S11_STRIP, strip_off=("LGT_Strip_L",),
                 rim_extra=[o for o in bpy.data.objects if o.name.startswith(("FX_S11_Bead", "FX_S11_Drip"))])
    # hand-over: the static strip is dark while the sweep runs, then ramps up exactly as the sweep fades (f1-14..f1)
    st = rig["strip"].data; e_full = st.energy
    for f, v in ((s, 0.0), (f1 - 14, 0.0), (f1, e_full)):
        st.energy = v; st.keyframe_insert("energy", frame=f)      # Bezier ease, like the sweep's own fade
    focus_front(ctx, cam, cam_ref, POD_H + 0.066)
    wet_read()
