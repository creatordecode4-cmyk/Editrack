"""9:16 cut (1080x1920) of the final film.
Frames before SWITCH are a tracked crop of the finished 16:9 frames. The crop follows the controller and its width
follows the controller's size on screen (both smoothed): wide shots fill the tall frame, close-ups keep the whole
light bar in view as a band, and the set is extended above and below it (mirrored, blurred, darkened).
Frames from SWITCH on come from a native vertical render of the red layer (wider lens, see animate.LENS_K), so the
line-up of console + three controllers fits the tall frame. The two dissolve over DISSOLVE frames inside the
fly-through body pass, where the frame is covered by the blurred controller body.

  python3 vertical.py [src=final_frames] [vsrc=final_vert] [--switch 607] [--range a b]  -> out/<src>/vert/f_0000.png
"""
import os, sys, json
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__))


def s5(u):
    u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)


W, H = 1080, 1920
argv = sys.argv[1:]; SWITCH = 607; DISSOLVE = 4; RNG = (0, 900)
FLOOR_DIM = (0.70, 0.88)                          # vertical render: darken from 70 % of the height down, by up to 88 %
CW_MIN, CW_MAX, CW_BARS = 9 / 16.0 * 9 / 16.0, 0.50, 0.66   # crop width as a fraction of the 16:9 frame width
if '--switch' in argv: i = argv.index('--switch'); SWITCH = int(argv[i + 1]); del argv[i:i + 2]
if '--range' in argv: i = argv.index('--range'); RNG = (int(argv[i + 1]), int(argv[i + 2])); del argv[i:i + 3]
src = argv[0] if argv else 'final_frames'; vsrc = argv[1] if len(argv) > 1 else 'final_vert'
D = os.path.join(HERE, 'out', src); DV = os.path.join(HERE, 'out', vsrc, 'red'); OUT = os.path.join(D, 'vert')
os.makedirs(OUT, exist_ok=True)


def layer(f): return 'black' if f < 480 else 'red'


def smooth(xs, sigma):
    r = int(sigma * 3); k = cv2.getGaussianKernel(2 * r + 1, sigma).ravel()
    return np.convolve(np.pad(np.asarray(xs, np.float64), r, mode='edge'), k, mode='valid')


def track(n):
    """Per frame: crop centre x (0..1) and crop width (fraction of the frame width), from the json sidecars."""
    xs, ws = [], []; x, w = 0.5, CW_MAX
    for f in range(n):
        p = os.path.join(D, layer(f), 'f_%04d.json' % f)
        if os.path.exists(p):
            m = json.load(open(p)); c, r = m.get('bars'), m.get('barR')
            if c and r and c[2] > 0 and -0.2 < c[0] < 1.2:
                x = float(c[0]); gap = 2.0 * abs(r[0] - c[0])          # distance between the two light bars
                w = min(1.15 * gap / 0.37, CW_MAX)                      # controller width is about gap / 0.37
                w = float(np.clip(max(w, 1.10 * gap), CW_MIN, CW_BARS))    # close-ups: never crop the light bars away
        xs.append(x); ws.append(w)
    return smooth(xs, 14), smooth(ws, 9)


def up(im, w=W, h=H): return cv2.resize(im, (w, h), interpolation=cv2.INTER_LANCZOS4)


def sharpen(im, a=0.45):
    return cv2.addWeighted(im, 1 + a, cv2.GaussianBlur(im, (0, 0), 1.2), -a, 0)


def crop_frame(im, x, wf):
    """Tracked crop of a 16:9 frame placed on the 9:16 canvas, set extended above and below when it is a band."""
    h, w = im.shape[:2]; cw = int(round(np.clip(wf, CW_MIN, 1.0) * w)); x0 = int(round(np.clip(x * w - cw / 2.0, 0, w - cw)))
    ph = min(H, int(round(h * W / float(cw)))); pic = sharpen(up(im[:, x0:x0 + cw], W, ph)).astype(np.float32)
    pad = (H - ph) // 2
    if pad < 2: return np.clip(up(pic, W, H), 0, 255).astype(np.uint8)
    small = cv2.resize(pic, (W // 4, ph // 4), interpolation=cv2.INTER_AREA); sp = (H // 4 - small.shape[0] + 1) // 2
    ext = cv2.copyMakeBorder(small, sp, sp, 0, 0, cv2.BORDER_REFLECT)[:H // 4]
    ext = cv2.GaussianBlur(ext, (0, 0), sigmaX=5, sigmaY=16); fill = cv2.resize(ext, (W, H), interpolation=cv2.INTER_CUBIC)
    y = np.arange(H, dtype=np.float32); d = np.maximum(pad - y, y - (pad + ph - 1)); d = np.clip(d / max(pad, 1), 0, 1)
    fill *= (0.80 - 0.45 * d)[:, None, None]                         # the extension gets darker towards the frame edge
    fe = min(150.0, ph * 0.18); a = np.clip(np.minimum(y - pad, pad + ph - 1 - y) / fe, 0, 1)
    a = (a * a * a * (a * (6 * a - 15) + 10))[:, None, None]           # feather the band into the extension
    canvas = fill.copy(); canvas[pad:pad + ph] = pic
    return np.clip(canvas * a + fill * (1 - a), 0, 255).astype(np.uint8)


def native_frame(f):
    im = cv2.imread(os.path.join(DV, 'f_%04d.png' % f))
    if im is None: raise FileNotFoundError('vertical frame %d is missing' % f)
    y = np.arange(H, dtype=np.float32) / H; g = np.clip((y - FLOOR_DIM[0]) / (1.0 - FLOOR_DIM[0]), 0, 1)
    g = 1.0 - FLOOR_DIM[1] * g * g * (3 - 2 * g)      # the near floor catches hard highlights on every beat: fall off to dark
    return np.clip(sharpen(up(im)).astype(np.float32) * g[:, None, None], 0, 255).astype(np.uint8)


def main():
    xs, ws = track(SWITCH + DISSOLVE)
    for f in range(RNG[0], RNG[1]):
        out = None
        if f < SWITCH + DISSOLVE:
            im = cv2.imread(os.path.join(D, 'post', 'f_%04d.png' % f))
            if im is None: raise FileNotFoundError('16:9 frame %d is missing' % f)
            out = crop_frame(im, xs[f], ws[f])
        if f >= SWITCH:
            nat = native_frame(f).astype(np.float32) * (1 - s5((f - 880) / 19.0))
            k = s5((f - SWITCH + 1) / float(DISSOLVE + 1)) if out is not None else 1.0
            out = nat if out is None else out.astype(np.float32) * (1 - k) + nat * k
            out = np.clip(out, 0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(OUT, 'f_%04d.png' % f), out)
    print('wrote', OUT, RNG)


if __name__ == '__main__': main()
