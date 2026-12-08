"""Shot 7 (f660-810, 0:22-0:27) "Ice shatter".

Ultra slow motion, 100 mm.  The hero ice cube from the end of shot 6 drifts in from camera-right
and strikes the upper flank of the hanging can (just beside the MAC logo).  On contact (IMP) the
intact cube is swapped for its pre-cut Voronoi shards (same rounded cube, cut by bisect planes,
cloudy core cut with it): for two frames they only crack apart, then they spread in a slow-mo
burst away from the can, each spinning on its own axis, with fine ice chips sprayed sideways along
the can, a puff of white frost powder at the contact and condensation beads flicked off the label.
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
from shots import s01, s04, s06

SHOT = dict(id=7)

IMP = 694                      # first frame of contact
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


# ---------------------------------------------------------------- voronoi shards
def _cell(src_bm, seed, seeds):
    """Convex Voronoi cell of `seed` clipped out of a copy of src_bm (closed, cut faces filled)."""
    bm = src_bm.copy()
    for o in seeds:
        if o is seed:
            continue
        d = o - seed
        if d.length < 1e-6:
            continue
        mid = (o + seed) * 0.5
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=mid, plane_no=d.normalized(), clear_outer=True)
        bnd = [e for e in bm.edges if e.is_boundary]
        if bnd:
            res = bmesh.ops.holes_fill(bm, edges=bnd, sides=0)
            for f in res["faces"]:
                f.smooth = False
                for e in f.edges:
                    e.smooth = False
        if not bm.verts:
            break
    return bm


def make_shards(name, size, n, bias_dir, seed=0):
    """Returns [(mesh, core_mesh_or_None, centroid)] in cube-local metres. Seeds cluster toward
    bias_dir (the contact side) so the pieces there are smaller."""
    rnd = random.Random(seed)
    hx, hy, hz = (s / 2 for s in size)
    seeds = []
    while len(seeds) < n:
        p = Vector((rnd.uniform(-hx, hx), rnd.uniform(-hy, hy), rnd.uniform(-hz, hz)))
        w = 0.5 + 0.5 * p.normalized().dot(bias_dir) if p.length > 1e-6 else 0.5
        if rnd.random() < 0.25 + 0.75 * w:
            seeds.append(p * 0.92)
    cube = s06.rounded_cube_bm(size, seed=77)
    core = bmesh.new()
    bmesh.ops.create_icosphere(core, subdivisions=2, radius=1.0)
    rc = random.Random(77 + 99)
    for v in core.verts:
        k = s06.CORE_K
        v.co = Vector((v.co.x * size[0] * k[0], v.co.y * size[1] * k[1], v.co.z * size[2] * k[2]))
        v.co *= 1.0 + rc.uniform(-0.15, 0.15)
    out = []
    for i, sd in enumerate(seeds):
        cb = _cell(cube, sd, seeds)
        if len(cb.verts) < 4:
            cb.free(); continue
        c = sum((v.co for v in cb.verts), Vector()) / len(cb.verts)
        for v in cb.verts:
            v.co -= c
        me = bpy.data.meshes.new(f"{name}{i:02d}"); cb.to_mesh(me); cb.free()
        cc = _cell(core, sd, seeds)
        cme = None
        if len(cc.verts) >= 4:
            for v in cc.verts:
                v.co -= c
            cme = bpy.data.meshes.new(f"{name}{i:02d}_Core"); cc.to_mesh(cme)
            cme.shade_smooth()
        cc.free()
        out.append((me, cme, c))
    cube.free(); core.free()
    return out


def mat_powder(name="MAT_S7_Powder"):
    """Crushed ice / frost dust: bright, rough, slightly translucent."""
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.96, 0.97, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Transmission Weight"].default_value = 0.55
    b.inputs["IOR"].default_value = 1.31
    b.inputs["Subsurface Weight"].default_value = 0.3
    return m


def chip_mesh(name, seed):
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co *= rnd.uniform(0.6, 1.3)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


# ---------------------------------------------------------------- shot 7
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[7]           # 660, 810
    sc = ctx.sc
    sc.cycles.volume_biased = True
    ctx.floor.visible_camera = False       # mid-air (same void as shot 6), can still reflects the warm floor
    tau = make_tau(s, e)
    ti = tau[IMP]

    s04.cold_can(ctx, density=0.45)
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

    ice_m = s06.ice_mats()
    cube = s06.make_ice_cube("FX_S7_Cube", CUBE, seed=77)
    prev = None
    for f in range(s, IMP + 1):
        prev = s06.key_matrix(cube, f, cube_M(f), prev)
    lib.set_interp(cube, "LINEAR")
    lib.show_between(cube, s, IMP)
    for ch in cube.children:
        lib.show_between(ch, s, IMP)

    # ---- shards
    contact_local = (R_cube.transposed() @ (-n_w)).normalized()
    shards = make_shards("FX_S7_Shard", CUBE, 26, contact_local, seed=3)
    M_imp = cube_M(IMP)
    v_t = v_in - n_w * v_in.dot(n_w)                                    # tangential part of the incoming velocity
    contact_w = hit_w
    for k, (me, cme, c) in enumerate(shards):
        o = bpy.data.objects.new(f"FX_S7_Shard{k:02d}", me); sc.collection.objects.link(o)
        lib.link(o, ice_m["clear"]); o.visible_shadow = False
        if cme is not None:
            co = bpy.data.objects.new(f"FX_S7_Shard{k:02d}_Core", cme); sc.collection.objects.link(co)
            lib.link(co, ice_m["core"]); s06.child(co, o); co.visible_shadow = False
            lib.show_between(co, IMP, e + 1)
        p0 = M_imp @ c
        vol = max(1e-6, max(v.co.length for v in me.vertices))          # shard "radius"
        away = (p0 - contact_w)
        away = away.normalized() if away.length > 1e-6 else n_w
        dirr = (away * 0.65 + n_w * 0.55 + random_axis(rnd) * 0.30)
        dirr.z = max(dirr.z, -0.25 * dirr.length)
        dirr.normalize()
        near = max(0.0, 1.0 - (p0 - contact_w).length / 0.03)
        spd = rnd.uniform(0.0016, 0.0032) * (1.0 + 0.9 * near) * (0.6 + 0.4 * min(1.0, 0.006 / vol))
        v = dirr * spd + v_t * 0.5                                      # keeps some of the cube's sideways momentum
        ax = random_axis(rnd); w = math.radians(rnd.uniform(0.8, 3.0))
        R0 = M_imp.to_3x3()
        prev = None
        for f in range(IMP, e + 1):
            t = tau[f] - ti
            # crack first (first ~2 sim frames barely move), then fly; tiny drag
            tt = t - 1.2 * (1 - math.exp(-t / 1.2))
            p = p0 + v * tt * (1 - 0.0025 * tt)
            Rr = Matrix.Rotation(w * tt, 3, ax) @ R0
            prev = s06.key_matrix(o, f, Matrix.Translation(p) @ Rr.to_4x4(), prev)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, IMP, e + 1)

    # ---- fine ice chips sprayed sideways along the can + frost powder at the contact
    chips_mat = ice_m["clear"]
    powder = mat_powder()
    cmeshes = [chip_mesh(f"FX_S7_Chip_Mesh{i}", i) for i in range(4)]
    upv = n_w.cross(tang).normalized()
    for k in range(70):
        powder_p = k >= 34
        o = bpy.data.objects.new(f"FX_S7_{'Powder' if powder_p else 'Chip'}{k:02d}", cmeshes[k % 4])
        sc.collection.objects.link(o)
        lib.link(o, powder if powder_p else chips_mat); o.visible_shadow = False
        a = rnd.uniform(0, 2 * math.pi)
        spread = tang * math.cos(a) + upv * math.sin(a)                   # in the tangent plane
        if powder_p:
            r = rnd.uniform(0.00025, 0.0006)
            dirr = (spread * 0.7 + n_w * rnd.uniform(0.3, 0.9)).normalized()
            spd = rnd.uniform(0.0008, 0.0026)
        else:
            r = rnd.uniform(0.0005, 0.0013)
            dirr = (spread * 1.0 + n_w * rnd.uniform(0.15, 0.6)).normalized()
            spd = rnd.uniform(0.0035, 0.0075)
        p0 = contact_w + n_w * rnd.uniform(0.0014, 0.0035) + spread * rnd.uniform(0.0, 0.003)
        ax = random_axis(rnd); w = math.radians(rnd.uniform(3, 9))
        prev = None
        for f in range(IMP, e + 1, 2):
            t = tau[f] - ti
            p = p0 + dirr * spd * t * (1 - 0.004 * t if powder_p else 1.0)
            M = Matrix.Translation(p) @ Matrix.Rotation(w * t, 4, ax) @ Matrix.Diagonal((r, r * 0.8, r * 0.65, 1.0))
            prev = s06.key_matrix(o, f, M, prev)
        lib.set_interp(o, "LINEAR")
        lib.show_between(o, IMP, e + 1)

    # ---- condensation beads flicked off the label around the hit
    wmat = s01.mat_water_drop("MAT_S7_Drops")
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
        for f in range(IMP, e + 1, 3):
            t = max(0.0, tau[f] - tau[f0])
            o.location = p0 + v * t
            st = 1.0 + min(0.5, 250 * v.length)
            o.scale = (r, r, r * st)
            o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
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
    gl = s01.add_glint_light(ctx, "LGT_S7_Glint", (0.30, -0.25, 0.28), (0, 0, 0.09), energy=2.2, size=0.035)
    s06.child(gl, ctx.rig)
    s06.add_refraction_env(ctx)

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
