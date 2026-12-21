"""Render one shot (resumable PNG sequence), a clay animatic pass, or a single still.

  python3 scripts/render_shot.py --shot 3                    # final frames of shot 3 (settings from render_config.json)
  python3 scripts/render_shot.py --shot 3 --mode clay        # grey 480x270 animatic frames, every 2nd frame
  python3 scripts/render_shot.py --shot 3 --frame 240 --mode still --res 1920x1080 --samples 64
  options: --frames 169-200  --step 2  --res WxH  --samples N  --noise 0.04  --out DIR  --save-blend
"""
import sys, os, json, argparse, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib.common import *
from lib import shots as SH, render as RND

ap = argparse.ArgumentParser()
ap.add_argument('--shot', type=int, required=True)
ap.add_argument('--mode', default='final', choices=['final', 'clay', 'still'])
ap.add_argument('--frames'); ap.add_argument('--frame', type=int)
ap.add_argument('--step', type=int); ap.add_argument('--res'); ap.add_argument('--samples', type=int)
ap.add_argument('--noise', type=float); ap.add_argument('--out'); ap.add_argument('--save-blend', action='store_true')
ap.add_argument('--no-comp', action='store_true'); ap.add_argument('--no-mblur', action='store_true')
ap.add_argument('--threads', type=int, default=0); ap.add_argument('--bounces', type=int)
ap.add_argument('--fstop-mul', type=float); ap.add_argument('--dispersion', type=float); ap.add_argument('--distortion', type=float)
a = ap.parse_args()

cfg = dict(res=[1280, 720], samples=32, noise=0.04, bounces=12)
if os.path.exists(P('render_config.json')):
    cfg.update(json.load(open(P('render_config.json'))))
res = tuple(int(v) for v in a.res.split('x')) if a.res else tuple(cfg['res'])
shot_cfg = cfg.get('per_shot', {}).get(str(a.shot), {})          # optional per-shot samples / noise
samples = a.samples or shot_cfg.get('samples', cfg['samples']); noise = a.noise or shot_cfg.get('noise', cfg['noise'])
bounces = a.bounces or cfg['bounces']
pick = lambda v, k, d: v if v is not None else cfg.get(k, d)
os.environ['MISFITS_FSTOP_MUL'] = str(pick(a.fstop_mul, 'fstop_mul', 1.0))   # read when the shot's camera is built
lens_fx = dict(distortion=pick(a.distortion, 'distortion', 0.012), dispersion=pick(a.dispersion, 'dispersion', 0.012))

t0 = time.time()
x = SH.BUILDERS[a.shot](clay=a.mode == 'clay')
scene = x.scene
json.dump(x.events, open(P('work', 'events_shot%d.json' % a.shot), 'w'), indent=0)
if a.mode == 'clay':
    RND.setup_clay(scene, res if a.res else (480, 270))
    scene.render.threads_mode = 'FIXED' if a.threads else 'AUTO'
    if a.threads:
        scene.render.threads = a.threads
    # the animatic only locks timing and framing: drop droplets, moss tufts and fog cards
    for o in bpy.data.objects:
        for md in o.modifiers:
            if md.type == 'NODES' and md.name in ('Condensation', 'Moss'):
                md.show_render = False; md.show_viewport = False
        if o.name.startswith('DIO_fog') or o.name == 'FX_LiquidBack':
            o.hide_render = True
    step = a.step or 2
    out = a.out or P('render', 'clay', 'shot%d' % a.shot)
else:
    RND.setup_render(scene, res, samples=samples, noise=noise, motion_blur=not a.no_mblur, bounces=bounces, threads=a.threads,
                     shutter=cfg.get('shutter', 0.5))
    if not a.no_comp:
        RND.setup_compositor(scene, **lens_fx)
    step = a.step or 1
    out = a.out or (P('render', 'final', 'shot%d' % a.shot) if a.mode == 'final' else P('work', 'stills'))
if a.frame:
    frames = [a.frame]
elif a.frames:
    f0, f1 = (int(v) for v in a.frames.split('-')); frames = list(range(f0, f1 + 1, step))
else:
    frames = list(range(x.f0, x.f1 + 1, step))
print('[shot %d] built in %.1fs, %d objects, rendering %d frames at %dx%d %d spp -> %s' % (
    a.shot, time.time() - t0, len(bpy.data.objects), len(frames), scene.render.resolution_x, scene.render.resolution_y,
    scene.cycles.samples, out), flush=True)
if a.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=P('work', 'shot%d.blend' % a.shot))
times = RND.render_frames(scene, frames, out, prefix='s%d_' % a.shot if a.mode == 'still' else 'f',
                          log=P('work', 'times_%s_shot%d.txt' % (a.mode, a.shot)))
print('[shot %d] done: %d frames, total %.1fs, avg %.1fs' % (a.shot, len(times), sum(times), sum(times) / max(1, len(times))), flush=True)
