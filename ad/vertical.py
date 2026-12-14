"""9:16 cut (1080x1920) of the final film.
Frames before SWITCH are a tracked crop of the finished 16:9 frames (the crop follows the controller, smoothed so the
pan never jitters); frames from SWITCH on come from a native vertical render of the red layer (wider lens, see
animate.LENS_K), so the line-up of console + three controllers fits the tall frame. The switch sits inside the
fly-through body pass, where the frame is covered by the controller body.

  python3 vertical.py [src=final_frames] [vsrc=final_vert] [--switch 610] [--range a b]  -> out/<src>/vert/f_0000.png
"""
import os, sys, json
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from camera_moves import s5

W, H = 1080, 1920
argv = sys.argv[1:]; SWITCH = 610; RNG = (0, 900)
if '--switch' in argv: i = argv.index('--switch'); SWITCH = int(argv[i + 1]); del argv[i:i + 2]
if '--range' in argv: i = argv.index('--range'); RNG = (int(argv[i + 1]), int(argv[i + 2])); del argv[i:i + 3]
src = argv[0] if argv else 'final_frames'; vsrc = argv[1] if len(argv) > 1 else 'final_vert'
D = os.path.join(HERE, 'out', src); DV = os.path.join(HERE, 'out', vsrc, 'red'); OUT = os.path.join(D, 'vert')
os.makedirs(OUT, exist_ok=True)


def layer(f): return 'black' if f < 480 else 'red'


def track(n):
    """Smoothed horizontal crop centre (0..1) per frame from the json sidecars (controller centre)."""
    xs = []
    for f in range(n):
        p = os.path.join(D, layer(f), 'f_%04d.json' % f); x = 0.5
        if os.path.exists(p):
            m = json.load(open(p)); c = m.get('centre') or m.get('bars')
            if c and c[2] > 0 and -0.2 < c[0] < 1.2: x = float(c[0])
        xs.append(x)
    xs = np.array(xs, np.float64); k = cv2.getGaussianKernel(61, 14).ravel()
    pad = np.pad(xs, 30, mode='edge'); return np.convolve(pad, k, mode='valid')


def up(im): return cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)


def sharpen(im, a=0.45):
    return cv2.addWeighted(im, 1 + a, cv2.GaussianBlur(im, (0, 0), 1.2), -a, 0)


def main():
    n = min(SWITCH, RNG[1]); xs = track(SWITCH)
    for f in range(RNG[0], RNG[1]):
        dst = os.path.join(OUT, 'f_%04d.png' % f)
        if f < SWITCH:
            im = cv2.imread(os.path.join(D, 'post', 'f_%04d.png' % f))
            if im is None: raise FileNotFoundError('16:9 frame %d is missing' % f)
            h, w = im.shape[:2]; cw = int(round(h * 9 / 16.0))
            x0 = int(round(np.clip(xs[f] * w - cw / 2.0, 0, w - cw)))
            out = sharpen(up(im[:, x0:x0 + cw]))
        else:
            im = cv2.imread(os.path.join(DV, 'f_%04d.png' % f))
            if im is None: raise FileNotFoundError('vertical frame %d is missing' % f)
            out = sharpen(up(im)).astype(np.float32) * (1 - s5((f - 880) / 19.0))
            out = np.clip(out, 0, 255).astype(np.uint8)
        cv2.imwrite(dst, out)
    print('wrote', OUT, RNG)


if __name__ == '__main__': main()
