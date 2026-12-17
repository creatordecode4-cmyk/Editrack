"""Scene 7 (46-53 s) - bright look: a calm water layer over a dark wet slate, slow rings spreading
from the jar on its podium; drops fall in. Blurred aloe silhouettes behind. Mist near the floor."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(7, 7.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.55)
F = job.frames
PH = 0.02

slate = add_plane("Slate", 8, cuts=1)
assign(slate, mat_slate())
water = add_plane("Water", 8, loc=(0, 0, 0.002), cuts=1)
wm, wh = mat_water()
assign(water, wm)
key_socket(wh["phase"], lambda f: -f * 0.09, 1, F, step=1)
podium(r=0.075, h=PH)
glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=2.2)
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": mat_gold()})
root.scale = (0.1, 0.1, 0.1)
root.location = (0, 0, PH)
root.rotation_euler = (0, 0, math.radians(35))

leaf_m, _ = mat_leaf(glow=0.2)
for i, (x, y, s, rz) in enumerate(((-0.25, 0.9, 0.9, 20), (0.3, 1.1, 1.1, -30), (0.05, 1.4, 1.3, 5))):
    r, _ = rosette(f"BgAloe{i}", n=4, length=0.5 * s, mat=leaf_m, seed=60 + i, spread=26)
    r.location = (x, y, 0.0)
    r.rotation_euler = (0, 0, math.radians(rz))
sage_backdrop(loc=(0, 2.4, 0.4), size=1.6, strength=1.05)
softbox_rig((0, 0, 0.04), scale=0.35, key=1.0, rim=1.2)
mist_cube((3, 4, 0.5), loc=(0, 0.8, 0.25), density=0.06, color="#F2F7EE", job=job, drift=(0.003, 0, 0),
          floor_bias=(-1.0, -0.4))
drop_m = mat_water_drop()
particles("Falling", 40, (-0.25, -0.1, 0.02), (0.25, 0.4, 0.35), radius=0.0018, mat=drop_m, job=job,
          drift=(0, 0, -0.0008), sway=0.002)

focus = target_empty("Focus", (0.0, -0.03, PH + 0.03))
cam = camera(lens=40, fstop=2.8, focus=focus, loc=(0.05, -0.5, 0.08), target=(0, 0, PH + 0.035), shift=(0.15, 0.03))
track_to(cam, focus)
def path(u):
    a = math.radians(5 - 8 * ease_io(u))
    r = lerp(0.52, 0.47, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.085, 0.07, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0.05, -0.5, 0.08), (0, 0, 0.035), side=1, dist=0.12, seed=71, scale=0.16)
render(sc, job)
