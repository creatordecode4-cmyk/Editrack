"""Scene 3 (12-20 s) - bright look: aloe leaves in front of a huge soft-focus light circle (like a
pale green moon) on a sage backdrop. Tiny water droplets, floating aloe pieces and gel cubes."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(3, 8.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.6)
F = job.frames

leaf_m, lh = mat_leaf(glow=0.8)
key_socket(lh["glow"], lambda f: lerp(0.5, 1.5, smoother(job.t(f))), 1, F, step=3)
ros, leaves = rosette("Aloe", n=3, length=0.5, mat=leaf_m, seed=5, spread=24)
ros.location = (0, 0.02, -0.36)
bd, bh = sage_backdrop(loc=(0, 3.8, 0.2), size=2.4, strength=1.0,
                       moon=(0.3, 0.0, 0.32, mix_col("sage_light", "lime", 0.3), 1.6))
key_socket(bh["moon"], lambda f: lerp(1.4, 1.9, smoother(job.t(f))), 1, F, step=3)
softbox_rig((0, 0, 0.05), scale=1.0, key=0.6, rim=1.6)
mist_cube((3, 6, 3), loc=(0, 1.5, 0.5), density=0.006, color="#F2F7EE", job=job)
particles("Droplets", 300, (-0.6, -0.4, -0.4), (0.6, 1.4, 0.9), radius=0.0016, mat=mat_water_drop(), job=job,
          drift=(0.00006, 0, -0.00018), sway=0.008)
gel_m, _ = mat_gel(emit=1.2, name="GelCube", vol_density=5.0, vol_glow=6.0)  # see-through jelly
flyers("Fly", 9, (-0.5, -0.35, -0.2), (0.5, 0.4, 0.35), job, seed=31, leaf_mat=leaf_m, gel_mat=gel_m,
       chunks=True)  # cut aloe chunks (skin + gel inside), same as scene 6

focus = target_empty("Focus", (0.0, 0.0, 0.08))
cam = camera(lens=50, fstop=2.8, focus=focus, loc=(-0.15, -1.25, 0.12), target=(0, 0, 0.08), shift=(-0.16, 0.0))
track_to(cam, focus)
def path(u):
    a = math.radians(-6 + 12 * ease_io(u))
    return (1.2 * math.sin(a), -1.2 * math.cos(a), lerp(0.10, 0.15, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -1.2, 0.12), (0, 0, 0.08), side=-1, dist=0.30, seed=21, scale=0.4)
render(sc, job)
