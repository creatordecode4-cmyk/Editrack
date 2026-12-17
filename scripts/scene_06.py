"""Scene 6 (36-46 s) - bright look, the reference shot: the jar forms on a sage podium on a wet,
mirror-like floor; a crown of water splashes up around it in slow motion with droplets, while aloe
pieces and gel cubes float by. Two soft vertical light strips behind: one green, one warm gold."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

job = Job(6, 10.0)
sc = reset()
setup_render(sc, job)
bright_world(sc, 0.55)
F = job.frames
PH = 0.025  # podium height

floor = add_plane("Floor", 12, cuts=1)
fm, fh = mat_wet_floor(color=mix_col("sage", "sage_dark", 0.25))
assign(floor, fm)
key_socket(fh["phase"], lambda f: -f * 0.05, 1, F, step=2)
podium(r=0.08, h=PH)
glass_m, _ = mat_glass()
gel_m, gh = mat_gel(emit=0.5)
gold_m = mat_gold()
root, parts = jar("Jar", mats={"glass": glass_m, "gel": gel_m, "gold": gold_m})
root.scale = (0.1, 0.1, 0.1)
root.location = (0, 0, PH)
root.rotation_euler = (0, 0, math.radians(20))
for m in (glass_m, gel_m, gold_m):
    thr = dissolve(m, height=0.64)
    key_socket(thr, lambda f: lerp(0.0, 1.06, smoother((job.t(f) - 0.04) / 0.32)), 1, F, step=1)
key_socket(gh["emit"], lambda f: lerp(0.5, 3.0, smoother((job.t(f) - 0.2) / 0.5)), 1, F, step=2)

# slow-motion crown splash after the jar has formed (starts at ~3.6 s of the scene)
water = mat_water_drop()
S0 = 6 + int(3.6 * FPS)
crown, tips = splash_crown("Splash", radius=0.058, height=0.05, spikes=16, seed=3, mat=water)
assign(crown, mat_water_sheet())  # the sheet: thin film; tip droplets keep real refraction
crown.modifiers.remove(crown.modifiers["Thick"])  # a thin film needs no thickness
sc.cycles.transparent_max_bounces = 64
crown.location = (0, 0, PH - 0.004)
for f in list(range(1, F + 1, 1)) + [F]:
    g = smoother((f - S0) / 50.0)
    crown.scale = (lerp(0.85, 1.0, g), lerp(0.85, 1.0, g), max(0.001, g * (1 + 0.04 * (f - S0) / 100.0)))
    crown.keyframe_insert("scale", frame=f)
    crown.hide_render = f < S0  # no flat disc on the floor before the splash
    crown.keyframe_insert("hide_render", frame=f)
    for t in tips:
        t.hide_render = f < S0 + 25
        t.keyframe_insert("hide_render", frame=f)
burst_droplets("Burst", 110, (0, 0, PH + 0.04), 0.1, water, job, S0 + 10, F, seed=8, speed=0.9,
               size=(0.0007, 0.0032), slowmo=0.18)

leaf_m, _ = mat_leaf(glow=0.4)
cube_m, _ = mat_gel(emit=1.2, name="GelCube", vol_density=5.0, vol_glow=6.0)  # see-through jelly, not a flat green tile
flyers("Fly", 8, (-0.3, -0.1, 0.03), (0.3, 0.25, 0.2), job, seed=17, leaf_mat=leaf_m, gel_mat=cube_m, drift=0.0001,
       chunks=True)

sage_backdrop(loc=(0, 0.9, 0.3), size=0.8, strength=1.05)
for name, x, c, s in (("StripGreen", -0.2, mix_col("lime", "sage", 0.4), 1.6), ("StripGold", 0.22, col("gold"), 1.4)):
    st = add_plane(name, 1.0, loc=(x, 0.85, 0.3))
    st.scale = (0.03, 0.6, 1)
    st.rotation_euler = (math.radians(90), 0, 0)
    m, _ = mat_emit(name + "M", c, s)
    assign(st, m)
    st.visible_diffuse = False
softbox_rig((0, 0, 0.05), scale=0.35, key=1.0, rim=1.3)
mist_cube((2, 2, 1), loc=(0, 0.3, 0.5), density=0.01, color="#F2F7EE", job=job)

focus = target_empty("Focus", (0.0, -0.035, PH + 0.035))
cam = camera(lens=42, fstop=2.8, focus=focus, loc=(0, -0.55, 0.12), target=(0, 0, PH + 0.035), shift=(-0.12, 0.03))
track_to(cam, focus)
def path(u):
    a = math.radians(-6 + 10 * ease_io(u))
    r = lerp(0.62, 0.54, ease_io(u))
    return (r * math.sin(a), -r * math.cos(a), lerp(0.15, 0.10, ease_io(u)))
animate_camera(cam, job, path)
fg_leaf((0, -0.55, 0.12), (0, 0, 0.05), side=-1, dist=0.14, seed=41, scale=0.18)
render(sc, job)
