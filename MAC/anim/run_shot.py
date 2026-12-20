"""Build one shot and render stills or its whole frame range (resumable).

python3 anim/run_shot.py --shot 5 --stills 365 400 470      -> renders/animatic/stills/s05_f0365.png ...
python3 anim/run_shot.py --shot 5 --render                  -> renders/animatic/frames/f0360.png ... (global numbering)
Options: --res 480 270 --samples 8 --save (writes blend/anim/sNN.blend)
--frames-dir DIR   write --render frames there instead of renders/animatic/frames
--threads N        fixed Cycles thread count (lets two shots render side by side)
--matte            can matte pass: the can (CAN_Root and every child) renders normally, every other object is a
                   holdout, film transparent, no denoise -> RGBA PNG whose alpha is the visible can (anything in
                   front of the can cuts it). The assembler lays these pixels back over the MG text so the can
                   flies in front of a word (Phase 5 option B: THROUGH in shot 9).
"""
import argparse
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import lib  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--shot", type=int, required=True)
ap.add_argument("--stills", type=int, nargs="*", default=[])
ap.add_argument("--render", action="store_true")
ap.add_argument("--res", type=int, nargs=2, default=[480, 270])
ap.add_argument("--samples", type=int, default=8)
ap.add_argument("--save", action="store_true")
ap.add_argument("--step", type=int, default=1)   # 2 = every other frame (quick 15 fps pass)
ap.add_argument("--offset", type=int, default=0)  # with --step 2, --offset 1 fills the odd frames
ap.add_argument("--stills-dir", default=None)      # write stills somewhere else (e.g. design tests)
ap.add_argument("--frames-dir", default=None)
ap.add_argument("--threads", type=int, default=0)
ap.add_argument("--matte", action="store_true")
ap.add_argument("--persistent", action="store_true")  # keep scene data between frames (faster animation)
ap.add_argument("--adaptive", type=float, default=0)  # Cycles adaptive sampling noise threshold (0 = off)
ap.add_argument("--keep-vfov", action="store_true")  # portrait stills (e.g. 4:5): keep the 16:9 vertical field of
#                                                      view, so the frame is a native-res centre crop of the film
a = ap.parse_args()

mod = importlib.import_module(f"shots.s{a.shot:02d}")
ctx = lib.open_base()
start, end, _ = lib.SHOT_TABLE[a.shot]
mod.build(ctx)
import backgrounds  # noqa: E402
bg = backgrounds.apply(ctx, a.shot)
print("BACKGROUND", bg)
sc = bpy.context.scene
sc.frame_start, sc.frame_end = start, end - 1
lib.setup_render(tuple(a.res), a.samples)
if a.keep_vfov:                                      # sensor fit VERTICAL with the 16:9 sensor height
    for cam in [o for o in bpy.data.objects if o.type == "CAMERA"]:
        cd = cam.data
        cd.sensor_height = cd.sensor_width * 9 / 16
        cd.sensor_fit = "VERTICAL"
if a.persistent:
    sc.render.use_persistent_data = True
if a.adaptive > 0:                                   # stop sampling pixels that are already clean
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = a.adaptive
    sc.cycles.adaptive_min_samples = max(8, a.samples // 4)
if a.threads:
    sc.render.threads_mode = "FIXED"; sc.render.threads = a.threads
if a.matte:
    root = bpy.data.objects["CAN_Root"]
    keep = {root} | set(root.children_recursive)
    n = 0
    for ob in sc.objects:
        if ob not in keep and ob.type not in {"LIGHT", "CAMERA", "EMPTY"}:
            ob.is_holdout = True; n += 1
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    sc.cycles.use_denoising = False
    print("MATTE keep", sorted(o.name for o in keep), "holdouts", n)
if a.save:
    d = os.path.join(lib.ROOT, "blend", "anim"); os.makedirs(d, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, f"s{a.shot:02d}.blend"), copy=True)

sdir = a.stills_dir or lib.STILLS_DIR
for f in a.stills:
    os.makedirs(sdir, exist_ok=True)
    sc.frame_set(f)
    sc.render.filepath = os.path.join(sdir, f"s{a.shot:02d}_f{f:04d}.png")
    sc.render.use_overwrite = True
    bpy.ops.render.render(write_still=True)
    print("STILL", sc.render.filepath)

if a.render:
    fdir = a.frames_dir or lib.FRAMES_DIR
    os.makedirs(fdir, exist_ok=True)
    for f in range(start + a.offset, end, a.step):
        out = os.path.join(fdir, f"f{f:04d}.png")
        if os.path.exists(out) and os.path.getsize(out) > 0:
            continue
        sc.frame_set(f)
        sc.render.filepath = out; sc.render.use_overwrite = True
        bpy.ops.render.render(write_still=True)
    print("SHOT_DONE", a.shot)
