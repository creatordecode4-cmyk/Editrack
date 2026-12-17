"""
s4_flower.py  -  Scene 4 (frames 336-455): out of the tunnel onto cream paper. Three daisies drawn in
                 brown ink turn into real 3D flowers one by one (object-space shader wipe); the bee
                 arrives tail-first (time is still running backwards) and settles on the hero flower.
                 Frame 455 is held for scene 5's freeze.

Usage:  python3 scripts/s4_flower.py -- --frames 336,396,455 --scale 50 --samples 20 [--save]
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix, Quaternion
from common import *
from assets import *

START, END = 336, 455
# daisy: (location, scale, facing tilt x, z-roll, wipe start, wipe end, reverse direction)
DAISIES = [
    dict(name="HERO", loc=(0.55, -0.50, 0.14), s=1.0, tilt=-14, roll=10, w0=386, w1=424, rev=True, seed=3, stem=1.6),
    dict(name="LEFT", loc=(-0.82, -0.36, -0.08), s=0.80, tilt=-8, roll=-25, w0=350, w1=380, rev=False, seed=7, stem=1.4),
    dict(name="TOP", loc=(-0.12, -0.28, 0.50), s=0.62, tilt=-20, roll=40, w0=367, w1=396, rev=False, seed=11, stem=2.0),
]
LAND = 440


def build():
    sc = reset_scene()
    sc.frame_start, sc.frame_end = START, END
    set_world(sc, (1.0, 0.92, 0.78), 0.55)
    col = collection("COL_Set")
    S = {"sc": sc}
    plane("SET_PaperWall", 40, 24, loc=(0, 0, 0), rot=(math.radians(90), 0, 0),
          mat=mat_paper("MAT_PaperWall", CREAM, bump=0.5), col=col)
    S["daisies"] = []
    for d in DAISIES:
        dz = build_daisy("DZ_" + d["name"], col, n_petals=21 if d["name"] == "HERO" else 19, seed=d["seed"], wipe=True,
                         stem_len=d["stem"], stem_mode="side", stem_bend=0.06 * (1 if d["seed"] % 2 else -1))
        r = dz["root"]
        r.location = d["loc"]
        r.scale = (d["s"],) * 3
        # flower faces the camera (-Y), tipped a little up, rolled so no two match
        r.rotation_euler = Euler((math.radians(90 + d["tilt"]), math.radians(d["roll"] * 0.3), math.radians(d["roll"] * 0.2)), "XYZ")
        if d["rev"]:
            dz["wipe"].rotation_euler = (0, 0, math.pi)
        dz["cfg"] = d
        S["daisies"].append(dz)
    S["bee"] = build_bee(col, scale=1.0)
    # pollen dust near the hero flower
    bm = bmesh.new()
    rng = random.Random(4)
    for i in range(46):
        p = Vector((0.55 + rng.gauss(0.25, 0.35), -0.55 + rng.uniform(-0.25, 0.2), 0.2 + rng.gauss(0.05, 0.3)))
        r = rng.uniform(0.0018, 0.0045)
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(p))
    me = bpy.data.meshes.new("FX_Pollen")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_simple("MAT_PollenDust", "#F0B41A", 0.8, Emission_Color=hexc("#F0B41A"), Emission_Strength=0.6))
    S["pollen"] = bpy.data.objects.new("FX_Pollen", me)
    col.objects.link(S["pollen"])
    # leaf-shadow gobo: out-of-frame foliage between the sun and the page (seen only as soft shadows)
    gm = mat_simple("MAT_Gobo", "#101010", 1.0)
    bm = bmesh.new()
    rng = random.Random(9)
    for i in range(34):
        c = Vector((-2.6 + rng.uniform(-1.6, 1.6), -3.2 + rng.uniform(-0.4, 0.4), 2.3 + rng.uniform(-1.3, 1.5)))
        mm = Matrix.Translation(c) @ Euler((rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3))).to_matrix().to_4x4() \
            @ Matrix.Diagonal((rng.uniform(0.18, 0.4), rng.uniform(0.07, 0.14), 1, 1))
        bmesh.ops.create_circle(bm, cap_ends=True, segments=10, radius=1.0, matrix=mm)
    me = bpy.data.meshes.new("LGT_Gobo_Leaves")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(gm)
    gobo = bpy.data.objects.new("LGT_Gobo_Leaves", me)
    col.objects.link(gobo)
    gobo.visible_camera = gobo.visible_glossy = gobo.visible_transmission = False
    lc = collection("COL_Lights")
    S["key"] = area_light("LGT_Key_Sun", (-4.2, -5.2, 4.0), (0.2, 0, 0.1), (1.3, 1.3), 2300, (1.0, 0.93, 0.80), lc)
    S["fill"] = area_light("LGT_Fill_Bounce", (3.5, -4.0, -0.5), (0.4, 0, 0.1), (4, 4), 160, (1.0, 0.9, 0.78), lc, glossy=False)
    S["cam"] = make_camera(sc, "CAM_Flower", 100, 0.5)
    return S


def flower_frame(dz):
    """World position of the disc top + flower normal for a daisy."""
    r = dz["root"]
    m = r.matrix_world if r.matrix_world != Matrix.Identity(4) else Matrix.LocRotScale(r.location, r.rotation_euler, r.scale)
    m = Matrix.LocRotScale(r.location, r.rotation_euler, r.scale)
    n = (m.to_3x3() @ Vector((0, 0, 1))).normalized()
    top = m @ Vector((0.012, 0.004, 0.04))
    return top, n, m


def animate(S):
    cam, bee = S["cam"], S["bee"]
    hero = S["daisies"][0]
    top, n, m = flower_frame(hero)
    # ---- wipes: move each wipe empty across its flower (object-space gradient mask)
    for dz in S["daisies"]:
        c = dz["cfg"]
        sgn = -1 if c["rev"] else 1
        for f in range(START - 1, END + 2):
            k = smooth((f - c["w0"]) / (c["w1"] - c["w0"]))
            key_tf(dz["wipe"], f, loc=(sgn * lerp(-0.34, 0.36, k), 0, 0))
    # ---- bee: lands at LAND. Path is authored forward (take-off), then played backwards.
    land_pos = top + n * 0.036
    fwd_land = (m.to_3x3() @ Vector((-0.85, 0.5, 0))).normalized()          # bee looks up-left across the disc
    side = n.cross(fwd_land).normalized()
    q_land = Matrix((fwd_land, side, n)).transposed().to_quaternion()
    p0 = land_pos
    p1 = land_pos + n * 0.35 + Vector((0.15, 0, 0.12))
    p2 = Vector((1.9, -0.9, 0.95))
    p3 = Vector((3.0, -1.2, 1.25))
    f_in = 388                                                               # first frame the bee is on its way
    for f in range(START - 1, END + 2):
        if f >= LAND:
            pos, q = land_pos + n * 0.004 * math.exp(-(f - LAND) / 3.0) * math.cos((f - LAND) * 0.9), q_land
            flap = 0.0
            fold = smooth((f - LAND - 2) / 9.0)
        else:
            u = clamp01((LAND - f) / (LAND - f_in))        # 0 at landing, 1 far away
            e = u ** 1.6                                    # decelerates into the landing
            a, b, c, d = (1 - e) ** 3, 3 * e * (1 - e) ** 2, 3 * e * e * (1 - e), e ** 3
            pos = p0 * a + p1 * b + p2 * c + p3 * d
            e2 = min(1.0, e + 0.02)
            a, b, c, d = (1 - e2) ** 3, 3 * e2 * (1 - e2) ** 2, 3 * e2 * e2 * (1 - e2), e2 ** 3
            ahead = p0 * a + p1 * b + p2 * c + p3 * d
            vel = (ahead - pos)
            fwd = vel.normalized() if vel.length > 1e-6 else fwd_land    # faces where it "came from": flies tail-first
            fwd = (fwd + Vector((0, -0.25, 0.1))).normalized()
            up = Vector((0, -0.35, 1)).normalized()
            sd = up.cross(fwd).normalized()
            up2 = fwd.cross(sd).normalized()
            q_fly = Matrix((fwd, sd, up2)).transposed().to_quaternion()
            q = q_fly.slerp(q_land, smooth(1 - u * 3.2))
            pos = pos + Vector((0.012 * math.sin(f * 0.9), 0, 0.016 * math.sin(f * 1.3 + 1))) * min(1.0, u * 4)
            flap, fold = 1.0, 0.0
        r = bee["root"]
        r.rotation_mode = "QUATERNION"
        r.location, r.rotation_quaternion = pos, q
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_quaternion", frame=f)
        pose_wings(bee, f, flap=flap, fold=fold)
    # ---- camera: wide on the drawings, slow push + drift onto the hero flower
    for f in range(START - 1, END + 2):
        t = (f - START) / (END - START)
        e = smoother(t)
        pos = vlerp((-0.15, -7.0, 0.24), (0.52, -4.15, 0.20), e)
        tgt = vlerp((-0.05, 0.0, 0.16), (0.60, -0.45, 0.16), e)
        fp = vlerp((-0.3, -0.35, 0.1), top, smooth((f - 372) / 40.0))
        set_cam(cam, f, pos, tgt, focus=(Vector(fp) - Vector(pos)).length, lens=100,
                fstop=lerp(0.9, 0.45, e), shake_amp=0.0035, seed=4)


if __name__ == "__main__":
    a = parse_args()
    S = build()
    sc = setup_render(S["sc"], a.scale, a.samples)
    animate(S)
    frames = a.frame_list or [START, 396, END]
    if a.save:
        os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
        sc.frame_set(frames[0])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "s4_flower.blend"))
    render_frames(sc, frames, a.out or os.path.join(ROOT, "output", "frames"), None)
