"""Scene 1 (0-5 s): matte black stone, fine cracks leaking faint gold light.
Darkness, ONE spotlight from above, slow push-in toward the cracks."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(1, 5.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)

stone = add_plane("Stone", STONE_SIZE, cuts=1)
stone.location = (-HERO_CRACK[0], 0.25 - HERO_CRACK[1], 0)  # hero junction under the push-in
mat, h = mat_stone(crack_scale=2.6, crack_width=0.006)
assign(stone, mat)
# gold glow breathes slowly, never hot (faint leak)
key_socket(h["crack_str"], lambda f: 5.0 + 1.2 * math.sin(f / 22.0), 1, job.frames, step=3)

spot_light("TopSpot", (0.15, 0.25, 3.2), (0, 0.15, 0), energy=1500, angle=22, blend=0.9, radius=0.35)
mist_cube((6, 6, 3.2), loc=(0, 0, 1.6), density=0.02, color="#C9C2A8", job=job)
particles("Dust", 260, (-0.8, -0.6, 0.02), (0.8, 1.2, 1.4), radius=0.0025,
          mat=mat_particle("DustMat", "gold", emit=0.2), job=job, drift=(0.00008, 0, 0.00025), sway=0.01)

focus = target_empty("Focus", (0.0, 0.25, 0.0))
cam = camera(lens=38, fstop=2.8, focus=focus, loc=(0, -1.6, 1.25), target=(0, 0.25, 0))
track_to(cam, focus)
# slow push-in, settling (ease-out), slight descending orbit of ~6 degrees
def path(u):
    e = 1 - (1 - u) ** 2.2
    a = math.radians(-3 + 6 * e)
    r = lerp(1.9, 0.95, e)
    return (r * math.sin(a), 0.25 - r * math.cos(a) * 0.85, lerp(1.25, 0.55, e))
animate_camera(cam, job, path)
render(sc, job)
