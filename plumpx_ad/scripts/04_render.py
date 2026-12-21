"""Stage 4: rendering.

Stills (look-dev):
  python3 04_render.py still --cam CAM_Hero --out /abs/path.png [--res 1920 1080] [--samples 160]
                             [--blend 02_scene.blend] [--frame 1] [--show Bottle_Droplets] [--hide name]
Shots (phase B/C) are added by 03_anim.py and rendered per-shot into frames/<shot>/ so a crashed
render resumes from the last finished frame.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy

from common import *  # noqa: F401,F403


def render_still(a):
    open_blend(a.blend)
    s = bpy.context.scene
    s.camera = bpy.data.objects[a.cam]
    s.frame_set(a.frame)
    s.render.resolution_x, s.render.resolution_y = a.res
    s.cycles.samples = a.samples
    if a.threshold is not None:
        s.cycles.adaptive_threshold = a.threshold
    for n in a.show or []:
        bpy.data.objects[n].hide_render = False
    for n in a.show_col or []:
        bpy.data.collections[n].hide_render = False
    for n in a.hide or []:
        bpy.data.objects[n].hide_render = True
    if a.no_dof:
        s.camera.data.dof.use_dof = False
    if a.exposure is not None:
        s.view_settings.exposure = a.exposure
    if a.border:                                  # crop render: xmin xmax ymin ymax in 0..1
        s.render.use_border = True; s.render.use_crop_to_border = True
        s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = a.border
    if a.tweak:                                   # look-dev experiments before baking into 02_scene.py
        exec(open(a.tweak).read(), {"bpy": bpy, "s": s, "D": bpy.data})
    s.render.filepath = a.out
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED {a.out} {a.res[0]}x{a.res[1]} {a.samples}spp in {time.time() - t:.1f}s")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="mode", required=True)
    st = sub.add_parser("still")
    st.add_argument("--cam", required=True)
    st.add_argument("--out", required=True)
    st.add_argument("--blend", default="02_scene.blend")
    st.add_argument("--res", nargs=2, type=int, default=[1920, 1080])
    st.add_argument("--samples", type=int, default=160)
    st.add_argument("--threshold", type=float, default=None)
    st.add_argument("--frame", type=int, default=1)
    st.add_argument("--show", nargs="*")
    st.add_argument("--hide", nargs="*")
    st.add_argument("--show-col", nargs="*")
    st.add_argument("--no-dof", action="store_true")
    st.add_argument("--exposure", type=float, default=None)
    st.add_argument("--tweak", default=None)
    st.add_argument("--border", nargs=4, type=float, default=None)
    a = p.parse_args()
    if a.mode == "still":
        render_still(a)
