"""Part A, output frames 0-119: held first frame + live grain + phone lighting up + 3D cards -> renders/part1/####.png. Usage: comp_part_a.py FRAMES"""
import os, sys, json, cv2, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
import cards as cd, comp_table_phone as q
W, F, C, SC, OFF = q.W2C[0], q.F, q.C, q.SC, q.OFF
raw = cv2.imread("frames/a/0000.png"); PLATE = cv2.fastNlMeansDenoisingColored(raw, None, 1.6, 1.6, 5, 15)          # still without its frozen grain
K = np.array([[F, 0, C[0]], [0, F, C[1]], [0, 0, 1]]); Hinv = np.linalg.inv(K @ np.c_[W[:, 0], W[:, 1], W[:, 3]])
yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float64); sx, sy = (xx + .5)/SC - .5, (yy + OFF + .5)/SC - .5
p = np.stack([sx, sy, np.ones_like(sx)], -1) @ Hinv.T; X, Y = p[..., 0]/p[..., 2], p[..., 1]/p[..., 2]; front = sy > 560
dx, dy = np.maximum(np.abs(X + .0515) - .0355, 0), np.maximum(np.abs(Y - .087) - .0735, 0); D = np.hypot(dx, dy); on = front & (X < .002) & (Y > -.003) & (Y < .46)
CLK = np.array([(205,968),(222,905),(150,850),(112,770),(125,690),(150,655),(135,635),(150,590),(185,565),(205,515),(262,503),(325,512),(350,560),(400,570),(420,635),(405,655),(440,710),(455,770),(440,840),(405,890),(418,935),(405,940),(385,905),(325,934),(260,915),(232,930),(212,970)], float)
ck = np.zeros((1920, 1080), np.uint8); cv2.fillPoly(ck, [np.int32((CLK + .5)*SC - .5 - [0, OFF])], 255); ck = cv2.GaussianBlur(ck.astype(np.float32)/255, (0, 0), 2.5)
g = np.exp(-D/.030)*cv2.GaussianBlur(on.astype(np.float32), (0, 0), 3)*(1 - ck) + ck*np.clip((yy - 1130)/290, 0, 1)**2*.55          # wood round the phone, and the lower part of the clock
pl = q.lin(cv2.warpAffine(PLATE, np.float32([[SC, 0, .5*SC-.5], [0, SC, .5*SC-.5-OFF]]), (1080, 1920), flags=cv2.INTER_CUBIC)/255.).astype(np.float32); lum = pl.mean(2, keepdims=True); tex = np.clip(lum/np.maximum(cv2.GaussianBlur(lum, (0, 0), 14)[..., None], 1e-3), .4, 1.8)
GLOW = (g[..., None]*tex*np.array([.125, .083, .050])).astype(np.float32)                                             # cool light on warm wood (BGR)
def noise(f, s, sig=.95): n = np.random.default_rng(1000 + f).standard_normal((1920, 1080, 1)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), sig)[..., None]; return n*(s/n.std())
def frame(f):
    k = cd.pulse(f); o = q.comp(0, PLATE, cd.shake(f), 4.2*k, 1.25*GLOW*k if k > 0 else None, False)
    z = cd.zoom(f); o = cv2.warpAffine(o.astype(np.float32), np.float32([[z, 0, 539.5*(1-z)], [0, z, 959.5*(1-z)]]), (1080, 1920), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE); o = np.clip(o, 0, 255)
    b = json.load(open(f"frames/a/cards/{f:04d}.json"))
    if b:
        x0, y0, x1, y1 = b; a = np.zeros((1920, 1080, 4), np.float32); a[y0:y1, x0:x1] = np.nan_to_num(np.load(f"frames/a/cards/{f:04d}.npy").astype(np.float32)); a = cv2.GaussianBlur(a, (0, 0), .55)
        sh = cv2.warpAffine(a[..., 3], np.float32([[1, 0, -16], [0, 1, 30]]), (1080, 1920)); sh = .30*cv2.GaussianBlur(sh, (0, 0), 30) + .16*cv2.GaussianBlur(sh, (0, 0), 9)
        l = q.lin(o/255.)*(1 - sh[..., None]); pk = a[..., :3]; o = q.srgb(np.clip(l*(1 - a[..., 3:]) + pk, 0, 1))*255
    return np.uint8(np.clip(o + noise(f, 1.15) + .5, 0, 255))
if __name__ == "__main__":
    os.makedirs("renders/part1", exist_ok=True)
    for f in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]: cv2.imwrite(f"renders/part1/{f:04d}.png", frame(f))
