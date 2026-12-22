"""Stage 4: rendering.

Stills (look-dev):
  python3 04_render.py still --cam CAM_Hero --out /abs/path.png [--res 1920 1080] [--samples 160]
                             [--blend 02_scene.blend] [--frame 1] [--show Bottle_Droplets] [--hide name]
Shots (phase B/C), one PNG folder per shot; frames that already exist are skipped, so a crashed
render resumes where it stopped:
  python3 04_render.py shots --tag animatic --res 480 270 --samples 8 [--shots 1 2 3] [--step 1]
  python3 04_render.py shots --tag final --res 960 540 --samples 24
  python3 04_render.py probe --frames 40 130 ... --outdir /abs/dir   (one frame each, to check before a long run)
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


def _setup_anim(a):
    open_blend(a.blend)
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = a.res
    s.render.resolution_percentage = 100
    s.cycles.samples = a.samples
    s.cycles.use_adaptive_sampling = a.samples > 16
    if a.threshold is not None:              # noise level at which a pixel stops early (bigger = faster)
        s.cycles.adaptive_threshold = a.threshold
        s.cycles.adaptive_min_samples = a.min_samples
    if a.samples <= 16:                      # animatic: timing only, so keep the light paths short
        s.cycles.max_bounces = 6; s.cycles.transmission_bounces = 6; s.cycles.transparent_max_bounces = 6
    if a.exposure is not None:
        s.view_settings.exposure = a.exposure
    s.render.use_motion_blur = not a.no_mblur
    s.render.use_persistent_data = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.compression = 15
    return s


def _render_frame(s, f, path):
    s.frame_set(f)                           # also switches to the camera bound to the shot's marker
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_shots(a):
    s = _setup_anim(a)
    done = 0
    t0 = time.time()
    for shot in a.shots or sorted(SHOTS):
        f0, f1 = SHOTS[shot]
        folder = os.path.join(FRAMES, a.tag, f"s{shot}")
        os.makedirs(folder, exist_ok=True)
        for f in range(f0, f1 + 1, a.step):
            path = os.path.join(folder, f"f{f:04d}.png")
            if f >= BLACK_FROM or (os.path.exists(path) and os.path.getsize(path) > 0):
                continue
            t = time.time()
            _render_frame(s, f, path)
            done += 1
            print(f"FRAME s{shot} f{f:04d} {time.time() - t:.1f}s  (run: {done} frames, {time.time() - t0:.0f}s)", flush=True)
    print(f"SHOTS_DONE tag={a.tag} rendered={done} in {time.time() - t0:.0f}s", flush=True)


def render_probe(a):
    s = _setup_anim(a)
    os.makedirs(a.outdir, exist_ok=True)
    for f in a.frames:
        t = time.time()
        _render_frame(s, f, os.path.join(a.outdir, f"f{f:04d}.png"))
        print(f"PROBE f{f:04d} cam={s.camera.name} {time.time() - t:.1f}s", flush=True)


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
    for name in ("shots", "probe"):
        q = sub.add_parser(name)
        q.add_argument("--blend", default="03_anim.blend")
        q.add_argument("--res", nargs=2, type=int, default=[480, 270])
        q.add_argument("--samples", type=int, default=8)
        q.add_argument("--no-mblur", action="store_true")
        q.add_argument("--exposure", type=float, default=None)
        q.add_argument("--threshold", type=float, default=None)
        q.add_argument("--min-samples", type=int, default=8)
        if name == "shots":
            q.add_argument("--tag", required=True)
            q.add_argument("--shots", nargs="*", type=int)
            q.add_argument("--step", type=int, default=1)
        else:
            q.add_argument("--frames", nargs="+", type=int, required=True)
            q.add_argument("--outdir", required=True)
    a = p.parse_args()
    {"still": render_still, "shots": render_shots, "probe": render_probe}[a.mode](a)
