"""Scene 8 support (53-60 s): hero jar on transparent background for the Remotion end card.
The gradient, glow and the gold logo are built in Remotion so the logo stays crisp."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(8, 7.0)
sc = reset()
setup_render(sc, job, transparent=True)
sc.cycles.film_transparent_glass = True
world(sc, "void", 1.0)
F = job.frames

glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=2.8)
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": mat_gold()})
root.scale = (0.1, 0.1, 0.1)
key_each(root, "rotation_euler", lambda f: math.radians(10 + 12 * ease_io((f - 1) / (F - 1))), 1, F, index=2, step=2)
area_light("Rim", (0.0, 0.5, 0.2), (0, 0, 0.03), size=0.5, size_y=0.4, energy=14,
           color=mix_col("#FFFFFF", "lime", 0.35))
area_light("RimGold", (0.35, 0.3, 0.12), (0, 0, 0.03), size=0.1, size_y=0.5, energy=12, color="gold")
spot_light("TopSpot", (0.0, -0.1, 1.0), (0, 0, 0.03), energy=18, angle=24, blend=0.9, radius=0.1)
area_light("Kicker", (-0.4, -0.3, 0.12), (0, 0, 0.03), size=0.3, energy=2.0, color="#FFF3DF")
focus = target_empty("Focus", (0.0, -0.035, 0.032))
cam = camera(lens=60, fstop=4.0, focus=focus, shift=(0.17, 0.02), loc=(0, -0.62, 0.11), target=(0, 0, 0.032))
track_to(cam, focus)
render(sc, job)
