"""Scene 4 (20-28 s): pure black. Only a backlight behind the leaf so the gel glows from within.
The most premium frame: clean, held longer, almost no camera move."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(4, 8.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)
F = job.frames

leaf_m, lh = mat_leaf(glow=0.5)
key_socket(lh["glow"], lambda f: lerp(0.5, 3.0, smoother(job.t(f) * 1.3)), 1, F, step=3)
leaf = aloe_leaf("HeroLeaf", length=0.5, width=0.085, thick=0.038, bend=0.08, teeth=22, tooth=0.006, seed=8,
                 cut=0.18)
assign(leaf, leaf_m)
leaf.rotation_euler = (math.radians(90), math.radians(-8), math.radians(38))
leaf.location = (0, 0, -0.26)
# gel bead sitting on the cut face, glowing from inside
gel_m, gh = mat_gel(emit=0.5, vol_density=25.0, vol_glow=20.0)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother(job.t(f) * 1.3)), 1, F, step=3)
bead = add_uv_sphere("GelBead", 0.03, loc=(0.0, -0.004, 0.0), seg=48, rings=24)
bead.scale = (0.85, 0.7, 0.75)
assign(bead, gel_m)
subsurf(bead, 1)

# backlight only: strong, slightly green, directly behind
hide_light(area_light("BackLight", (0.0, 0.9, 0.05), (0, 0, 0.0), size=0.5, size_y=1.2, energy=45,
           color=mix_col("#FFFFFF", "lime", 0.45)), glossy=False)
# two thin strips behind-left and behind-right draw the leaf's edges (still backlight only)
for sx in (-1, 1):
    hide_light(area_light(f"EdgeRim{sx}", (0.45 * sx, 0.55, 0.1), (0, 0, 0.0), size=0.08, size_y=0.9, energy=35,
                          color=mix_col("#FFFFFF", "lime", 0.3)))
mist_cube((2, 3, 2), loc=(0, 0.5, 0), density=0.003, color="#9FB8A8", job=job)
particles("Motes", 35, (-0.35, -0.2, -0.3), (0.35, 0.8, 0.5), radius=0.0012,
          mat=mat_particle("MoteMat", "lime", emit=0.08), job=job, drift=(0, 0, 0.00012), sway=0.004)

focus = target_empty("Focus", (0.0, 0.0, 0.02))
cam = camera(lens=60, fstop=2.8, focus=focus, loc=(0, -1.05, 0.06), target=(0, 0, 0.02))
track_to(cam, focus)
def path(u):  # 5 % push-in, 5 degree orbit, nothing else
    a = math.radians(-2.5 + 5 * ease_io(u))
    r = lerp(1.05, 0.98, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), 0.06)
animate_camera(cam, job, path)

# position the bead on the leaf's cut face once (evaluated geometry)
dg = bpy.context.evaluated_depsgraph_get()
ev = leaf.evaluated_get(dg)
mw = leaf.matrix_world
top = max((mw @ v.co for v in ev.data.vertices), key=lambda p: p.z)
bead.location = (top.x, top.y, top.z + 0.004)
focus.location = (top.x, top.y, top.z - 0.05)
render(sc, job)
