"""Scene 5 (28-36 s): the background shifts from deep green to an ice-blue tint as frost forms
on the leaf, then returns to green. Light frost particles float."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(5, 8.0)
sc = reset()
setup_render(sc, job)
F = job.frames

def cold(f):  # 0 -> 1 -> 0 : green -> ice -> green
    t = job.t(f)
    return smoother(t / 0.4) if t < 0.55 else 1 - smoother((t - 0.55) / 0.4)

wbg = world(sc, mix_col("green", "#000000", 0.55), 1.0)
key_socket(wbg.inputs["Color"], lambda f: tuple(lerp(a, b, cold(f) * 0.06) for a, b in zip(col("#06180F"), col("ice"))),
           1, F, step=2)
back, bh = soft_backdrop("Glow", (0.1, 2.6, 0.1), 1.6, "green", 0.45)
key_socket(bh["color"], lambda f: tuple(lerp(a, b, cold(f)) for a, b in zip(mix_col("green", "lime", 0.25), mix_col("ice", "green", 0.25))),
           1, F, step=2)
key_socket(bh["strength"], lambda f: lerp(0.5, 0.3, cold(f)), 1, F, step=2)

leaf_m, lh = mat_leaf(glow=1.2, frost=True)
key_socket(lh["frost"], lambda f: lerp(1.0, 0.5, cold(f)), 1, F, step=2)
key_socket(lh["glow"], lambda f: lerp(1.4, 0.7, cold(f)), 1, F, step=2)
leaf = aloe_leaf("FrostLeaf", length=0.55, width=0.09, thick=0.04, bend=0.1, teeth=22, tooth=0.006, seed=9,
                 cut=0.15)
assign(leaf, leaf_m)
leaf.rotation_euler = (math.radians(70), math.radians(28), math.radians(8))
leaf.location = (-0.05, 0, -0.27)

rim = area_light("Rim", (0.25, 1.1, 0.35), (0, 0, 0.0), size=0.8, size_y=1.4, energy=90,
                 color=mix_col("#FFFFFF", "lime", 0.3))
key_each(rim.data, "color", lambda f: tuple(lerp(a, b, cold(f)) for a, b in
                                            zip(mix_col("#FFFFFF", "lime", 0.3)[:3], col("ice")[:3])), 1, F, step=3)
spot_light("TopSpot", (0, -0.4, 2.0), (0, 0, 0), energy=90, angle=30, blend=0.9, color="#E8F6FA")
mist_cube((3, 4, 3), loc=(0, 0.8, 0), density=0.006, color="#B8D8DC", job=job)
particles("Frost", 520, (-0.5, -0.4, -0.45), (0.5, 1.2, 0.6), radius=0.0016,
          mat=mat_particle("FrostMat", "ice", emit=0.35), job=job, drift=(0.0001, 0, -0.00022), sway=0.01)

focus = target_empty("Focus", (0.0, 0.0, 0.05))
cam = camera(lens=52, fstop=2.8, focus=focus, shift=(0.16, 0.0), loc=(0.1, -1.1, 0.12), target=(0, 0, 0.05))
track_to(cam, focus)
def path(u):
    a = math.radians(6 - 12 * ease_io(u))
    r = lerp(1.1, 1.0, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.14, 0.08, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0.1, -1.1, 0.12), (0, 0, 0.05), side=1, dist=0.25, seed=31, scale=0.38)
render(sc, job)
