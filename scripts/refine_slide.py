"""Small per-frame 2D correction (output px) that locks the phone to the real table after frame 62 -> frames/a/offset.npy (148 x 2).
Measures what the solved camera leaves over, with points on the wood under the phone and on the clock dial (never the shiny
table edge: its highlight moves with the view). Frames 0-62 already match the free homography (0.2 px) and stay untouched."""
import cv2, numpy as np
from concurrent.futures import ThreadPoolExecutor
from scipy.optimize import least_squares
cv2.setNumThreads(1)
d = np.load("frames/a/camera.npz"); W, F, C, n = d["W2C"], float(d["F"]), d["C"], d["nC_world"]; SC = 1080/718; N = 148; S0 = 62
K = np.array([[F, 0, C[0]], [0, F, C[1]], [0, 0, 1]])
pj = lambda i, X: (lambda Y: F*Y[:, :2]/Y[:, 2:] + C)(np.float64(X) @ W[i, :, :3].T + W[i, :, 3])
on = lambda x, z: np.array([x, (1 - n[0]*x - n[2]*z)/n[1], z])
PL = {"wood": (np.zeros(3), np.array([1, 0, 0.]), np.array([0, 1, 0.]), np.array([[-.14, .008, 0], [-.010, .008, 0], [-.010, .15, 0], [-.14, .15, 0]])),
      "clock": (on(0, 0), on(1, 0) - on(0, 0), on(0, 1) - on(0, 0), np.array([on(-.102, .025), on(-.038, .025), on(-.038, .11), on(-.102, .11)]))}
g = [cv2.imread(f"frames/a/{i:04d}.png", 0) for i in range(N)]
def nrm(a): l = np.log(a.astype(np.float32) + 12); m = l - cv2.GaussianBlur(l, (0, 0), 8); m /= np.sqrt(cv2.GaussianBlur(m*m, (0, 0), 20)) + .02; return np.uint8(np.clip(128 + 40*m, 0, 255))
def pair(job):
    pl, i, j = job; P0, U, V, reg = PL[pl]; H = lambda f: K @ W[f] @ np.c_[np.r_[U, 0], np.r_[V, 0], np.r_[P0, 1]]
    p = pj(i, reg); x0, y0 = np.floor(p.min(0)) - 12; x1, y1 = np.ceil(p.max(0)) + 12; k = np.clip(600/(x1 - x0), 1, 4); sz = (int((x1-x0)*k), int((y1-y0)*k)); A = np.array([[1/k, 0, x0], [0, 1/k, y0], [0, 0, 1]]); f = cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP
    a = nrm(cv2.warpPerspective(g[i], A, sz, flags=f)); b = nrm(cv2.warpPerspective(g[j], H(j) @ np.linalg.inv(H(i)) @ A, sz, flags=f)); mk = np.zeros(sz[::-1], np.uint8); cv2.fillPoly(mk, [np.int32((p - [x0, y0])*k)], 255)
    q = cv2.goodFeaturesToTrack(a, 200, .02, 8, mask=mk); L = dict(winSize=(25, 25), maxLevel=2)
    if q is None: return None
    r, s, _ = cv2.calcOpticalFlowPyrLK(a, b, q, None, **L); z, _, _ = cv2.calcOpticalFlowPyrLK(b, a, r, None, **L); ok = (np.abs(z - q).max(2)[:, 0] < .5*k) & (s[:, 0] == 1); v = (r - q)[ok, 0]/k*SC
    if ok.sum() < 20: return None
    m = np.median(v, 0); sp = np.median(np.abs(v - m))*1.48/np.sqrt(ok.sum()); return pl == "clock", i, j, *m, sp
def measure(steps=(1, 2, 3, 5, 10), lo=S0 - 10):
    with ThreadPoolExecutor(2) as ex: return np.array([r for r in ex.map(pair, [(pl, i, i+s) for pl in PL for s in steps for i in range(lo, N - s)]) if r])
if __name__ == "__main__":
    R = measure(); i, j = R[:, 1].astype(int), R[:, 2].astype(int); w = 1/np.hypot(R[:, 5], .15)*.3*np.where((R[:, 0] == 0) & (j > 116), .35, 1)   # shadow edges sweep the wood after 116: trust the dial more
    def res(v): o = np.zeros((N, 2)); o[S0+1:] = v.reshape(-1, 2); return np.r_[((o[j] - o[i] - R[:, 3:5])*w[:, None]).ravel(), (o[S0+1:]*.05).ravel()]
    o = np.zeros((N, 2)); o[S0+1:] = least_squares(res, np.zeros(2*(N - S0 - 1)), loss="soft_l1", f_scale=.3).x.reshape(-1, 2); np.save("frames/a/offset.npy", o)
    print("correction at every 5th frame:", {k: o[k].round(1).tolist() for k in range(60, 148, 5)}, "147:", o[147].round(1).tolist())
    for nm, O in (("before", o*0), ("after", o)):
        for s in (1, 5, 10):
            for t, c in (("wood", 0), ("clock", 1)):
                k = (R[:, 0] == c) & (j - i == s); e = np.hypot(*(O[j[k]] - O[i[k]] - R[k, 3:5]).T); print(f"{nm:6s} {t:5s} step {s:2d}: mean {e.mean():.2f}  95% {np.percentile(e, 95):.2f}  max {e.max():.2f} at {int(i[k][e.argmax()])}")
