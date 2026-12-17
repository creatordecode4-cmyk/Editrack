"""Scene 2 (5-12 s): the same black stone. Lime gel spreads across it and the cracks
turn from gold glow to green glow inside the spreading gel. Thin ground mist rolls by."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(2, 7.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)
F = job.frames

stone = add_plane("Stone", STONE_SIZE, cuts=1)
stone.location = (-HERO_CRACK[0], -HERO_CRACK[1], 0)  # gel spreads from the hero junction
mat, h = mat_stone()
assign(stone, mat)
key_socket(h["crack_str"], lambda f: 5.0 + 1.0 * math.sin(f / 22.0), 1, F, step=3)

# gel puddle: metaball ellipsoids that grow one after another from the centre
gel_m, gh = mat_gel(emit=0.5, vol_density=30.0, vol_glow=30.0)
mb = bpy.data.metaballs.new("GelMB")
mb.resolution = 0.02
mb.render_resolution = 0.006
mb.threshold = 0.6
mbo = bpy.data.objects.new("GelPuddle", mb)
bpy.context.collection.objects.link(mbo)
mb.materials.append(gel_m)
rnd = random.Random(4)
blobs = [(0, 0, 0.0, 0.0)] + [(rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.3), 0.0, 0.08 + 0.1 * i)
                              for i in range(9)]
R_END = 0.42
def radius_at(f):  # overall spread radius (m), slow ease-out
    return R_END * (1 - (1 - job.t(f)) ** 2.0)
for i, (x, y, _, delay) in enumerate(blobs):
    e = mb.elements.new()
    e.type = "ELLIPSOID"
    e.co = (x, y, 0.0)
    e.size_x, e.size_y, e.size_z = 1.0, 1.0, 0.2
    e.stiffness = 2.0
    for f in list(range(1, F + 1, 3)) + [F]:
        u = max(0.0, (job.t(f) - delay) / (1 - delay)) if delay < 1 else 0
        r = 0.001 + (0.22 if i else 0.3) * (1 - (1 - u) ** 2.2)
        e.radius = r
        mb.keyframe_insert(f"elements[{i}].radius", frame=f)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother(job.t(f))), 1, F, step=3)
# cracks turn green just ahead of the gel edge
h["heal_center"].default_value = (HERO_CRACK[0], HERO_CRACK[1], 0)
key_socket(h["heal"], lambda f: [0.85 / max(0.02, radius_at(f) * 1.35)] * 3, 1, F, step=2)

spot_light("TopSpot", (0.1, 0.3, 3.2), (0, 0.1, 0), energy=1100, angle=30, blend=0.85, radius=0.35)
area_light("Rim", (0.3, 2.2, 0.5), (0, 0, 0.02), size=1.5, size_y=0.4, energy=60,
           color=mix_col("#FFFFFF", "lime", 0.4))
# thin ground mist rolling sideways (densest at the floor, gone by ~25 cm)
mist_cube((4, 4, 0.6), loc=(0, 0, 0.3), density=0.04, color="#7E957F", job=job, drift=(0.004, 0.001, 0.0),
          floor_bias=(-1.0, -0.1))
particles("Specks", 180, (-0.8, -0.6, 0.02), (0.8, 1.0, 1.0), radius=0.002,
          mat=mat_particle("SpeckMat", "lime", emit=0.25), job=job, drift=(0.0002, 0, 0.0002), sway=0.01)

focus = target_empty("Focus", (0.0, 0.05, 0.0))
cam = camera(lens=35, fstop=2.8, focus=focus, loc=(0, -1.3, 0.9), target=(0, 0, 0))
track_to(cam, focus)
def path(u):
    a = math.radians(-5 + 10 * ease_io(u))  # 10 degree orbit
    r = lerp(1.35, 1.15, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.85, 0.95, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -1.3, 0.9), (0, 0, 0), side=1, dist=0.3, seed=12, scale=0.45)
render(sc, job)
