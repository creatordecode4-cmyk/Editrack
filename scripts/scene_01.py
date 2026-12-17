"""Scene 1 (0-5 s) - bright look: pale sage stone slab, dry cracks holding a faint gold light.
One soft top light, airy sage backdrop far behind, slow push-in to the cracks."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(1, 5.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.5)
F = job.frames

stone = add_plane("Stone", STONE_SIZE, cuts=1)
stone.location = (-HERO_CRACK[0], 0.25 - HERO_CRACK[1], 0)
mat, h = mat_stone(bright=True)
assign(stone, mat)
key_socket(h["crack_str"], lambda f: 11.0 + 2.0 * math.sin(f / 22.0), 1, F, step=3)
sage_backdrop(loc=(0, 2.6, 0.6), size=1.8, strength=1.1)
spot_light("TopLight", (0.1, 0.2, 3.0), (0, 0.2, 0), energy=900, angle=60, blend=1.0, color="#FFFDF4", radius=1.2)
# low raking light from the side: shows the stone's relief and makes the grooves read
hide_light(area_light("Rake", (-2.2, 0.9, 0.22), (0, 0.25, 0), size=1.2, size_y=0.3, energy=260, color="#FFF4E0"))
mist_cube((5, 6, 2.5), loc=(0, 0.5, 1.2), density=0.0035, color="#EEF5E8", job=job)
particles("Dust", 160, (-0.7, -0.5, 0.02), (0.7, 1.2, 1.2), radius=0.0018,
          mat=mat_particle("DustMat", "gold", emit=0.6), job=job, drift=(0.00008, 0, 0.00025), sway=0.01)

focus = target_empty("Focus", (0.0, 0.25, 0.0))
cam = camera(lens=38, fstop=2.8, focus=focus, loc=(0, -1.6, 1.25), target=(0, 0.25, 0))
track_to(cam, focus)
def path(u):
    e = 1 - (1 - u) ** 2.2
    a = math.radians(-3 + 6 * e)
    r = lerp(1.55, 0.95, e)  # closer start keeps the far slab edge out of frame
    return (r * math.sin(a), 0.25 - r * math.cos(a) * 0.85, lerp(1.35, 0.5, e))  # steeper start hides the slab edge
animate_camera(cam, job, path)
render(sc, job)
