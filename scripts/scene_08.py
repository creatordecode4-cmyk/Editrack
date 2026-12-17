"""Scene 8 support (53-60 s) - bright look: the hero jar on its podium on the wet sage floor, with a
calm, settled splash ring, framed on the left third. Remotion lays the radial gradient, the soft glow
and the crisp logo on top (right third)."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(8, 7.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.55)
F = job.frames
PH = 0.025

floor = add_plane("Floor", 12, cuts=1)
fm, fh = mat_wet_floor(color=mix_col("sage", "sage_dark", 0.25))
assign(floor, fm)
key_socket(fh["phase"], lambda f: -f * 0.03, 1, F, step=2)
podium(r=0.08, h=PH)
glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=2.6)
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": mat_gold()})
root.scale = (0.1, 0.1, 0.1)
root.location = (0, 0, PH)
key_each(root, "rotation_euler", lambda f: math.radians(10 + 12 * ease_io((f - 1) / (F - 1))), 1, F, index=2, step=2)
sage_backdrop(loc=(0, 0.9, 0.3), size=0.8, strength=1.05)
softbox_rig((0, 0, 0.05), scale=0.35, key=1.0, rim=1.3)
particles("Drops", 40, (-0.2, -0.1, 0.03), (0.2, 0.3, 0.2), radius=0.0012, mat=mat_water_drop(), job=job,
          drift=(0, 0, 0.00004), sway=0.002)
focus = target_empty("Focus", (0.0, -0.035, PH + 0.032))
cam = camera(lens=50, fstop=4.0, focus=focus, loc=(0, -0.6, 0.12), target=(0, 0, PH + 0.032), shift=(0.17, 0.02))
track_to(cam, focus)
fg_leaf((0, -0.6, 0.12), (0, 0, 0.05), side=-1, dist=0.13, seed=88, scale=0.17)
render(sc, job)
