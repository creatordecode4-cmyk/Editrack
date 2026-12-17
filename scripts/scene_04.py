"""Scene 4 (20-28 s) - bright look, the most premium frame: one cut aloe leaf with a gel bead on a
clean sage gradient. Backlight only, so the leaf and the gel glow from within. Held, almost still."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(4, 8.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.35)
F = job.frames

leaf_m, lh = mat_leaf(glow=0.5)
key_socket(lh["glow"], lambda f: lerp(0.5, 3.0, smoother(job.t(f) * 1.3)), 1, F, step=3)
leaf = aloe_leaf("HeroLeaf", length=0.5, width=0.085, thick=0.038, bend=0.08, teeth=22, tooth=0.006, seed=8,
                 cut=0.18)
assign(leaf, leaf_m)
leaf.rotation_euler = (math.radians(90), math.radians(-8), math.radians(38))
leaf.location = (0, 0, -0.26)
gel_m, gh = mat_gel_bead(emit=0.5)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother(job.t(f) * 1.3)), 1, F, step=3)
bead = add_uv_sphere("GelBead", 0.021, seg=64, rings=32)
bead.scale = (1.0, 0.85, 0.62)  # a dome of gel resting on the cut, not a ball
assign(bead, gel_m)
subsurf(bead, 1)
sage_backdrop(loc=(0, 1.6, 0.0), size=1.4, strength=0.95)
hide_light(area_light("BackLight", (0.0, 0.7, 0.05), (0, 0, 0.0), size=0.5, size_y=1.0, energy=80, color="#FBFFF2"))
# (backlight hidden from reflections: seen in a grazing reflection it drew a white outline)
for sx in (-1, 1):
    hide_light(area_light(f"EdgeRim{sx}", (0.45 * sx, 0.55, 0.1), (0, 0, 0.0), size=0.25, size_y=0.9, energy=5,
                          color="#EAFFD2"))
# small soft highlight on the gel only (no diffuse light): gives the bead a wet sparkle
spec = hide_light(area_light("GelSpec", (-0.22, -0.45, 0.4), (0, 0, 0.0), size=0.06, energy=4, color="#FFFFFF"),
                  glossy=False)
spec.visible_diffuse = False
mist_cube((2, 3, 2), loc=(0, 0.5, 0), density=0.003, color="#F2F7EE", job=job)
particles("Drops", 25, (-0.35, -0.2, -0.3), (0.35, 0.6, 0.5), radius=0.0012, mat=mat_water_drop(), job=job,
          drift=(0, 0, 0.0001), sway=0.004)

focus = target_empty("Focus", (0.0, 0.0, 0.02))
cam = camera(lens=60, fstop=2.8, focus=focus, loc=(0, -1.05, 0.06), target=(0, 0, 0.02))
track_to(cam, focus)
def path(u):
    a = math.radians(-2.5 + 5 * ease_io(u))
    r = lerp(1.05, 0.98, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), 0.06)
animate_camera(cam, job, path)
dg = bpy.context.evaluated_depsgraph_get()
ev = leaf.evaluated_get(dg)
top = max((leaf.matrix_world @ v.co for v in ev.data.vertices), key=lambda p: p.z)
bead.location = (top.x, top.y, top.z + 0.003)
focus.location = (top.x, top.y, top.z - 0.05)
render(sc, job)
