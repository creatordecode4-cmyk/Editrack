"""Scene 2 (5-12 s) - bright look: the same stone. Clear lime gel spreads over it and the cracks
under and around the gel turn from gold to green. A thin mist rolls along the ground."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(2, 7.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.5)
F = job.frames

stone = add_plane("Stone", STONE_SIZE, cuts=1)
stone.location = (-HERO_CRACK[0], -HERO_CRACK[1], 0)
mat, h = mat_stone(bright=True)
assign(stone, mat)
key_socket(h["crack_str"], lambda f: 7.0 + 1.2 * math.sin(f / 22.0), 1, F, step=3)
# mirrored copy of the slab beyond its far edge: the texture meets itself exactly at the seam,
# so the camera never sees where the stone ends (that edge showed at the top of the frame)
far = add_plane("StoneFar", STONE_SIZE, cuts=1)
far.location = (stone.location.x, stone.location.y + STONE_SIZE, 0)
far.scale = (1, -1, 1)
far_m, fh = mat_stone(bright=True)
fh["crack_str"].default_value = 7.0
assign(far, far_m)
sage_backdrop(loc=(0, 2.4, 0.6), size=1.8, strength=1.1)

gel_m, gh = mat_gel(emit=0.5, vol_density=30.0, vol_glow=30.0)
mb = bpy.data.metaballs.new("GelMB")
mb.resolution = 0.02
mb.render_resolution = 0.006
mb.threshold = 0.6
mbo = bpy.data.objects.new("GelPuddle", mb)
bpy.context.collection.objects.link(mbo)
mb.materials.append(gel_m)
rnd = random.Random(4)
blobs = [(0, 0, 0.0)] + [(rnd.uniform(-0.22, 0.22), rnd.uniform(-0.18, 0.26), 0.06 + 0.09 * i) for i in range(9)]
R_END = 0.42
def radius_at(f):
    return R_END * (1 - (1 - job.t(f)) ** 2.0)
for i, (x, y, delay) in enumerate(blobs):
    e = mb.elements.new()
    e.type = "ELLIPSOID"
    e.co = (x, y, 0.0)
    e.size_x, e.size_y, e.size_z = 1.0, 1.0, 0.2
    e.stiffness = 2.0
    for f in list(range(1, F + 1, 3)) + [F]:
        u = max(0.0, (job.t(f) - delay) / (1 - delay))
        e.radius = 0.001 + (0.22 if i else 0.3) * (1 - (1 - u) ** 2.2)
        mb.keyframe_insert(f"elements[{i}].radius", frame=f)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother(job.t(f))), 1, F, step=3)
h["heal_center"].default_value = (HERO_CRACK[0], HERO_CRACK[1], 0)
key_socket(h["heal"], lambda f: [0.85 / max(0.02, radius_at(f) * 1.35)] * 3, 1, F, step=2)

spot_light("TopLight", (0.1, 0.2, 3.0), (0, 0.1, 0), energy=850, angle=60, blend=1.0, color="#FFFDF4", radius=1.2)
hide_light(area_light("Rim", (0.3, 2.0, 0.6), (0, 0, 0.02), size=1.5, size_y=0.4, energy=120, color="sage_light"),
           glossy=False)
mist_cube((4, 4, 0.6), loc=(0, 0, 0.3), density=0.03, color="#F2F7EE", job=job, drift=(0.004, 0.001, 0.0),
          floor_bias=(-1.0, -0.2))
particles("Drops", 140, (-0.8, -0.6, 0.02), (0.8, 1.0, 1.0), radius=0.0018, mat=mat_water_drop(), job=job,
          drift=(0.0002, 0, 0.0002), sway=0.01)

focus = target_empty("Focus", (0.0, 0.05, 0.0))
cam = camera(lens=35, fstop=2.8, focus=focus, loc=(0, -1.3, 0.9), target=(0, 0, 0))
track_to(cam, focus)
def path(u):
    a = math.radians(-5 + 10 * ease_io(u))
    r = lerp(1.35, 1.15, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.85, 0.95, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -1.3, 0.9), (0, 0, 0), side=1, dist=0.3, seed=12, scale=0.45)
render(sc, job)
