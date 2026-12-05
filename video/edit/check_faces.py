"""Exact frame check of a face-graded video against its master (no seeking: frames are picked by number).
   python3 edit/check_faces.py FINAL.mp4 MASTER.mp4
Every frame inside a face range must match the freshly rendered clip, and the frames just outside must match the master.
The first frame of a range can still show the previous scene (the cut lands one frame in), so it may equal the master."""
import subprocess, sys, numpy as np
RANGES = [(1187, 1253), (2150, 2249), (9865, 9968), (14719, 14823), (18474, 18553)]
W, H, PAD = 320, 180, 3
def pick(path, spans):
    sel = '+'.join(f'between(n,{a},{b})' for a, b in spans)
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', f"select='{sel}',scale={W}:{H}", '-fps_mode', 'passthrough',
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, H, W, 3).astype(np.float32)
def main(final, master):
    spans = [(a - PAD, b + PAD) for a, b in RANGES]
    x, y = pick(final, spans), pick(master, spans)
    assert len(x) == len(y) == sum(b - a + 1 for a, b in spans), (len(x), len(y))
    ok, i = True, 0
    for k, (a, b) in enumerate(RANGES, 1):
        n = b - a + 1 + 2 * PAD
        d = np.abs(x[i:i + n] - y[i:i + n]).mean(axis=(1, 2, 3))
        g = pick(f'out/face_g{k}.mp4', [(0, b - a)])
        dg = np.abs(x[i + PAD:i + PAD + len(g)] - g).mean(axis=(1, 2, 3))
        inside, outside = d[PAD:-PAD], np.r_[d[:PAD], d[-PAD:]]
        good = outside.max() < 4 and len(g) == b - a + 1 and dg.max() < 4 and (inside[2:] > 4).all()
        ok &= good
        print(f'shot {k} [{a}-{b}] graded frames {int((inside > 4).sum())}/{b - a + 1}, inside diff {inside.min():.1f}-{inside.max():.1f}, '
              f'outside max {outside.max():.1f}, vs clip max {dg.max():.1f} (first {dg[0]:.1f}, last {dg[-1]:.1f})', 'OK' if good else 'WRONG')
        i += n
    print('ALL OK' if ok else 'PROBLEM')
if __name__ == '__main__':
    main(*sys.argv[1:3])
