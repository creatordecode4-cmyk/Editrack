"""Scene 6 (36-46 s): the jar forms on a black mirror floor with a perfect reflection.
Two vertical studio light strips behind: one green, one warm gold."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(6, 10.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)
F = job.frames

floor = add_plane("Floor", 30, cuts=1)
assign(floor, mat_mirror_floor(rough=0.035))
glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=0.5)
gold_m = mat_gold()
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": gold_m})
root.scale = (0.1, 0.1, 0.1)
root.rotation_euler = (0, 0, math.radians(20))
# forming: everything grows bottom to top through noise with a glowing lime edge (0.4 s - 4.2 s)
for m in (glass_m, gel_m, gold_m):
    thr = dissolve(m, height=0.64)
    key_socket(thr, lambda f: lerp(0.0, 1.06, smoother((job.t(f) - 0.04) / 0.38)), 1, F, step=1)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother((job.t(f) - 0.25) / 0.5)), 1, F, step=2)

# studio strips behind (emissive, tall, narrow) - they reflect in floor and glass
for name, x, c, s in (("StripGreen", -0.13, mix_col("lime", "green", 0.35), 2.2), ("StripGold", 0.14, col("gold"), 1.8)):
    st = add_plane(name, 1.0, loc=(x, 0.32, 0.28))
    st.scale = (0.022, 0.55, 1)
    st.rotation_euler = (math.radians(90), 0, 0)
    m, _ = mat_emit(name + "M", c, s)
    assign(st, m)
    st.visible_diffuse = False
    # an invisible softbox behind each strip does the actual lighting
    hide_light(area_light(name + "Light", (x, 0.3, 0.28), (0, 0, 0.03), size=0.05, size_y=0.9, energy=9, color=c))
spot_light("TopSpot", (0.0, -0.1, 1.2), (0, 0, 0.03), energy=40, angle=26, blend=0.9, radius=0.1)
hide_light(area_light("Kicker", (-0.4, -0.3, 0.15), (0, 0, 0.03), size=0.3, energy=1.2, color="#FFF3DF"))
mist_cube((2, 2, 1), loc=(0, 0.2, 0.5), density=0.012, color="#A7BFA9", job=job)
particles("Specks", 160, (-0.25, -0.2, 0.0), (0.25, 0.4, 0.35), radius=0.0007,
          mat=mat_particle("SpeckM", "gold", emit=0.3), job=job, drift=(0, 0, 0.00004), sway=0.002)

focus = target_empty("Focus", (0.0, -0.035, 0.035))
cam = camera(lens=45, fstop=2.8, focus=focus, shift=(-0.12, 0.03), loc=(0, -0.55, 0.12), target=(0, 0, 0.035))
track_to(cam, focus)
def path(u):  # 10 degree orbit, slow push, slight descent
    a = math.radians(-6 + 10 * ease_io(u))
    r = lerp(0.6, 0.52, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.14, 0.09, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -0.55, 0.12), (0, 0, 0.035), side=-1, dist=0.14, seed=41, scale=0.18)
render(sc, job)
