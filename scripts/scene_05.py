"""Scene 5 (28-36 s) - bright look: the sage background cools to an ice-blue tint while frost forms
on the leaf, then warms back to sage. Light frost specks float."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(5, 8.0)
sc = reset()
setup_render(sc, job)
F = job.frames

def cold(f):  # 0 -> 1 -> 0 : sage -> ice -> sage
    t = job.t(f)
    return smoother(t / 0.4) if t < 0.55 else 1 - smoother((t - 0.55) / 0.4)

wbg = bright_world(sc, 0.5)
key_socket(wbg.inputs["Color"], lambda f: tuple(lerp(a, b, cold(f)) for a, b in
                                                zip(mix_col("sage", "sage_light", 0.4), col("ice"))), 1, F, step=2)
bd, bh = sage_backdrop(loc=(0, 2.4, 0.0), size=1.8, strength=1.0)
ice_c, ice_e = col("#E4F5FA"), col("ice")
sage_c, sage_e = col("sage_light"), col("sage")
for f in list(range(1, F + 1, 2)) + [F]:
    c = cold(f)
    bh["centre"].color = tuple(lerp(a, b, c) for a, b in zip(sage_c, ice_c))
    bh["edge"].color = tuple(lerp(a, b, c) for a, b in zip(sage_e, ice_e))
    bh["centre"].keyframe_insert("color", frame=f)
    bh["edge"].keyframe_insert("color", frame=f)
leaf_m, lh = mat_leaf(glow=1.2, frost=True)
key_socket(lh["frost"], lambda f: lerp(1.0, 0.5, cold(f)), 1, F, step=2)
key_socket(lh["glow"], lambda f: lerp(1.4, 0.7, cold(f)), 1, F, step=2)
leaf = aloe_leaf("FrostLeaf", length=0.55, width=0.09, thick=0.04, bend=0.1, teeth=22, tooth=0.006, seed=9, cut=0.15)
assign(leaf, leaf_m)
leaf.rotation_euler = (math.radians(70), math.radians(28), math.radians(8))
leaf.location = (-0.05, 0, -0.27)
softbox_rig((0, 0, 0.0), scale=1.0, key=0.7, rim=1.4, tint_rim="#F3FBFF")
mist_cube((3, 4, 3), loc=(0, 0.8, 0), density=0.006, color="#EEF7FA", job=job)
particles("Frost", 420, (-0.5, -0.4, -0.45), (0.5, 1.2, 0.6), radius=0.0014,
          mat=mat_particle("FrostMat", "#FFFFFF", emit=0.2), job=job, drift=(0.0001, 0, -0.00022), sway=0.01)

focus = target_empty("Focus", (0.0, 0.0, 0.05))
cam = camera(lens=52, fstop=2.8, focus=focus, loc=(0.1, -1.1, 0.12), target=(0, 0, 0.05), shift=(0.16, 0.0))
track_to(cam, focus)
def path(u):
    a = math.radians(6 - 12 * ease_io(u))
    r = lerp(1.1, 1.0, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.14, 0.08, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0.1, -1.1, 0.12), (0, 0, 0.05), side=1, dist=0.25, seed=31, scale=0.38)
render(sc, job)
