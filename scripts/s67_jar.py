"""
s67_jar.py  -  Scene 6 (frames 528-647) jar lands, honey crown, falling comb + daisies, slow orbit
               Scene 7 (frames 648-719) end card: jar right, clean dark-warm left for the logo, one last drop

Usage:  python3 scripts/s67_jar.py -- --frames 528,588,647 --scale 50 --samples 20 [--save]
        python3 scripts/s67_jar.py -- --plate            (native 1080p end-card plate, 128 samples)
        python3 scripts/s67_jar.py -- --frames 648-719 --border   (only the dripping region, composited in post)

Layout (1 unit = 10 cm): travertine slab top is z = 0, jar stands on it, camera looks along +Y.
No fluid sim: the crown, thread, drop and ripple are parametric lathe / sheet meshes rebuilt per frame.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
from common import *
from assets import *

S6_START, S6_END, S7_START, S7_END = 528, 647, 648, 719
IMPACT = 540
JAR_X = 0.72
# end-card region that actually changes (normalised render-border coords: xmin, xmax, ymin, ymax)
S7_BORDER = (0.565, 0.895, 0.40, 0.84)


def build():
    sc = reset_scene()
    sc.frame_start, sc.frame_end = S6_START, S7_END
    set_world(sc, (0.55, 0.36, 0.18), 0.22)
    col = collection("COL_Set")
    S = {}

    # ---- set: floor paper, slab, warm wall, torn cream sheet (scene 6 only) ---------
    mat_cream = mat_paper("MAT_PaperFloor", CREAM)
    plane("SET_Floor", 30, 30, loc=(0, 0, -0.5), mat=mat_cream, col=col)
    slab = build_slab(col, size=(4.4, 1.9, 0.5))
    slab.location = (0.35, 0.0, 0.0)
    wall_mat, wall_p = mat_gradient_wall(centre=(JAR_X + 0.1, 0.0, 0.75), radius=4.6)
    wall_p.inputs["Emission Strength"].default_value = 0.55
    plane("SET_WarmWall", 30, 14, loc=(0, 4.2, 3.0), rot=(math.radians(90), 0, 0), mat=wall_mat, col=col)
    S["wall_p"] = wall_p
    # torn sheet: cream paper in front of the warm wall, ripped away diagonally behind the jar
    S["torn"] = plane("SET_TornSheet", 30, 14, loc=(0, 3.85, 3.0), rot=(math.radians(90), 0, 0),
                      mat=mat_torn_paper("MAT_TornSheet", CREAM, tear_dir=(-1.0, 0.8), tear_offset=-2.0), col=col)

    # ---- jar -------------------------------------------------------------------------
    honey_mat = mat_honey("MAT_Honey", density=5.5, color=(0.97, 0.74, 0.08), glow=0.07)
    jar = build_jar(col, with_lid=True, mats=dict(honey=honey_mat))
    jar["root"].location = (JAR_X, 0, 0)
    jar["root"].rotation_euler = (0, 0, math.radians(4))
    S["jar"] = jar
    S["lid_lean"] = build_lid(col, jar["lid"].data.materials[0])     # loose lid for the end card
    S["lid_lean"].name = "LID_Leaning"

    # ---- dipper + last thread / drop (scene 7) -------------------------------------------
    thread_mat = mat_honey("MAT_HoneyThread", density=4.0, glow=0.22)
    dip = build_dipper(col, honey_mat=mat_honey("MAT_HoneyCoat", density=6.0))
    dip["root"].location = (JAR_X + 0.03, 0.02, 1.02)
    dip["root"].rotation_euler = (math.radians(6), math.radians(11), 0)
    S["dip"] = dip
    S["thread"] = lathe("FX_Thread", strand_profile(1.0, 0.54), segs=20, col=col, mat=thread_mat)
    S["thread"].location = (JAR_X + 0.03, 0.02, 0)
    S["drop"] = lathe("FX_Drop", drop_profile(0, 0.03), segs=20, col=col, mat=thread_mat)
    S["drop"].location = (JAR_X + 0.03, 0.02, 0.9)

    # ---- scene 6 FX: honey pool + crown, comb chunks, daisy heads ------------------------
    crown_mat = mat_honey("MAT_HoneyCrown", density=30.0, color=(0.97, 0.76, 0.09), glow=0.10, rough=0.05)
    tri = ([(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0)], [(0, 1, 2)])
    S["crown"] = mesh_obj("FX_Crown", *tri, col, True, crown_mat)
    S["crown"].location = (JAR_X, 0, 0)
    add_mod(S["crown"], "SUBSURF", levels=1, render_levels=1)
    S["drops"] = mesh_obj("FX_CrownDrops", *tri, col, True, crown_mat)
    S["drops"].location = (JAR_X, 0, 0)
    wax = mat_wax("MAT_WaxChunk")
    cell_honey = mat_honey("MAT_HoneyCell", density=30.0, color=(0.98, 0.66, 0.06), glow=0.15)
    S["combs"] = [build_comb_chunk("COMB%d" % i, col, cells_across=c, r=0.036, wall=0.006, depth=0.10, seed=i + 2, wax=wax, honey=cell_honey)
                  for i, c in enumerate((7, 5, 6, 5))]
    S["daisies"] = []
    for i in range(6):
        d = build_daisy("DSY%d" % i, col, n_petals=17 + (i % 3) * 2, petal_len=0.115, petal_w=0.036, disc_r=0.042,
                        stem_len=0.0, seed=20 + i, florets=160, yellow=(i == 3),
                        color="#F4F1E6" if i != 3 else "#F5C21A")
        S["daisies"].append(d)
    # foreground stems for the end card (bottom-left like the reference)
    S["fg"] = []
    for i, (x, y, h, tilt) in enumerate([(-1.55, -1.35, 0.50, 0.5), (-1.28, -1.15, 0.28, 0.25), (-1.75, -1.0, 0.72, 0.7),
                                         (-1.05, -1.45, 0.10, 0.1), (-1.42, -0.9, 0.22, -0.2)]):
        d = build_daisy("FG%d" % i, col, n_petals=17 + (i % 3) * 2, petal_len=0.12, petal_w=0.037, disc_r=0.043,
                        stem_len=1.3, seed=40 + i, florets=160, yellow=(i == 3), color="#F4F1E6" if i != 3 else "#F5C21A")
        d["root"].location = (x, y, h)
        d["root"].rotation_euler = (math.radians(55 + 12 * tilt), math.radians(18 * tilt), math.radians(20 * i))
        S["fg"].append(d)

    # ---- lights: soft key (upper left), warm rim from behind, strip for one long highlight,
    #      hidden warm card behind the jar so the honey glows from inside -----------------
    lc = collection("COL_Lights")
    tgt = (JAR_X, 0, 0.4)
    S["key"] = area_light("LGT_Key_Softbox", (-2.8, -1.7, 4.2), tgt, (2.4, 2.4), 230, (1.0, 0.93, 0.82), lc)
    S["rim"] = area_light("LGT_Rim_Back", (2.8, 2.6, 2.6), tgt, (1.2, 2.2), 360, (1.0, 0.82, 0.55), lc)
    S["strip"] = area_light("LGT_Strip_Highlight", (-1.9, -2.2, 0.9), tgt, (0.22, 2.4), 80, (1.0, 0.96, 0.9), lc)
    S["top"] = area_light("LGT_Top_Fill", (0.6, -0.4, 3.6), tgt, (2.0, 2.0), 35, (1.0, 0.9, 0.75), lc)
    S["card"] = light_card("LGT_Card_HoneyGlow", (JAR_X + 0.15, 1.7, 0.55), tgt, (2.0, 1.5), (1.0, 0.8, 0.5), 0.65, lc)

    S["cam"] = make_camera(sc, "CAM_Jar", 85, 0.9)
    S["sc"] = sc
    return S


# =======================================================================================
# Scene 6: landing, crown, falling props, orbit
# =======================================================================================
_rng = random.Random(11)
LOBES = []
_k = 13
for i in range(_k):
    LOBES.append(dict(th=2 * math.pi * (i + _rng.uniform(-0.28, 0.28)) / _k, amp=_rng.uniform(0.45, 1.0),
                      w=_rng.uniform(0.10, 0.17), detach=_rng.uniform(0.75, 1.9), vr=_rng.uniform(0.05, 0.22),
                      vz=_rng.uniform(0.10, 0.34), r=_rng.uniform(0.022, 0.04)))
SPRAY = [dict(th=_rng.uniform(0, 2 * math.pi), vr=_rng.uniform(0.25, 0.9), vz=_rng.uniform(0.35, 1.15),
              r=_rng.uniform(0.006, 0.02), t0=_rng.uniform(0.0, 0.12)) for _ in range(46)]
G_SLOW = 0.34          # slow-motion gravity (units / s^2 of screen time)


def _lobe_f(th):
    best = 0.0
    for L in LOBES:
        d = (th - L["th"] + math.pi) % (2 * math.pi) - math.pi
        best = max(best, L["amp"] * math.exp(-(d / L["w"]) ** 2))
    return best


def crown_shape(t):
    """Parameters of the crown t seconds after impact."""
    rise = ease_out(t / 0.55, 2.4) * (1 + 0.10 * smooth(t / 2.5)) * (1 - 0.30 * smooth((t - 3.0) / 1.8))
    return dict(H=0.56 * rise, R=0.49 + 0.11 * ease_out(t / 0.9) + 0.022 * t, flare=0.07 + 0.13 * ease_out(t / 1.6),
                thin=1 - 0.45 * smooth(t / 3.5), pool=0.58 + 0.16 * ease_out(t / 1.2) + 0.012 * t)


def crown_tip(L, t):
    """Position (r, z) of a lobe tip at time t (in crown object space)."""
    c = crown_shape(t)
    f = L["amp"]
    front = 0.5 - 0.5 * math.sin(L["th"])
    h = c["H"] * (0.36 + 0.64 * f) * (1 - 0.55 * front ** 1.5)
    return c["R"] + c["flare"] * (0.7 + 0.5 * f), h


def build_crown(S, t, puddle=False):
    """Rebuild the crown sheet + pool (closed torus-like surface) and the droplets."""
    from mathutils import noise as mn
    c = crown_shape(t)
    N, M = 156, 9
    verts, faces = [], []
    for i in range(N):
        th = 2 * math.pi * i / N
        f = _lobe_f(th)
        wob = mn.noise(Vector((math.cos(th) * 2.0, math.sin(th) * 2.0, 3.7 + t * 0.25)))
        front = 0.5 - 0.5 * math.sin(th)                 # 1 toward the camera (-Y), 0 at the back
        h = max(0.004, c["H"] * (0.36 + 0.64 * f) * (1 + 0.12 * wob) * (1 - 0.55 * front ** 1.5))
        loop = []
        pool_r = c["pool"] * (1 + 0.10 * mn.noise(Vector((math.cos(th) * 1.6, math.sin(th) * 1.6, 9.1))))
        loop.append((pool_r, 0.002))
        loop.append((pool_r - 0.012, 0.016))
        outer, inner = [], []
        for j in range(M + 1):
            s = j / M
            rc = c["R"] + c["flare"] * (s ** 1.5) * (0.7 + 0.5 * f)
            zc = 0.02 + h * s
            th_ = (0.075 * (1 - s) ** 0.7 * c["thin"] + 0.022 + 0.045 * f * math.exp(-((s - 1) / 0.2) ** 2))
            outer.append((rc + th_ / 2, zc))
            inner.append((rc - th_ / 2, zc))
        loop += outer
        rc, zc = (outer[-1][0] + inner[-1][0]) / 2, outer[-1][1]
        loop.append((rc, zc + (outer[-1][0] - inner[-1][0]) * 0.55))
        loop += list(reversed(inner))
        if puddle:      # before the jar lands the pool is a filled puddle, not a ring
            loop += [(0.405, 0.016), (0.20, 0.017), (0.003, 0.017), (0.003, 0.002)]
        else:           # afterwards the jar stands in the hole
            loop += [(0.405, 0.014), (0.395, 0.002)]
        for (r, z) in loop:
            verts.append((r * math.cos(th), r * math.sin(th), z))
    P = len(verts) // N
    for i in range(N):
        i2 = (i + 1) % N
        for j in range(P):
            j2 = (j + 1) % P
            faces.append((i * P + j, i2 * P + j, i2 * P + j2, i * P + j2))
    ob = S["crown"]
    old = ob.data
    me = bpy.data.meshes.new("FX_Crown")
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(old.materials[0])
    recalc_normals(me)
    ob.data = me
    bpy.data.meshes.remove(old)
    # droplets: lobe beads that pinch off, plus fast early spray
    bm = bmesh.new()
    for L in LOBES:
        if L["amp"] < 0.55 or t < L["detach"]:
            continue
        r0, z0 = crown_tip(L, L["detach"])
        dt = t - L["detach"]
        r = r0 + L["vr"] * dt
        z = z0 + 0.03 + L["vz"] * dt - 0.5 * G_SLOW * dt * dt
        if z < 0.02:
            continue
        st = 1.0 + 0.35 * math.exp(-dt / 0.5)
        m = Matrix.Translation((r * math.cos(L["th"]), r * math.sin(L["th"]), z)) @ Matrix.Diagonal((L["r"], L["r"], L["r"] * st, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0, matrix=m)
    for sp in SPRAY:
        dt = t - sp["t0"]
        if dt <= 0:
            continue
        r = 0.5 + sp["vr"] * dt * (1 - 0.12 * dt)
        z = 0.03 + sp["vz"] * dt - 0.5 * (G_SLOW * 1.6) * dt * dt
        if z < 0.01:
            continue
        m = Matrix.Translation((r * math.cos(sp["th"]), r * math.sin(sp["th"]), z)) @ Matrix.Diagonal((sp["r"], sp["r"], sp["r"] * 1.25, 1))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=m)
    # No droplets left in the air: keep a normal-sized dummy and hide it. (A near-zero-size mesh with a
    # volume shader makes Cycles build a degenerate volume grid and abort.)
    empty = not bm.verts
    if empty:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.05, matrix=Matrix.Translation((0, 0, -5)))
    ob = S["drops"]
    ob.hide_render = empty or t <= 0
    old = ob.data
    me = bpy.data.meshes.new("FX_CrownDrops")
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(old.materials[0])
    ob.data = me
    bpy.data.meshes.remove(old)


# falling props: (kind, index, start frame, land frame, rest location, rest rotation, start offset xy)
PROPS = [
    ("comb", 0, 548, 598, (-0.50, -0.25, 0.19), (0.95, 0.10, 0.35), (-0.5, 0.2)),
    ("comb", 1, 556, 612, (1.66, -0.45, 0.15), (1.0, -0.12, -0.3), (0.35, 0.1)),
    ("comb", 2, 566, 626, (-1.02, -0.66, 0.17), (0.85, 0.05, 0.6), (-0.3, -0.2)),
    ("comb", 3, 578, 650, (0.12, -0.80, 0.13), (0.7, 0.0, -0.2), (0.1, -0.3)),
    ("daisy", 0, 550, 604, (-0.05, -0.62, 0.035), (0.15, 0.1, 0.3), (0.2, 0.0)),
    ("daisy", 1, 560, 618, (1.28, -0.74, 0.035), (-0.12, 0.2, 1.4), (0.25, -0.2)),
    ("daisy", 2, 544, 596, (-0.78, -0.22, 0.035), (0.2, -0.15, 2.2), (-0.4, 0.3)),
    ("daisy", 3, 572, 634, (-0.22, -0.84, 0.035), (0.1, 0.3, 0.7), (-0.1, -0.15)),
    ("daisy", 4, 584, 652, (1.75, -0.25, 0.035), (-0.2, 0.1, 4.0), (0.5, 0.2)),
    ("daisy", 5, 592, 668, (0.45, -0.86, 0.035), (0.12, -0.1, 5.1), (-0.2, -0.4)),
]


def s6_animate(S):
    """Keyframes for scene 6: jar landing, props falling in slow motion, orbit camera."""
    cam, jar = S["cam"], S["jar"]["root"]
    rng = random.Random(5)
    for f in range(S6_START - 1, S6_END + 2):
        # --- jar: drops in (frames 528-540), one tiny bounce, settles
        if f < IMPACT:
            u = (IMPACT - f) / (IMPACT - S6_START)
            z = 2.7 * u ** 1.6
            tilt = 0.05 * u
        else:
            dt = (f - IMPACT) / 24.0
            z = 0.045 * abs(math.sin(dt * 9.0)) * math.exp(-dt * 7.0)
            tilt = 0.018 * math.sin(dt * 14.0) * math.exp(-dt * 6.0)
        key_tf(jar, f, loc=(JAR_X, 0, z), rot=(tilt, -tilt * 0.6, math.radians(4)))
        # --- camera: slow orbit with ease, small kick on impact
        t = (f - S6_START) / (S6_END - S6_START)
        e = smoother(t) * 0.75 + t * 0.25
        az = math.radians(lerp(-27, 7, e))
        rad = lerp(6.9, 6.1, e)
        hgt = lerp(1.75, 1.2, e)
        tgt = Vector((JAR_X - 0.18, 0, 0.36))
        pos = tgt + Vector((math.sin(az) * rad, -math.cos(az) * rad, hgt - tgt.z))
        kick = 0.0
        if f >= IMPACT:
            dt = (f - IMPACT) / 24.0
            kick = 0.03 * math.exp(-dt * 9.0) * math.cos(dt * 40.0)
        set_cam(cam, f, pos + Vector((0, 0, kick)), tgt + Vector((0, 0, kick * 0.6)),
                focus=(Vector((JAR_X, -0.4, 0.3)) - pos).length, lens=62, fstop=0.7, shake_amp=0.004, seed=6)
    # --- props
    for (kind, i, f0, f1, rest, rrot, off) in PROPS:
        ob = (S["combs"][i] if kind == "comb" else S["daisies"][i]["root"])
        spin = Vector((rng.uniform(-2.5, 2.5), rng.uniform(-2.5, 2.5), rng.uniform(-1.5, 1.5)))
        h0 = 2.9 + rng.uniform(0, 0.6)
        for f in range(S6_START - 1, S6_END + 2):
            if f <= f0:
                u = 0.0
            else:
                u = clamp01((f - f0) / (f1 - f0))
            fall = u ** 1.7                                   # slow-mo fall, accelerating
            z = lerp(rest[2] + h0, rest[2], fall)
            x = rest[0] + off[0] * (1 - fall)
            y = rest[1] + off[1] * (1 - fall)
            rot = Vector(rrot) + spin * (1 - ease_out(u, 1.5))
            if f > f1:                                       # soft landing: a tiny rock, no rubber bounce
                dt = (f - f1) / 24.0
                z += 0.012 * abs(math.sin(dt * 10)) * math.exp(-dt * 8)
                rot.x += 0.04 * math.sin(dt * 12) * math.exp(-dt * 6)
            key_tf(ob, f, loc=(x, y, z), rot=tuple(rot))


def s6_update(S, f):
    t = (f - IMPACT) / 24.0
    S["crown"].hide_render = False
    build_crown(S, max(0.0, t), puddle=f < IMPACT)          # also sets the droplets' render visibility


# =======================================================================================
# Scene 7: end card
# =======================================================================================
HONEY_Z = FILL_Z                    # honey surface height in the jar (jar base is z = 0)
TIP_Z = 1.02 - 0.03                 # bottom of the honey coat on the dipper


def s7_state(f):
    """Timeline of the last drop. Returns dict of values for frame f."""
    t = (f - S7_START) / 24.0       # seconds into the shot (0..3)
    st = {}
    st["thread_r"] = lerp(0.0045, 0.0010, smooth(t / 1.0))       # thread thins, then snaps
    st["thread_on"] = t < 1.2
    st["bead_z"] = lerp(TIP_Z - 0.03, TIP_Z - 0.085, smooth(t / 1.15))
    st["bead_r"] = lerp(0.016, 0.030, smooth(t / 1.15))
    t_fall = t - 1.25
    st["falling"] = t_fall > 0
    z0 = TIP_Z - 0.085
    zf = z0 - 0.5 * 2.9 * max(0.0, t_fall) ** 2                  # slow-motion gravity
    st["drop_z"] = zf
    st["t_hit"] = 1.25 + math.sqrt(2 * (z0 - (HONEY_Z + 0.03)) / 2.9)
    st["landed"] = t >= st["t_hit"]
    st["t_since_hit"] = t - st["t_hit"]
    return st


def s7_update(S, f):
    st = s7_state(f)
    th, dr, jar = S["thread"], S["drop"], S["jar"]
    if st["thread_on"]:
        th.hide_render = False
        prof = strand_profile(TIP_Z + 0.02, HONEY_Z - 0.01, r_top=0.022, r_thread=st["thread_r"], bulb=0.0, flare=0.09, n=70)
        update_lathe(th, prof, 20)
    else:
        th.hide_render = True
    dr.hide_render = False
    if not st["falling"]:
        update_lathe(dr, drop_profile(0.0, st["bead_r"], stretch=1.25, tail=0.9), 24)
        dr.location.z = st["bead_z"]
    elif not st["landed"]:
        update_lathe(dr, drop_profile(0.0, 0.030, stretch=1.12, tail=0.5), 24)
        dr.location.z = st["drop_z"]
    else:
        dr.hide_render = True
    ts = st["t_since_hit"]
    if ts > 0:
        def ripple(r, ts=ts):       # thick honey: one slow, heavily damped ring
            dimple = -0.022 * math.exp(-ts / 0.22) * math.exp(-(r / 0.05) ** 2)
            mound = 0.02 * math.exp(-ts / 0.5) * math.exp(-(r / 0.045) ** 2) * (1 - math.exp(-ts / 0.1))
            ring_r = 0.05 + 0.22 * ts
            ring = 0.007 * math.exp(-ts / 0.6) * math.exp(-((r - ring_r) / 0.03) ** 2)
            return dimple + mound + ring
        prof = honey_fill_profile(FILL_Z, ripple)
    else:
        prof = honey_fill_profile(FILL_Z, None)
    update_lathe(jar["honey"], prof, 72)


S7_CAM_POS = (0.0, -7.7, 0.62)
S7_CAM_TGT = (0.0, 0.0, 0.48)


def s7_camera(S):
    """End card is locked off (the micro-shake + slow push is added in post so the plate can be reused)."""
    cam = S["cam"]
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    set_cam(cam, S7_START, S7_CAM_POS, S7_CAM_TGT, focus=(Vector((JAR_X, -0.45, 0.35)) - Vector(S7_CAM_POS)).length,
            lens=85, fstop=0.75, shake_amp=0.0, key=False)


def set_variant(S, end_card):
    """Show/hide the things that differ between scene 6 (landing) and scene 7 (end card)."""
    on = end_card
    S["torn"].hide_render = on
    S["jar"]["lid"].hide_render = on
    for k in ("crown", "drops"):
        S[k].hide_render = on
    for c in S["combs"]:
        for o in [c] + list(c.children):
            o.hide_render = on
    for o in [S["dip"]["root"]] + list(S["dip"]["root"].children) + [S["thread"], S["drop"], S["lid_lean"]]:
        o.hide_render = not on
    for d in S["fg"]:
        for o in d["root"].children_recursive:
            o.hide_render = not on
    S["wall_p"].inputs["Emission Strength"].default_value = 0.55 if on else 0.6
    S["key"].data.energy = 230 if on else 170
    S["top"].data.energy = 35 if on else 22
    S["card"].data.materials[0].node_tree.nodes["Emission"].inputs[1].default_value = 0.65 if on else 0.6
    if on:
        for o in [S["jar"]["root"]] + [d["root"] for d in S["daisies"]]:
            o.animation_data_clear()
        S["jar"]["root"].location = (JAR_X, 0, 0)
        S["jar"]["root"].rotation_euler = (0, 0, math.radians(4))
        lid = S["lid_lean"]                 # lid leaning against the slab front, right of the jar (like ref 2)
        lid.location = (1.5, -1.16, -0.07)
        lid.rotation_euler = (math.radians(68), 0, math.radians(-14))
        spots = [((-0.05, -0.55, 0.035), (0.2, 0.1, 0.3)), ((0.14, -0.72, 0.035), (-0.15, 0.25, 1.4)),
                 ((1.38, -0.62, 0.035), (0.3, -0.2, 2.2)), ((-0.42, -0.35, 0.035), (0.1, 0.5, 0.7)),
                 ((1.55, -0.2, 0.035), (-0.25, 0.1, 4.0)), ((-0.9, -0.6, 0.035), (0.1, -0.2, 1.0))]
        for d, (loc, rot) in zip(S["daisies"], spots):
            d["root"].location = loc
            d["root"].rotation_euler = rot


if __name__ == "__main__":
    import argparse
    extra = argparse.ArgumentParser()
    extra.add_argument("--plate", action="store_true")
    extra.add_argument("--border", action="store_true")
    extra.add_argument("--box", default="")      # scene 6: x0,x1,y0,y1 (0..1, y from the bottom) -> native-1080p inset, files h_####.png
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ex, rest = extra.parse_known_args(argv)
    sys.argv = sys.argv[:1] + ["--"] + rest
    a = parse_args()
    S = build()
    sc = setup_render(S["sc"], a.scale, a.samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces = 8, 7     # crown + jar: cap the deepest paths
    out = a.out or os.path.join(ROOT, "output", "frames")

    if ex.plate:
        # one clean native-resolution still of the end card: label + logo area get full quality
        set_variant(S, True)
        s7_camera(S)
        sc.render.resolution_percentage = a.scale if a.scale != 50 else 100
        sc.cycles.samples = max(a.samples, 128)
        sc.cycles.adaptive_threshold = 0.01
        sc.cycles.denoising_prefilter = "ACCURATE"
        sc.render.use_motion_blur = False
        sc.frame_set(S7_START)
        s7_update(S, S7_START)
        sc.render.filepath = os.path.join(out, "s7_plate.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED plate", flush=True)
        sys.exit(0)

    frames = a.frame_list or [S6_START, 588, S6_END]
    if any(f >= S7_START for f in frames) and any(f < S7_START for f in frames):
        raise SystemExit("render scene 6 and scene 7 frames in separate runs")
    end_card = frames[0] >= S7_START
    if end_card:
        set_variant(S, True)
        s7_camera(S)
        if ex.border:
            r = sc.render
            r.use_border, r.use_crop_to_border = True, False
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = S7_BORDER
        update = lambda f: s7_update(S, f)
    else:
        set_variant(S, False)
        s6_animate(S)
        update = lambda f: s6_update(S, f)
        if ex.box:
            r = sc.render
            r.resolution_percentage = 100
            r.use_border, r.use_crop_to_border = True, False
            r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = [float(v) for v in ex.box.split(",")]
    if a.save:
        os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
        sc.frame_set(frames[0])
        update(frames[0])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "s7_endcard.blend" if end_card else "s6_jar_landing.blend"))
    render_frames(sc, frames, out, update, prefix="b" if (end_card and ex.border) else ("h" if ex.box else "f"))
