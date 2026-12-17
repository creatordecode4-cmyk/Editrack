"""Scene 3 (12-20 s): aloe leaves in front of a huge soft-focus green light circle (like a moon).
Tiny water particles in the air catch the light."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(3, 8.0)
sc = reset()
setup_render(sc, job)
world(sc, "void", 1.0)
F = job.frames

leaf_m, lh = mat_leaf(glow=0.8)
key_socket(lh["glow"], lambda f: lerp(0.5, 1.5, smoother(job.t(f))), 1, F, step=3)
ros, leaves = rosette("Aloe", n=3, length=0.5, mat=leaf_m, seed=5, spread=24)
ros.location = (0, 0.02, -0.36)

# the moon: big soft green disc far behind, defocused by the lens
moon, mh = soft_backdrop("Moon", (0.3, 3.6, 0.22), 0.7, mix_col("lime", "green", 0.5), 1.4)
key_socket(mh["strength"], lambda f: lerp(1.1, 1.6, smoother(job.t(f))), 1, F, step=3)
area_light("Rim", (0.0, 1.4, 0.4), (0, 0, 0.05), size=1.2, size_y=1.6, energy=70,
           color=mix_col("#FFFFFF", "lime", 0.4))
spot_light("TopSpot", (0.0, -0.3, 2.4), (0, 0, 0.0), energy=120, angle=28, blend=0.9, radius=0.3)
mist_cube((3, 6, 3), loc=(0, 1.5, 0.5), density=0.008, color="#7F9A80", job=job)
particles("Droplets", 420, (-0.6, -0.4, -0.4), (0.6, 1.4, 0.9), radius=0.0012,
          mat=mat_particle("DropMat", "#E6FFD0", emit=0.05), job=job, drift=(0.00006, 0, -0.00018), sway=0.008)

focus = target_empty("Focus", (0.0, 0.0, 0.08))
cam = camera(lens=50, fstop=2.8, focus=focus, shift=(-0.16, 0.0), loc=(-0.15, -1.25, 0.12), target=(0, 0, 0.08))
track_to(cam, focus)
def path(u):  # slow lateral dolly + 6 degree orbit
    a = math.radians(-6 + 12 * ease_io(u))
    return (1.2 * math.sin(a), -1.2 * math.cos(a), lerp(0.10, 0.15, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -1.2, 0.12), (0, 0, 0.08), side=-1, dist=0.30, seed=21, scale=0.4)
render(sc, job)
