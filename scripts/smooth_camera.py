"""Joint refine + smooth of camera_raw.npz -> frames/a/camera.npz, in metres (clock bezel = 11 cm).
World: origin at the table's front-right corner, X = towards the left along the front, Y = to the back along the right edge, Z = up."""
import numpy as np, cv2
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
d = dict(np.load("frames/a/camera_raw.npz")); F = float(d["F"]); C = np.array([359, 640.]); N = len(d["pose"])
c_ = d["nT"] @ np.array([-60/F, 420/F, 1]); d["nT"] /= c_; d["nC"] /= c_; d["pose"][:, 3:] *= c_
RE, FE = np.array([(498,1079),(537,899)], float), np.array([(110,1191),(321,1205.8)])
ray = lambda P: np.c_[(np.float64(P) - C)/F, np.ones(len(P))]
lift = lambda P, n: ray(P) / (ray(P) @ n)[:, None]
unit = lambda v: v / np.linalg.norm(v)
# The footage moves in a 5-frame stutter up to frame 67. Measure it, and smooth in that time base so the phone stutters with the wood.
hz = cv2.perspectiveTransform
trk = np.array([hz(np.float64([[[330, 1080]], [[200, 1040]], [[480, 1000]]]), h).reshape(-1, 2) for h in np.load("frames/a/table_H.npz")["H"][:62]])
st = np.linalg.norm(np.diff(trk, axis=0), axis=2).mean(1); DT = np.ones(N)   # DT[i] = time from i-1 to i
loc = np.convolve(np.r_[st[:5][::-1], st, st[-5:][::-1]], np.ones(5)/5, "same")[5:-5]; ph = np.array([np.median((st/loc)[[i-1 for i in range(6, 60) if i % 5 == p]]) for p in range(5)]); ph *= 5/ph.sum()
DT[1:68] = ph[np.arange(1, 68) % 5]; print("stutter pattern (step size by frame % 5):", ph.round(2))
def solve(fr, per, smooth, wa, free, nT0, nC0, q0, rng=np.random.default_rng(0)):
    O = d["obs"]; ix = np.concatenate([rng.permutation(np.where((O[:, 0] == i) & (O[:, 1] == k))[0])[:per] for i in fr for k in (0, 1)])
    o = O[ix]; fi = np.searchsorted(fr, o[:, 0]); cl = o[:, 1] == 1; r_ = ray(o[:, 2:4]); m, M = len(o), len(fr); g = 5 if free else 0
    w = np.where(cl, .6, 1.)[:, None]
    def unp(p):
        if not free: return nT0, nC0, p.reshape(-1, 6)
        n = np.array([p[0], 1, p[1]]); return n/(n @ np.array([-60/F, 420/F, 1])), p[2:5], p[5:].reshape(-1, 6)
    def res(p):
        nT, nC, q = unp(p); X = r_/np.where(cl, r_ @ nC, r_ @ nT)[:, None]; R = np.array([cv2.Rodrigues(v[:3])[0] for v in q])
        Y = np.einsum("nij,nj->ni", R[fi], X) + q[fi, 3:]; e = w*(F*Y[:, :2]/Y[:, 2:] + C - o[:, 4:6]); e = e*np.sqrt(2*(np.sqrt(1 + e*e) - 1))/np.maximum(abs(e), 1e-9)
        ang = wa*100*(unit(np.diff(lift(RE, nT), axis=0)[0]) @ unit(np.diff(lift(FE, nT), axis=0)[0])); s = smooth*F*((q[2:] - q[1:-1])/DT[2:, None] - (q[1:-1] - q[:-2])/DT[1:-1, None]) if smooth else np.zeros((0, 6))
        return np.r_[e.ravel(), ang, (q[0]*1e4 if fr[0] == 0 else np.zeros(6)), s.ravel()]
    L = len(res(np.r_[q0.ravel()] if not free else np.r_[nT0[0]/nT0[1], nT0[2]/nT0[1], nC0, q0.ravel()])); J = lil_matrix((L, g + 6*M), dtype=int); J[:2*m+1, :g] = 1
    for a in range(m): J[2*a:2*a+2, g+6*fi[a]:g+6+6*fi[a]] = 1
    for a in range(6): J[2*m+1+a, g+a] = 1
    b = 2*m + 7
    if smooth:
        for k in range(M-2):
            for a in range(6): J[b+6*k+a, [g+6*(k+j)+a for j in range(3)]] = 1
    p0 = q0.ravel() if not free else np.r_[nT0[0]/nT0[1], nT0[2]/nT0[1], nC0, q0.ravel()]
    s = least_squares(res, p0, jac_sparsity=J, x_scale="jac", max_nfev=40); return unp(s.x)
fr = [0] + list(range(3, N, 9)); nT, nC, q = solve(fr, 60, 0, 1, True, d["nT"], d["nC"], d["pose"][fr])
q0 = np.array([np.interp(range(N), fr, q[:, k]) for k in range(6)]).T
_, _, Q = solve(list(range(N)), 110, 6, 0, False, nT, nC, q0)
# scale: the clock's front bezel is 11 cm across
Lb, Rb, Tb, Bb = lift([(193, 772), (455, 768), (330, 617), (322, 934)], nC); dx, dy = np.linalg.norm(Lb - Rb), np.linalg.norm(Tb - Bb); m = .11/((dx + dy)/2)
print("clock bezel ratio width/height %.2f  -> 1 unit = %.4f m" % (dx/dy, m))
# metric world frame on the table
Yw = unit(np.diff(lift(RE, nT), axis=0)[0]); Zw = -unit(nT) * np.sign(nT[1]); Xw = np.cross(Yw, Zw); f2 = lift(FE, nT); e = lift(RE, nT)
A = np.c_[e[1]-e[0], -(f2[1]-f2[0])]; t = np.linalg.lstsq(A, f2[0]-e[0], rcond=None)[0]; O0 = e[0] + (e[1]-e[0])*t[0]
B = np.c_[Xw, Yw, Zw]; W2C = np.zeros((N, 3, 4))
for i in range(N):
    R = cv2.Rodrigues(Q[i, :3])[0]; W2C[i] = np.c_[R @ B, (R @ O0 + Q[i, 3:])*m]
world = lambda P, n: (lift(P, n) - O0) @ B * m
print("lens height above table %.1f cm" % (-(W2C[0, :, :3].T @ W2C[0, :, 3])[2]*100), " table depth %.1f cm" % (world([(545, 820)], nT)[0][1]*100))
cam = np.array([-(w[:, :3].T @ w[:, 3]) for w in W2C])*100; print("camera position cm, frames 0/36/65/105/147:", *[cam[i].round(1).tolist() for i in (0, 36, 65, 105, 147)])
print("clock feet, cm from corner (x left, y back):", (world([(205, 968), (415, 938)], nT)*100).round(1).tolist())
def pj(i, X): Y = X @ W2C[i, :, :3].T + W2C[i, :, 3]; return F*Y[:, :2]/Y[:, 2:] + C
O = d["obs"]; T = O[O[:, 1] == 0]; e = np.array([np.linalg.norm(pj(i, world(T[T[:, 0] == i][:, 2:4], nT)) - T[T[:, 0] == i][:, 4:6], axis=1).mean() for i in range(1, N) if (T[:, 0] == i).sum() > 3])
bias = np.array([(pj(i, world(T[T[:, 0] == i][:, 2:4], nT)) - T[T[:, 0] == i][:, 4:6]).mean(0) for i in range(1, N) if (T[:, 0] == i).sum() > 5])
print("table error after smoothing: mean %.2f px, worst frame %.2f px; mean offset per frame worst %.2f px" % (e.mean(), e.max(), np.linalg.norm(bias, axis=1).max()))
acc = np.array([pj(i, np.array([[.05, .08, 0]]))[0] for i in range(N)]); a = np.linalg.norm(np.diff(acc, 2, axis=0), axis=1); print("jitter (frame-to-frame acceleration) mean %.3f px, max %.3f px" % (a.mean(), a.max()))
clock = world([(193, 772), (455, 768), (330, 617), (322, 934)], nC); print("clock bezel L/R/top/bottom, cm:", (clock*100).round(1).tolist())
np.savez("frames/a/camera.npz", W2C=W2C, F=F, C=C, nC_world=np.linalg.lstsq(world([(193, 772), (455, 768), (322, 934), (330, 617)], nC), np.ones(4), rcond=None)[0], DT=DT)
