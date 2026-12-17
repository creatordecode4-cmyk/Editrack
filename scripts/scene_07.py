"""Scene 7 (46-53 s): dark wet slate with a thin water layer and slow ripples around the jar.
Blurred, backlit aloe silhouettes behind. Mist near the floor."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(7, 7.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)
F = job.frames

slate = add_plane("Slate", 6, cuts=1)
assign(slate, mat_slate())
water = add_plane("Water", 6, loc=(0, 0, 0.002), cuts=1)
wm, wh = mat_water()
assign(water, wm)
key_socket(wh["phase"], lambda f: -f * 0.09, 1, F, step=1)

glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=2.2)
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": mat_gold()})
root.scale = (0.1, 0.1, 0.1)
root.rotation_euler = (0, 0, math.radians(35))

# blurred aloe silhouettes, backlit, far behind
leaf_m, _ = mat_leaf(glow=0.1)
for i, (x, y, s, rz) in enumerate(((-0.25, 0.9, 0.9, 20), (0.3, 1.1, 1.1, -30), (0.05, 1.4, 1.3, 5))):
    r, _ = rosette(f"BgAloe{i}", n=4, length=0.5 * s, mat=leaf_m, seed=60 + i, spread=26)
    r.location = (x, y, 0.0)
    r.rotation_euler = (0, 0, math.radians(rz))
back, _ = soft_backdrop("BackGlow", (0.0, 2.4, 0.35), 0.9, mix_col("green", "lime", 0.15), 0.35)
hide_light(area_light("Rim", (0.15, 0.7, 0.3), (0, 0, 0.03), size=0.8, size_y=0.4, energy=12,
           color=mix_col("#FFFFFF", "lime", 0.35)))
spot_light("TopSpot", (0.05, -0.15, 1.2), (0, 0, 0.03), energy=45, angle=24, blend=0.9, radius=0.1)
mist_cube((3, 4, 0.5), loc=(0, 0.8, 0.25), density=0.05, color="#7E957F", job=job, drift=(0.003, 0, 0),
          floor_bias=(-1.0, -0.4))

focus = target_empty("Focus", (0.0, -0.03, 0.03))
cam = camera(lens=40, fstop=2.8, focus=focus, shift=(0.15, 0.03), loc=(0.05, -0.5, 0.07), target=(0, 0, 0.035))
track_to(cam, focus)
def path(u):
    a = math.radians(5 - 8 * ease_io(u))
    r = lerp(0.52, 0.47, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.075, 0.06, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0.05, -0.5, 0.07), (0, 0, 0.035), side=1, dist=0.12, seed=71, scale=0.16)
render(sc, job)
