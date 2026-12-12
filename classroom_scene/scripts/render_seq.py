"""Resumable frame-sequence render in ONE Blender process (no per-frame reload).
Usage: python render_seq.py -- scene.blend out_dir samples order [WxH]
WxH (optional, e.g. 1280x720): render at this size, then Lanczos-upscale + light unsharp to the scene's
own resolution before grading (about 2.2x faster than a native 1920x1080 render).
order: comma list of frames and ranges, e.g. 180,72,216,1-240 (frames already on disk are skipped)
Writes out_dir/raw_NNNN.png and out_dir/final_NNNN.jpg (post.py grade), and a progress line per frame.
"""
import bpy, sys, os, time
a = sys.argv[sys.argv.index('--') + 1:]
blend, out, samples, order = a[0], a[1], int(a[2]), a[3]
low = tuple(map(int, a[4].split('x'))) if len(a) > 4 else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from post import finish
from PIL import Image, ImageFilter
os.makedirs(out, exist_ok=True)
frames = []
for tok in order.split(','):
    if '-' in tok:
        x, y = map(int, tok.split('-')); frames += list(range(x, y + 1))
    else:
        frames.append(int(tok))
seen = set(); frames = [f for f in frames if not (f in seen or seen.add(f))]
bpy.ops.wm.open_mainfile(filepath=blend)
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = samples; s.render.resolution_percentage = 100
s.render.image_settings.file_format = 'PNG'
full = (s.render.resolution_x, s.render.resolution_y)
if low:
    s.render.resolution_x, s.render.resolution_y = low
print('RES', s.render.resolution_x, s.render.resolution_y, '->', full, flush=True)

def upscale(img):
    if img.size == full:
        return img
    return img.convert('RGB').resize(full, Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.4, percent=45, threshold=2))
todo = [f for f in frames if not os.path.exists(os.path.join(out, f'final_{f:04d}.jpg'))]
print('TODO', len(todo), 'of', len(frames), flush=True)
for f in todo:
    t = time.time()
    s.frame_set(f); raw = os.path.join(out, f'raw_{f:04d}.png'); s.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    finish(upscale(Image.open(raw)), f).save(os.path.join(out, f'final_{f:04d}.jpg'), quality=95)
    print('FRAME', f, 'sec', round(time.time() - t, 1), 'done', len([x for x in os.listdir(out) if x.startswith('final_')]), flush=True)
print('SEQ_FINISHED', flush=True)
