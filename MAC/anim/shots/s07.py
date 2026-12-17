"""Shot 7 (f660-810, 0:22-0:27) "Ice shatter".

Ultra slow motion, 100 mm.  The hero ice cube from the end of shot 6 drifts in from camera-right
and strikes the upper flank of the hanging can (just beside the MAC logo).  On contact (IMP) the
intact cube is swapped for its pre-fractured shards (fx/ice_fracture.py, fix item 16): seeds cluster
at the contact (many small pieces there, a few big ones on the far side), fracture faces are re-meshed
and bent by one shared field (curved conchoidal shells with faint rib rings, not planar cuts), the
frozen outer skin carries light frost, the pieces hold trapped air bubbles / tube streamers, a milky
feathered core and (big pieces) un-separated crack sheets that run out over two frames.  For two
frames they only crack apart, then they spread in a slow-mo burst away from the can, each spinning on
its own axis, with angular ice chips sprayed sideways along the can, an ice-dust point cloud from the
contact (GN-driven, deforms -> motion blur) and condensation beads flicked off the label.
The can takes a tiny recoil.  The lower coils of the liquid helix (continuing from shot 6) still
wrap the base; out-of-focus citrus / ice float in the background.
Speed ramp (shared clock `tau`): approach ~1x -> eases into ~0.28x just before the hit -> holds,
easing to ~0.2x by the end.  A 3-frame micro shake on the hit.
Camera: 100 mm, f/8, slow push-in with a slight drift right (with the shards), focus on the hit.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

import lib
from fx import ice_fracture as IF
from shots import s01, s04, s06

SHOT = dict(id=7)

IMP = 694                      # first frame of contact
# Phase 6 physics: gravity for everything that flies off the hit, in the shot's sim clock (tau). The chips leave at
# 3-7 mm per sim frame; for real ice spall (~2-4 m/s) that clock is a ~20x high-speed camera (~600 fps), so real
# gravity is 9.81 / (30 * 20)^2 = 2.7e-5 m per sim frame^2. Shards, chips and water drops used to fly in straight
# lines (no gravity at all); over the ~32 sim frames after the hit they now sink up to ~14 mm along a real arc.
# The ice dust keeps its own small sag (drag-dominated powder settles far slower than a falling chip).
G7 = 2.7e-5
CAN_ROT_Z = -0.14
Z0 = 0.50                      # can base height (world), same hang height as shot 6
HIT_Z = 0.097                  # contact height on the can (can space)
HIT_AZ = 76.0                  # contact azimuth (deg from the camera direction toward camera-right)
LEAN_DEG = 8.0                 # top leans to frame-left, same side as the end of shot 6 (cut continuity)
CUBE = (0.027, 0.025, 0.023)   # = shot 6 hero cube
SHAKE = {IMP: (0.0012, -0.0008, 0.0010, -0.0007), IMP + 1: (-0.0009, 0.0006, -0.0007, 0.0005),
         IMP + 2: (0.0004, -0.0003, 0.0003, -0.0002)}


# ---------------------------------------------------------------- the speed-ramp clock
def speed(f):
    def ramp(a, b, x0, x1, x):
        return a + (b - a) * s06.smooth(x0, x1, x)
    if f < 672:
        return 1.0
    if f < 690:
        return ramp(1.0, 0.28, 672, 690, f)
    if f < 760:
        return 0.28
    return ramp(0.28, 0.20, 760, 810, f)


def make_tau(s, e):
    tau, acc = {}, 0.0
    for f in range(s - 2, e + 3):
        tau[f] = acc
        acc += 0.5 * (speed(f) + speed(f + 1))
    return tau


def noise_lumps(p):
    from mathutils import noise
    return noise.noise(p * 2.3 + Vector((3.1, 7.7, 1.3)))


# ---------------------------------------------------------------- shot 7
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[7]           # 660, 810
    sc = ctx.sc
    sc.cycles.volume_biased = True
    ctx.floor.visible_camera = False       # mid-air (same void as shot 6), can still reflects the warm floor
    tau = make_tau(s, e)
    ti = tau[IMP]

    s04.cold_can(ctx, density=P4_S7["beads"], trails=0)   # phase 4: 0.45 -> 0.25; 4b: no run-off trails (dark streaks)
    p4b_clean_beads(ctx)                           # phase 4b: bright clear lenses with a catch-light (was s06.p4_clear_beads)
    s04.open_can(ctx)
    fr = bpy.data.objects.get("FX_FrostShell")
    if fr:
        fr.hide_render = True

    # ---- can: hangs, slight lean, ultra-slow spin; tiny recoil after the hit
    can = ctx.can
    lean = Matrix.Rotation(math.radians(LEAN_DEG), 4, Vector((0, -1, 0))) @ Matrix.Rotation(math.radians(5.0), 4, "X")
    n_loc = Vector((math.sin(math.radians(HIT_AZ)), -math.cos(math.radians(HIT_AZ)), 0.0))
    n_w = (lean.to_3x3() @ n_loc).normalized()                     # surface normal at the hit (world)
    base0 = Vector((0.0, 0.0, Z0))
    prev = None
    for f in range(s, e + 1):
        t = tau[f]
        dt = max(0.0, t - ti)
        spin = CAN_ROT_Z + math.radians(-22.0 + 0.10 * t)            # logo turned a touch toward camera-left
        recoil = -n_w * 0.0011 * (1 - math.exp(-dt / 8.0)) * 1.0 + Vector((0, 0, 0.00004 * t))
        kick = Matrix.Rotation(math.radians(0.9) * (1 - math.exp(-dt / 10.0)), 4, n_w.cross(Vector((0, 0, 1))).normalized())
        M = Matrix.Translation(base0 + recoil) @ kick @ lean @ Matrix.Rotation(spin, 4, "Z")
        prev = s06.key_matrix(can, f, M, prev)
    lib.set_interp(can, "LINEAR")
    lib.lights_follow(ctx)
    s01.scale_lights(ctx, s06.LIGHT_GAIN * 0.85)     # 100 mm close-up: keep the pearl body grey, not blown white
    p4_lighting_s7(ctx)
    s01.p4b_rim(**P4B_S7["rim"])                     # phase 4b: one small hard specular rim, camera-right

    sc.frame_set(IMP)
    hit_w = base0 + lean.to_3x3() @ (n_loc * lib.CAN_R + Vector((0, 0, HIT_Z)))

    # ---- lower coils of the liquid helix (continuity with shot 6), almost frozen
    hroot, main, sec = s06.build_helix(ctx, s, e, can)
    for o in (hroot, main.data, sec.data):
        o.animation_data_clear()
    for f, deg in ((s, -150.0), (e, -154.0)):      # the coil arcs out from behind the can, bottom-left
        hroot.rotation_euler = (0, 0, math.radians(deg)); hroot.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(hroot, "LINEAR")
    for f, v in ((s, 0.45), (e, 0.50)):
        main.data.bevel_factor_start = v; main.data.keyframe_insert("bevel_factor_start", frame=f)
    main.data.bevel_factor_end = 1.0
    sec.hide_render = True
    for o in bpy.data.objects:
        if o.name.startswith("FX_S6_Glob"):
            o.hide_render = True
            if o.animation_data:
                o.animation_data_clear()
            o.hide_render = True

    # ---- the hero cube: orientation + contact position (box support distance along the normal)
    rnd = random.Random(7)
    R_cube = Euler((math.radians(18), math.radians(-27), math.radians(35))).to_matrix()
    half = Vector(CUBE) * 0.5
    axes = [R_cube.col[i] for i in range(3)]
    h_n = sum(abs(n_w.dot(axes[i])) * half[i] for i in range(3)) * 0.93           # rounded corners
    c_imp = hit_w + n_w * h_n
    tang = n_w.cross(Vector((0, 0, 1))).normalized()                                # sideways along the can
    v_in = (-n_w * 0.0040 + tang * 0.0006 + Vector((0, 0, -0.0004)))               # m per sim-frame
    w_ax = Vector((0.3, 1.0, 0.4)).normalized(); w_in = math.radians(0.9)

    def cube_M(f):
        t = tau[f] - ti
        Rr = Matrix.Rotation(w_in * t, 3, w_ax) @ R_cube
        return Matrix.Translation(c_imp + v_in * t) @ Rr.to_4x4()

    # ---- fracture plan (fix item 16): clustered seeds -> many small pieces at the contact, a few big ones
    # on the far side; conchoidal (bent, re-meshed) fracture faces; trapped air; cloudy feathered core
    contact_local = (R_cube.transposed() @ (-n_w)).normalized()
    seeds, cp_local = IF.seeds_clustered(CUBE, contact_local, n_small=20, n_mid=6, n_big=5, seed=3)
    field = IF.Field(cp_local, amp=0.0009, period=0.006, quiet=(0.0025, 0.012), seed=5)   # ~0.9 mm bend: curved shells
    mats = dict(shard=IF.mat_shard(), core=IF.mat_core(), bub=IF.mat_bubble(glow=2.5), dust=IF.mat_powder(),
                chip=IF.mat_shard("MAT_S7_IceChip", chip=0.35, max_depth=2.0))
    cube_bm = s06.rounded_cube_bm(CUBE, seed=77)                 # = the shot-6 hero cube (seed 77)
    core_bm = bmesh.new()
    bmesh.ops.create_icosphere(core_bm, subdivisions=3, radius=1.0)
    rc = random.Random(77 + 99)
    for v in core_bm.verts:                                       # lumpy, not a ball
        k = s06.CORE_K
        n3 = noise_lumps(v.co)
        v.co = Vector((v.co.x * CUBE[0] * k[0], v.co.y * CUBE[1] * k[1], v.co.z * CUBE[2] * k[2])) * (1.0 + 0.22 * n3)
    for f in core_bm.faces:
        f.smooth = True
    specs = IF.bubble_specs(CUBE, s06.CORE_K, n_tube=44, seed=9)
    placed = [IF.bubble_cell(sp, seeds, 0.0013) for sp in specs]
    placed += IF.big_bubbles(CUBE, s06.CORE_K, seeds, n=22, seed=11)    # the 0.7-1.3 mm ones that read on screen
    specs = [sp for ow, sp in placed if ow is not None]
    owner = [ow for ow, sp in placed if ow is not None]

    def tag_whole(bm, rd_from):
        lc = bm.faces.layers.float.new("cut"); lr = bm.verts.layers.float.new("rd")
        ll = bm.verts.layers.float_vector.new("lp")
        for f in bm.faces:
            f[lc] = 0.0
        for v in bm.verts:
            v[lr] = (v.co - rd_from).length; v[ll] = v.co.copy()

    def obj(name, bm, mat, parent=None):
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
        lib.link(o, mat); o.visible_shadow = False
        if parent is not None:
            s06.child(o, parent)
        return o

    # intact cube (same mesh / core / bubbles as the shards -> nothing pops at the swap)
    cb = cube_bm.copy(); tag_whole(cb, cp_local)
    cube = obj("FX_S7_Cube", cb, mats["shard"])
    kb = core_bm.copy(); tag_whole(kb, cp_local)
    obj("FX_S7_Cube_Core", kb, mats["core"], cube)
    obj("FX_S7_Cube_Air", IF.bubbles_bm(specs), mats["bub"], cube)
    prev = None
    for f in range(s, IMP + 1):
        prev = s06.key_matrix(cube, f, cube_M(f), prev)
    lib.set_interp(cube, "LINEAR")
    lib.show_between(cube, s, IMP)
    for ch in cube.children:
        lib.show_between(ch, s, IMP)

    # ---- shards
    M_imp = cube_M(IMP)
    v_t = v_in - n_w * v_in.dot(n_w)                                    # tangential part of the incoming velocity
    contact_w = hit_w
    for k in range(len(seeds)):
        bm = IF.fracture(cube_bm, seeds, k, field, L=0.0008, rnd=random.Random(100 + k))
        if bm is None:
            continue
        c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
        bm.normal_update()
        for v in bm.verts:                                              # 20 um inset: neighbours never share a
            v.co += -v.normal * 0.00002 - c                             # surface -> a real thin air film (crack)
        rad = max(v.co.length for v in bm.verts)                        # shard "radius"
        # small near-contact pieces are crushed / micro-cracked: chip shading (whiter, shallower escape)
        o = obj(f"FX_S7_Shard{k:02d}", bm, mats["shard"] if rad > 0.0040 else mats["chip"])
        kc = IF.fracture(core_bm, seeds, k, field, L=0.0008, rnd=random.Random(200 + k), shrink=0.05)
        if kc is not None and len(kc.verts) >= 8:
            for v in kc.verts:
                v.co -= c
            co = obj(f"FX_S7_Shard{k:02d}_Core", kc, mats["core"], o)
            lib.show_between(co, IMP, e + 1)
        elif kc is not None:
            kc.free()
        mine = [sp for sp, ow in zip(specs, owner) if ow == k]
        if mine:
            ab = obj(f"FX_S7_Shard{k:02d}_Air", IF.bubbles_bm(mine, offset=c), mats["bub"], o)
            lib.show_between(ab, IMP, e + 1)
        if rad > 0.0045:                                                 # un-separated crack sheets in the big pieces
            kb2 = IF.cracks_bm(seeds, k, CUBE, random.Random(300 + k), n=2 if rad > 0.007 else 1)
            if kb2 is not None:
                for v in kb2.verts:
                    v.co -= c
                cr = obj(f"FX_S7_Shard{k:02d}_Crack", kb2, mats["bub"], o)
                for f, sv in ((IMP, 0.25), (IMP + 2, 1.0)):              # the cracks run out in ~2 frames
                    cr.scale = (sv, sv, sv); cr.keyframe_insert("scale", frame=f)
                lib.show_between(cr, IMP, e + 1)
        p0 = M_imp @ c
        vol = max(1e-6, rad)
        away = (p0 - contact_w)
        away = away.normalized() if away.length > 1e-6 else n_w
        dirr = (away * 0.65 + n_w * 0.55 + random_axis(rnd) * 0.30)
        dirr.z = max(dirr.z, -0.25 * dirr.length)
        dirr.normalize()
        near = max(0.0, 1.0 - (p0 - contact_w).length / 0.03)
        spd = rnd.uniform(0.0016, 0.0032) * (1.0 + 0.9 * near) * (0.6 + 0.4 * min(1.6, 0.006 / vol))
        v = dirr * spd + v_t * 0.5                                      # keeps some of the cube's sideways momentum
        ax = random_axis(rnd); w = math.radians(rnd.uniform(0.8, 3.0)) * min(1.8, max(0.6, 0.006 / vol))
        R0 = M_imp.to_3x3()
        prev = None
        for f in range(IMP, e + 1):
            t = tau[f] - ti
            # crack first (first ~2 sim frames barely move), then fly; tiny drag
            tt = t - 1.2 * (1 - math.exp(-t / 1.2))
            p = p0 + v * tt * (1 - 0.0025 * tt) - Vector((0, 0, 0.5 * G7 * tt * tt))
            Rr = Matrix.Rotation(w * tt, 3, ax) @ R0
            prev = s06.key_matrix(o, f, Matrix.Translation(p) @ Rr.to_4x4(), prev)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, IMP, e + 1)
        for f, cv in ((IMP, 1.0), (IMP + 3, 0.55), (IMP + 10, 0.0)):   # crack film whitening fades as it opens
            o["crk"] = cv; o.keyframe_insert('["crk"]', frame=f)

    # ---- angular ice chips sprayed sideways along the can (log-uniform 0.5-3 mm) + an ice-dust cloud
    cmeshes = [IF.chip_mesh(f"FX_S7_Chip_Mesh{i}", 500 + i, elong=1.0 + 0.6 * (i % 3)) for i in range(8)]
    upv = n_w.cross(tang).normalized()
    for k in range(48):
        o = bpy.data.objects.new(f"FX_S7_Chip{k:02d}", cmeshes[k % 8])
        sc.collection.objects.link(o)
        lib.link(o, mats["chip"]); o.visible_shadow = False
        a = rnd.uniform(0, 2 * math.pi)
        spread = tang * math.cos(a) + upv * math.sin(a)                   # in the tangent plane
        r = math.exp(rnd.uniform(math.log(0.00045), math.log(0.0017)))
        if k < 4:
            r = rnd.uniform(0.0018, 0.0026)                               # a few bigger flakes
        dirr = (spread * 1.0 + n_w * rnd.uniform(0.15, 0.7)).normalized()
        spd = rnd.uniform(0.0030, 0.0072) * (0.0012 / r) ** 0.35
        p0 = contact_w + n_w * rnd.uniform(0.0014, 0.0035) + spread * rnd.uniform(0.0, 0.003)
        ax = random_axis(rnd); w = math.radians(rnd.uniform(3, 9))
        prev = None
        for f in range(IMP, e + 1, 2):
            t = tau[f] - ti
            p = p0 + dirr * spd * t - Vector((0, 0, 0.5 * G7 * t * t))
            M = Matrix.Translation(p) @ Matrix.Rotation(w * t, 4, ax) @ Matrix.Diagonal((r, r, r, 1.0))
            prev = s06.key_matrix(o, f, M, prev)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, IMP, e + 1)
    grains = []
    for k in range(2600):
        a = rnd.uniform(0, 2 * math.pi)
        spread = tang * math.cos(a) + upv * math.sin(a)
        p0 = contact_w + n_w * rnd.uniform(0.0006, 0.0030) + spread * rnd.uniform(0.0, 0.0025)
        d = (spread * rnd.uniform(0.35, 1.0) + n_w * rnd.uniform(0.15, 1.0) + random_axis(rnd) * 0.25).normalized()
        spd = math.exp(rnd.uniform(math.log(0.0004), math.log(0.0036)))
        r = rnd.uniform(0.00004, 0.00013) if rnd.random() < 0.85 else rnd.uniform(0.00013, 0.00030)
        grains.append((p0, d * spd, rnd.uniform(5.0, 24.0), r, d * spd * rnd.uniform(0.06, 0.16)))
    dust = IF.powder("FX_S7_IceDust", grains, mats["dust"], range(IMP, e + 2), lambda f: max(0.0, tau[f] - ti))
    dust.visible_shadow = False                     # 4b: no dust specks printed on the label by the hard ice spot
    lib.show_between(dust, IMP, e + 1)

    # ---- condensation beads + background floaters keep the animatic's random draws (own stream)
    rnd = animatic_rnd()

    # ---- condensation beads flicked off the label around the hit
    wmat = s01.mat_water_drop("MAT_S7_Drops")
    # 4b r2: the same clear skin + analytic window catch-light as the beads (the s06 glass blend read as hollow
    # dark rings against the bright can and the dark set); a weaker Fresnel skin so the rim does not mirror black
    p4b_clean_beads(ctx, name="MAT_S7_Drops", skin=P4B_S7["drop_skin"])
    dm = s06.drop_mesh("FX_S7_Drop_Mesh")
    for k in range(26):
        a = rnd.uniform(-1.1, 1.1)
        dz = rnd.uniform(-0.022, 0.022)
        az = math.radians(HIT_AZ) + a * 0.55
        nl = Vector((math.sin(az), -math.cos(az), 0.0))
        p0 = base0 + lean.to_3x3() @ (nl * (lib.CAN_R + 0.0008) + Vector((0, 0, HIT_Z + dz)))
        nw = lean.to_3x3() @ nl
        r = rnd.uniform(0.0005, 0.0014)
        v = nw * rnd.uniform(0.0008, 0.0022) + tang * a * 0.0006
        f0 = IMP + int(abs(a) * 4)
        o = bpy.data.objects.new(f"FX_S7_Drop{k:02d}", dm); sc.collection.objects.link(o)
        lib.link(o, wmat)
        o.visible_shadow = False                    # 4b: glass drops threw black specks on the label (no caustics)
        for f in range(IMP, e + 1, 3):
            t = max(0.0, tau[f] - tau[f0])
            o.location = p0 + v * t - Vector((0, 0, 0.5 * G7 * t * t))
            vn = v - Vector((0, 0, G7 * t))                          # current velocity: stretch / aim follow the arc
            st = 1.0 + min(0.5, 250 * vn.length)
            o.scale = (r, r, r * st)
            o.rotation_euler = vn.to_track_quat("Z", "Y").to_euler()
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, f0, e + 1)

    # ---- out-of-focus background floaters (continuity with shot 6)
    bg = [("orange", Vector((-0.11, 0.26, Z0 + 0.13))), ("lemon", Vector((0.17, 0.32, Z0 + 0.05))),
          ("ice", Vector((0.19, 0.40, Z0 + 0.105))), ("ice", Vector((-0.16, 0.30, Z0 + 0.02)))]
    for k, (kind, p) in enumerate(bg):
        if kind == "ice":
            o = s06.make_ice_cube(f"FX_S7_BgIce{k}", CUBE, seed=40 + k)
        else:
            o = s06.make_citrus(f"FX_S7_Bg{kind.title()}{k}", kind, seed=40 + k)
        e0 = Euler((math.radians(rnd.uniform(50, 80)), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28)))
        ax = random_axis(rnd)
        for f in (s, e):
            t = tau[f]
            M = Matrix.Translation(p + Vector((0.00004 * t, 0, 0))) @ Matrix.Rotation(math.radians(0.25) * t, 4, ax) @ e0.to_matrix().to_4x4()
            s06.key_matrix(o, f, M)
        lib.set_interp(o, "LINEAR")

    # ---- glint light for the ice facets (rig space = camera-relative)
    gl = s01.add_glint_light(ctx, "LGT_S7_Glint", (0.30, -0.25, 0.28), (0, 0, 0.09), energy=P4_S7["glint"], size=0.035)
    s06.child(gl, ctx.rig)
    s06.add_refraction_env(ctx)

    p4_caustics_s7(ctx, mats)

    # ---- camera: 100 mm, f/8, slow push-in + drift right with the burst; focus on the hit
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=8.0)
    cam.data.clip_start = 0.01
    look = hit_w + n_w * 0.012
    for f in range(s, e + 1):
        u = (f - s) / (e - s)
        k = 0.55 * u + 0.45 * (3 * u * u - 2 * u ** 3)
        dist = 0.62 - 0.10 * k
        az = math.radians(-6.0 + 9.0 * k)
        el = math.radians(6.0 - 2.0 * k)
        tgt = look + Vector((0.006 * k, 0.0, -0.002 * k))
        cam.location = tgt + dist * Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el)))
        aim.location = tgt.copy()
        if f in SHAKE:                                  # micro impact shake (cam dx, cam dz, aim dx, aim dz)
            cdx, cdz, adx, adz = SHAKE[f]
            cam.location += Vector((cdx, 0, cdz)); aim.location += Vector((adx, 0, adz))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    foc = s06.new_empty("CAM_S7_Focus", hit_w + n_w * 0.006)
    cam.data.dof.focus_object = foc


def random_axis(rnd):
    return s06.random_axis(rnd)


# ---------------------------------------------------------------- phase 4 (items 23 / 24), see s06 phase 4 note
# rig space = world here (the rig follows the can, camera at ~-Y). The ice is on the can's camera-right flank.
P4_S7 = dict(key=2.0, rim=0.5, strip=1.6, rim_spread=0.5, beads=0.25, beads_clear=0.65,   # 4b: rim_spread 0.8 -> 0.5
             glint=1.0,     # was 2.2: on top of the phase 4 rig it filled the hero cube milky-white (tested, f690)
             back=dict(loc=(0.0, 0.55, 0.10), size=(0.45, 0.40), energy=1.0),
             # ice caustics (item 23): a hard spot from front-right whose light crosses the flying shards before it
             # lands on the can (light-linked to the body only). The body is pearl METAL (no diffuse response), so
             # the spot is glossy-visible: its broad sheen right of centre carries the shards' caustic nets/shadows
             spot=dict(loc=(0.36, -0.03, 0.13), tgt=(0.023, -0.023, 0.10), energy=12.0, radius=0.002, cone_deg=20.0,
                       glossy=True),
             caus=dict(lo=0.9, hi=3.0, scale=520.0, width=0.10))   # 4b: lo 0.6 -> 0.8 -> 0.9 (r2), shard shadows read as grey grime


# ---------------------------------------------------------------- phase 4b (surface fixes)
# Dark streaks / black specks over the logo after phase 4 came from (render tests, 960x540 crops f700 / f790):
#   1. the condensation: true IOR-1.33 glass beads + 1-2 cm run-off trails refract / mirror the dark underside of the
#      set (and run out of bounces) under the big key -> dark beads and vertical grime streaks on the print
#   2. hard shadows of the flicked glass drops and the ice dust from the small ice-caustic spot -> black specks
# Fix: no trails; the beads become clear water lenses (straight-through transparent core = the clean label shows
# through, Fresnel skin, an analytic catch-light of the key softbox, a faint bright caustic low in the footprint),
# never a dark core; drops / dust cast no shadow; the shard shadows keep their caustic net but are lighter.
P4B_S7 = dict(win=dict(direction=(-0.85, -0.55, 0.75), half=(0.34, 0.26), soft=0.5, radiance=60.0),
              skin_rough=0.04, skin=0.6, drop_skin=0.35, transp_bounces=64,
              # r2: the 7 cm disk at radiance 2 vanished after scale_lights(0.85): same thin rectangle as shots 4 / 5
              rim=dict(keep="LGT_Rim_Orange_R", off="LGT_Rim_Orange_L", shape="RECTANGLE", size=(0.035, 0.26),
                       radiance=12.0))


def p4b_clean_beads(ctx, name="FX_Condensation_MAT", skin=None):
    from fx import print_lens
    m = bpy.data.materials.get(name)
    if m is None:
        return None
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    out = [n for n in N if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    geo = N.new("ShaderNodeNewGeometry")
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    tr = N.new("ShaderNodeBsdfTransparent")
    # lower flank of the bead focuses the top light: a faint bright crescent (x1.12), upper flank in its own shade
    sz = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sz.inputs[0])
    tint = N.new("ShaderNodeMapRange"); tint.interpolation_type = "SMOOTHSTEP"
    tint.inputs["From Min"].default_value = -0.65; tint.inputs["From Max"].default_value = 0.55
    tint.inputs["To Min"].default_value = 1.12; tint.inputs["To Max"].default_value = 0.97
    L(sz.outputs["Z"], tint.inputs["Value"])
    L(tint.outputs["Result"], tr.inputs["Color"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = P4B_S7["skin_rough"]
    fs = N.new("ShaderNodeMath"); fs.operation = "MULTIPLY"
    fs.inputs[1].default_value = P4B_S7["skin"] if skin is None else skin
    L(fr.outputs[0], fs.inputs[0])
    skin = N.new("ShaderNodeMixShader"); L(fs.outputs[0], skin.inputs[0])
    L(tr.outputs[0], skin.inputs[1]); L(gl.outputs[0], skin.inputs[2])
    sh = print_lens._window_reflection(N, L, geo, fr, skin.outputs[0], **P4B_S7["win"])
    m.cycles.emission_sampling = "NONE"
    L(sh, out.inputs["Surface"])
    m["p4_clear"] = True
    return m


def p4_lighting_s7(ctx):
    s06.p4_rig(ctx, key_gain=P4_S7["key"], rim_gain=P4_S7["rim"], strip_gain=P4_S7["strip"],
               rim_spread=P4_S7["rim_spread"])


def p4_caustics_s7(ctx, mats):
    """Amber back panel behind the helix (backlit drink) + ice caustics on the SHARDS only: their shadow rays
    carry a caustic net (object coords -> it tumbles with each shard; first transparent hit only, so a thick
    shard does not compound the gain) and the caustic spot throws those nets + the shards' hard shadows across
    the label. The intact hero cube (same material) keeps visible_shadow off, so it stays clear."""
    liq = [o for o in bpy.data.objects if o.name in ("FX_S6_Helix", "FX_S6_Helix2")]
    s06.p4_back_light(ctx, receivers=liq, **P4_S7["back"])

    def vec(nt):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        return tc.outputs["Object"]
    s06.caustic_shadow(mats["shard"], (1.0, 1.0, 1.0), vec, first_only=True, **P4_S7["caus"])
    casters = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("FX_S7_Shard")
               and not o.name.endswith(("_Core", "_Air", "_Crack"))
               and o.active_material == mats["shard"]]     # chips: plain glass would cast black
    s06.caustics_shadow_on(casters)
    spot = s06.p4_caustic_spot(ctx, receivers=[ctx.body], name="LGT_P4_S7_IceSpot", **P4_S7["spot"])
    # 4b r2 (f700-705 grey smudge left of the cube = an opaque shadow in this hard spot, render test: gone with
    # the spot off): shadow linking, so only the caustic-net shards block the spot; every other object (cube core
    # / air / crack meshes, chips, drops, dust) lets it through
    spot = spot if spot is not None else bpy.data.objects.get("LGT_P4_S7_IceSpot")
    if spot is not None:
        bc = bpy.data.collections.new("S7_IceSpot_Blockers")
        for o in casters:
            bc.objects.link(o)
        spot.light_linking.blocker_collection = bc
    # 4b r2: the actual cause of the smudge (render test f700, crop 300-480 x 100-340): shadow rays crossing a
    # thick, many-faced shard ran out of transparent bounces (8) and came back OPAQUE. 64 lets the caustic net
    # through as designed (lib.setup_render does not set this; shot 7 only)
    ctx.sc.cycles.transparent_max_bounces = P4B_S7["transp_bounces"]


def animatic_rnd():
    """random.Random(7) advanced exactly as the animatic build did before its condensation beads (26
    shards x [axis, uniform, axis, uniform], 70 chips / powder x 9 draws), so the beads and the
    out-of-focus citrus / ice floaters land and spin exactly as in the approved animatic."""
    r = random.Random(7)
    for _ in range(26):
        random_axis(r); r.uniform(0, 1); random_axis(r); r.uniform(0, 1)
    for _ in range(70):
        for _ in range(6):
            r.uniform(0, 1)
        random_axis(r); r.uniform(0, 1)
    return r
