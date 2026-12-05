"""Colour grade for the talking-head footage, applied to the raw clip BEFORE the titles are laid on top
(so the kinetic text keeps its own colours). Graphics scenes are not touched.

Measured problem: the phone exposed for the bright lilac wall. Skin sat at ~51% luma against a 73% wall, washed out
(saturation ~19%), blacks lifted (p1 12%), no real white (p99 84%).

Grade, in order (correct first, then look):
  1 light denoise (ffmpeg hqdn3d on decode)
  2 contrast curve: blacks down, whites up a little
  3 gentle warm white balance on everything
  4 subject matte = everything that is not the wall (keyed from colour, so it follows him with no tracking):
      inside: midtones up with blacks pinned; outside (wall): slightly darker and calmer
  5 skin qualifier (hue / saturation / luma key): warmer and more saturated, towards the skin line
  6 cinematic look: deeper S-curve, wall pulled down and pushed cool / teal against the warm skin (colour contrast),
      cool tint in the shadows, soft vignette, fine film grain
  7 mild sharpening (ffmpeg unsharp on encode)

  python3 edit/grade_raw.py still RAW.mp4 FRAME OUT.png [--mattes]
  python3 edit/grade_raw.py build RAW.mp4 edit/face_pieces.json public/raw_graded.mp4
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1280, 720, 30
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

def curve(points):
    xs, ys = zip(*points)
    from scipy.interpolate import PchipInterpolator
    lut = PchipInterpolator(xs, ys)(np.linspace(0, 1, 1024)).astype(np.float32)
    return lambda v: lut[np.clip((v * 1023).astype(np.int32), 0, 1023)]

BASE = curve([(0, 0), (0.11, 0.04), (0.3, 0.265), (0.5, 0.52), (0.84, 0.87), (1, 1)])   # S-curve
LIFT = curve([(0, 0), (0.06, 0.045), (0.3, 0.365), (0.52, 0.61), (0.8, 0.86), (1, 0.985)])
WB = np.array([1.02, 0.995, 0.985], dtype=np.float32)          # gentle warm, whole frame
SKIN_GAIN = np.array([1.04, 0.99, 0.965], dtype=np.float32)   # skin: towards red, off the green / yellow side
SKIN_SAT, BODY_SAT, WALL_SAT, WALL_GAMMA, WALL_NEAR = 1.14, 1.06, 0.80, 0.62, 0.80
WALL_TINT = np.array([0.925, 1.0, 1.005], dtype=np.float32)     # lilac wall -> cooler, towards teal
SHADOW_TINT = np.array([-0.012, 0.004, 0.016], dtype=np.float32)  # cool shadows (hair, shirt folds)
VIG = 0.22                                                       # corner darkening
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = 1 - VIG * np.clip((((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H * 0.45) / (H / 2)) ** 2) / 2, 0, 1) ** 1.3

def sat(img, s):
    y = (img @ LUMA)[..., None]
    return y + (img - y) * s

def blur(m, radius):
    """soft blur of a matte: done at quarter size, so it is fast and wide"""
    im = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8), 'L').resize((W // 4, H // 4), Image.BOX)
    im = im.filter(ImageFilter.GaussianBlur(radius / 4)).resize((W, H), Image.BILINEAR)
    return np.asarray(im).astype(np.float32) / 255

def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def mattes(img):
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    y = img @ LUMA
    mx, mn = img.max(axis=-1), img.min(axis=-1)
    s = (mx - mn) / np.maximum(mx, 1e-4)
    wall = sstep(b - r, -0.01, 0.05) * sstep(y, 0.45, 0.60)          # bright and blue-ish = the wall
    soft = blur(1 - wall, 5)
    subject = blur(sstep(soft, 0.62, 0.97), 2)                          # pulled just inside his outline: the camera's own sharpening rim stays wall
    pool = np.clip(blur(blur(sstep(soft, 0.45, 0.85), 3), 110) * 1.5, 0, 1)   # very wide falloff: a pool of light on the wall behind him
    # skin = anything on him that is redder than it is green (face, neck, hands); the olive shirt has r ~ g, hair is too dark
    skin = sstep(r - g, 0.004, 0.035) * sstep(r - b, 0.03, 0.09) * sstep(y, 0.20, 0.32) * (1 - sstep(y, 0.86, 0.95))
    skin = blur(skin, 9)
    return subject, skin, pool

def grade(img, want_mattes=False):
    """img: float32 RGB 0..1 (H, W, 3) -> graded"""
    x = BASE(img) * WB
    subject, skin, pool = mattes(x)
    y = (x @ LUMA)[..., None]
    lifted = x * (LIFT(y) / np.maximum(y, 1e-4))            # lift luma, keep the colour ratios
    lifted = sat(lifted, BODY_SAT)
    xc = np.clip(x, 0, 1)
    wallv = xc ** (1 / WALL_GAMMA) + (xc ** (1 / WALL_NEAR) - xc ** (1 / WALL_GAMMA)) * pool[..., None]   # darker far from him
    wallv = sat(wallv, WALL_SAT) * WALL_TINT
    out = wallv + (lifted - wallv) * subject[..., None]
    warm = sat(out * SKIN_GAIN, SKIN_SAT)
    out = out + (warm - out) * (skin * subject)[..., None]
    yo = (out @ LUMA)[..., None]
    out = out + SHADOW_TINT * (1 - sstep(yo, 0.05, 0.40)) * sstep(yo, 0.0, 0.05)
    out = np.clip(out * VIGNETTE[..., None], 0, 1)
    return (out, subject, skin) if want_mattes else out

def read_frames(raw, start, n):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{start / FPS:.5f}', '-i', raw, '-frames:v', str(n), '-vf', 'hqdn3d=1.2:1.2:3:3',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    for _ in range(n):
        buf = p.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    p.stdout.close(); p.wait()

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'still':
        raw, fr, out = sys.argv[2], int(sys.argv[3]), sys.argv[4]
        img = next(read_frames(raw, fr, 1))
        g, subj, skin = grade(img, True)
        Image.fromarray((g * 255 + 0.5).astype(np.uint8)).save(out)
        Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(out.replace('.png', '_before.png'))
        if '--mattes' in sys.argv:
            Image.fromarray((subj * 255).astype(np.uint8)).save(out.replace('.png', '_subject.png'))
            Image.fromarray((skin * 255).astype(np.uint8)).save(out.replace('.png', '_skin.png'))
    elif cmd == 'build':
        raw, pieces, out = sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4]
        tmp = os.path.join(os.path.dirname(out), '.grade_tmp')
        os.makedirs(tmp, exist_ok=True)
        PAD = 6
        segs = []
        for k, pc in enumerate(pieces):   # 1) grade only the frames the edit uses (+ a few either side)
            a, n = max(0, pc['raw'] - PAD), pc['dur'] + 2 * PAD
            seg = f'{tmp}/g{k}.mkv'
            enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                                    '-vf', 'unsharp=5:5:0.4:5:5:0,noise=alls=5:allf=t+u', '-c:v', 'libx264', '-crf', '8', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                                    '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', seg], stdin=subprocess.PIPE)
            cnt = 0
            for img in read_frames(raw, a, n):
                enc.stdin.write((grade(img) * 255 + 0.5).astype(np.uint8).tobytes()); cnt += 1
            enc.stdin.close(); enc.wait()
            segs.append((a, cnt, seg))
            print(f'piece {k}: raw frames {a}-{a + cnt - 1} graded', flush=True)
        ins, fc, cur = ['-i', raw], [], '0:v'   # 2) lay them over the raw clip on their own frames; every other frame is untouched
        for k, (a, cnt, seg) in enumerate(segs, 1):
            ins += ['-i', seg]
            fc.append(f"[{k}:v]setpts=PTS-STARTPTS+{a / FPS:.5f}/TB[g{k}];[{cur}][g{k}]overlay=eof_action=pass:enable='between(t,{(a - 0.5) / FPS:.5f},{(a + cnt - 0.5) / FPS:.5f})'[v{k}]")
            cur = f'v{k}'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *ins, '-filter_complex', ';'.join(fc), '-map', f'[{cur}]', '-an', '-c:v', 'libx264', '-crf', '14',
                        '-preset', 'medium', '-g', '30', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', out], check=True)
        print('wrote', out)
