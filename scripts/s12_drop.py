"""
s12_drop.py  -  Scene 1 (frames 0-95)   honey drop falls in slow-mo and freezes just above the paper
                Scene 2 (frames 96-215) time runs backwards: the drop climbs its own thread to the dipper,
                                        the dipper returns to the jar, the camera dives through the glass into the honey

Usage:  python3 scripts/s12_drop.py -- --frames 0,48,95 --scale 50 --samples 20 [--save]

"Rewind" is done by time-remapping: the drop/thread are functions of story time s (0 = bead on the
dipper, 1 = drop just above the paper). Scene 1 plays s forward and ramps it to a stop; scene 2 plays it back.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, Euler, Matrix
from common import *
from assets import *

START, FREEZE, REWIND, MERGE, END = 0, 72, 96, 134, 215
D0 = Vector((-0.25, 0.0, 0.95))            # dipper tip while it drips over the paper
JAR = Vector((1.25, 0.35, 0.0))
DIP_IN = Vector((1.36, 0.46, 0.30))         # dipper tip when it is back inside the honey
Z_BEAD, Z_LAND, R_DROP = 0.855, 0.079, 0.034


def build():
    sc = reset_scene()
    sc.frame_start, sc.frame_end = START, END
    set_world(sc, (1.0, 0.92, 0.78), 0.5)
    col = collection("COL_Set")
    S = {"sc": sc}
    sweep("SET_PaperSweep", 44, 7.5, 9, radius=2.2, mat=mat_paper("MAT_PaperSweep", CREAM, bump=0.45), col=col)

    honey_mat = mat_honey("MAT_Honey", density=6.5, color=(0.97, 0.73, 0.08))
    jar = build_jar(col, with_lid=False, mats=dict(honey=honey_mat), n_bubbles=130)
    jar["root"].location = JAR
    jar["root"].rotation_euler = (0, 0, math.radians(-24))     # label turned toward the opening camera
    S["jar"] = jar
    lid = build_lid(col)
    lid.location = (2.25, 1.15, 0.05)
    lid.rotation_euler = (0, 0, 0.4)

    thread_mat = mat_honey("MAT_HoneyThread", density=13.0, color=(0.97, 0.75, 0.08), glow=0.05)
    dip = build_dipper(col, honey_mat=mat_honey("MAT_HoneyCoat", density=16.0, glow=0.04))
    S["dip"] = dip
    S["thread"] = lathe("FX_Thread", strand_profile(0.93, 0.5), segs=28, col=col, mat=thread_mat)
    S["thread"].location = (D0.x, D0.y, 0)

    lc = collection("COL_Lights")
    # soft daylight key from upper left, a little behind the subject so the honey is backlit
    S["key"] = area_light("LGT_Key_Window", (-3.2, 2.2, 4.6), (0.0, 0.0, 0.3), (3.2, 3.2), 900, (1.0, 0.94, 0.84), lc)
    S["rim"] = area_light("LGT_Rim_Warm", (2.6, 3.6, 1.6), (D0.x, 0, 0.5), (0.8, 2.0), 260, (1.0, 0.80, 0.52), lc)
    S["front"] = area_light("LGT_Front_Fill", (-1.5, -4.0, 2.2), (0.3, 0, 0.4), (3.0, 2.0), 90, (1.0, 0.95, 0.88), lc, glossy=False)
    S["cam"] = make_camera(sc, "CAM_Drop", 90, 0.4)
    return S


# ---- story time ---------------------------------------------------------------------
def story(f):
    """0 = bead hanging on the dipper, 1 = drop frozen 4 mm above the paper."""
    if f <= FREEZE:
        u = f / FREEZE
        u1 = 0.80                               # time starts to stall at 80 %
        s = u if u < u1 else u1 + (u - u1) - (u - u1) ** 2 / (2 * (1 - u1))
        return s / (u1 + (1 - u1) / 2)
    if f < REWIND:
        return 1.0
    v = clamp01((f - REWIND) / (MERGE - REWIND))
    return 1.0 - v ** 1.7                       # eases out of the freeze, then rewinds fast


def drop_z(s):
    return Z_BEAD - (Z_BEAD - Z_LAND) * s * s   # accelerating fall (slow-motion gravity)


def dip_tip(f):
    return Vector(spline([(128, tuple(D0)), (150, (0.42, 0.22, 1.24)), (172, (DIP_IN.x, DIP_IN.y, 1.14)),
                          (198, tuple(DIP_IN))], f))


def dip_rot(f):
    return spline([(128, (math.radians(8), math.radians(20), 0.0)), (172, (math.radians(5), math.radians(10), 0.3)),
                   (198, (math.radians(4), math.radians(7), 0.5))], f)


CAM_POS = [(0, (-0.50, -2.5, 0.96)), (30, (-0.48, -2.3, 0.74)), (72, (-0.36, -1.55, 0.17)), (95, (-0.26, -1.5, 0.165)),
           (112, (-0.30, -1.9, 0.42)), (134, (-0.22, -2.6, 0.86)), (160, (0.5, -3.3, 1.02)), (182, (1.08, -3.0, 0.88)),
           (198, (1.17, -1.25, 0.60)), (216, (1.18, -0.44, 0.50))]
CAM_TGT = [(0, (-0.20, 0.0, 0.86)), (30, (-0.20, 0.0, 0.64)), (72, (-0.13, 0.0, 0.12)), (95, (-0.13, 0.0, 0.12)),
           (112, (-0.20, 0.0, 0.46)), (134, (-0.2, 0.0, 0.95)), (160, (0.6, 0.2, 1.02)), (182, (1.27, 0.38, 0.78)),
           (198, (1.25, 0.35, 0.47)), (216, (1.24, 0.5, 0.45))]
FOCUS_PT = [(0, (-0.25, 0.0, 0.86)), (30, (-0.25, 0.0, 0.64)), (72, (-0.25, 0.0, 0.08)), (95, (-0.25, 0.0, 0.08)),
            (134, (-0.25, 0.0, 0.93)), (160, (0.42, 0.22, 1.2)), (182, (1.33, 0.4, 0.95)), (198, (1.2, 0.0, 0.5)),
            (216, (1.22, 0.08, 0.46))]
FSTOP = [(0, 0.42), (72, 0.36), (134, 0.42), (182, 0.6), (198, 0.5), (216, 0.3)]


def animate(S):
    cam, dip = S["cam"], S["dip"]["root"]
    for f in range(START - 1, END + 3):
        pos = spline(CAM_POS, f)
        tgt = spline(CAM_TGT, f)
        fp = spline(FOCUS_PT, f)
        amp = 0.0035 if f < 196 else 0.0015
        set_cam(cam, f, pos, tgt, focus=max(0.05, (Vector(fp) - Vector(pos)).length), lens=90,
                fstop=spline(FSTOP, f), shake_amp=amp, seed=1)
        key_tf(dip, f, loc=tuple(dip_tip(f)), rot=dip_rot(f))


def update(S, f):
    th = S["thread"]
    s = story(f)
    tip = dip_tip(f)
    th.location = (tip.x - 0.004, tip.y, 0.0)
    z_top = tip.z - 0.012
    if f < MERGE + 6:
        # drop on its thread; after MERGE the bead is swallowed by the honey on the dipper
        k = clamp01((f - MERGE) / 6.0) if f >= MERGE else 0.0
        zc = drop_z(s) + k * 0.05
        R = R_DROP * (1 - 0.75 * k)
        r_thread = 0.0062 * (1 - 0.74 * s) + 0.0004
        prof = strand_profile(z_top, zc - R, r_top=0.024, r_thread=r_thread, bulb=R, flare=0.08, n=90,
                              wobble=0.06, phase=f * 0.2)
        update_lathe(th, prof, 28)
        th.hide_render = False
    elif 168 <= f <= 200 and tip.z > FILL_Z + 0.03:
        # dipper back over the jar: the pour thread re-attaches before it dips in
        k = smooth((f - 168) / 8.0)
        prof = strand_profile(z_top, FILL_Z - 0.01, r_top=0.024, r_thread=0.001 + 0.004 * k, bulb=0.0, flare=0.08, n=60)
        update_lathe(th, prof, 28)
        th.hide_render = False
    else:
        th.hide_render = True


if __name__ == "__main__":
    a = parse_args()
    S = build()
    sc = setup_render(S["sc"], a.scale, a.samples)
    animate(S)
    frames = a.frame_list or [0, 48, 95]
    upd = lambda f: update(S, f)
    if a.save:
        os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
        sc.frame_set(frames[0])
        upd(frames[0])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "s12_drop.blend"))
    render_frames(sc, frames, a.out or os.path.join(ROOT, "output", "frames"), upd)
