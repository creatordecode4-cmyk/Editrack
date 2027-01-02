"""Rigid camera solve, source frames 0-147 -> frames/a/camera.npz
One fixed lens, table plane + clock-face plane, 6-dof pose per frame. Table coordinates = frame-0 pixels."""
import cv2, numpy as np, sys
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
N, F, C = 148, 1650.0, np.array([359, 640.]); K = np.array([[F, 0, C[0]], [0, F, C[1]], [0, 0, 1]])
POLY = np.float32([(0,965),(190,985),(420,950),(455,830),(530,822),(465,1170),(0,1140)]); EXT = np.float32([(-330,1010),(0,965),(0,1140),(-330,1115)])
th = np.linspace(0, 2*np.pi, 40); CLOCK = np.float32(np.c_[326 + 112*np.cos(th), 769 + 132*np.sin(th)])
img = [cv2.cvtColor(cv2.imread(f"frames/a/{i:04d}.png"), cv2.COLOR_BGR2GRAY).astype(np.float32) for i in range(N)]
H0 = np.load("frames/a/table_H.npz")["H"]
pr = lambda H, p: cv2.perspectiveTransform(np.float64(p).reshape(-1, 1, 2), H).reshape(-1, 2)
ray = lambda p: np.c_[(np.float64(p) - C) / F, np.ones(len(p))]
def lift(p, n): d = ray(p); return d / (d @ n)[:, None]            # frame-0 pixel -> 3D on plane n.X = 1
def proj(q, X): Y = X @ cv2.Rodrigues(np.float64(q[:3]))[0].T + q[3:]; return F * Y[:, :2] / Y[:, 2:] + C
def homo(q, n): M = K @ (cv2.Rodrigues(np.float64(q[:3]))[0] + np.outer(q[3:], n)) @ np.linalg.inv(K); return M / M[2, 2]
def flat(g, s):
    l = np.log(g + 8); h = l - cv2.GaussianBlur(l, (0, 0), s); sd = np.sqrt(cv2.GaussianBlur(h*h, (0, 0), s*2)) + .012
    return np.clip(128 + 45*cv2.GaussianBlur(h/sd, (0, 0), .8), 0, 255).astype(np.uint8)
def lk(a, b, p, win):
    if len(p) < 4: return np.zeros((0, 2)), np.zeros(0, int)
    kw = dict(winSize=(win, win), maxLevel=1, criteria=(3, 30, .005)); p = np.float32(p).reshape(-1, 1, 2)
    q, s1, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **kw); r, s2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **kw)
    ok = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm((p - r).reshape(-1, 2), axis=1) < .6) & (np.linalg.norm((p - q).reshape(-1, 2), axis=1) < 9)
    return q.reshape(-1, 2)[ok], np.where(ok)[0]

# 1. table plane and poses from the reliable homographies
fr = list(range(0, 61, 6)); X = np.float64([(x, y) for x in (20, 170, 320, 450) for y in (1000, 1060, 1130)] + [(480, 870), (520, 840), (470, 960)])
o = [pr(H0[i], X) for i in fr]
def r0(p): P3 = lift(X, p[:3]); return np.concatenate([proj(p[3+6*k:9+6*k], P3) - o[k+1] for k in range(len(fr)-1)]).ravel()
n = np.array([-.07, .99, .11]); n /= n @ ray([(300, 1060)])[0]
s = least_squares(r0, np.r_[n, np.zeros(6*(len(fr)-1))], x_scale="jac"); nT = s.x[:3]; print("table plane fit rms %.2f px" % np.sqrt((s.fun**2).mean()*2))
pose = {0: np.zeros(6)}
for i in range(1, 62): pose[i] = least_squares(lambda q: (proj(q, lift(X, nT)) - pr(H0[i], X)).ravel(), pose[i-1]).x

# 2. sequential tracking against warped references
refs = {"T": {}, "C": {}}; planes = {"T": nT, "C": None}; obs = []
def add_ref(k, i, H):
    m = np.zeros(img[0].shape, np.uint8)
    for poly in ([POLY, EXT] if k == "T" else [CLOCK]): cv2.fillPoly(m, [np.int32(pr(H, poly))], 255)
    sc = np.sqrt(abs(np.linalg.det(H[:2, :2]))); m = cv2.erode(m, np.ones((3, 3)))
    f = flat(img[i], max(4, 12*sc)) if k == "T" else np.uint8(img[i]); p = cv2.goodFeaturesToTrack(f, 400 if k == "T" else 150, .01, max(2.5, 8*sc), mask=m)
    if p is not None: refs[k][i] = (p.reshape(-1, 2).astype(float), H)
def match(k, i, H, rs):
    """Track plane k into frame i from references rs; returns frame-0 plane coords and pixels."""
    poly = np.vstack([POLY, EXT]) if k == "T" else CLOCK; sc = np.sqrt(abs(np.linalg.det(H[:2, :2]))); up = float(np.clip(.9/sc, 1, 3))
    b = pr(H, poly); x0, y0 = np.int32(np.clip(b.min(0) - 25, 0, (680, 1240))); x1, y1 = np.int32(np.clip(b.max(0) + 25, (30, 30), (718, 1280)))
    size = (int((x1-x0)*up), int((y1-y0)*up)); Sh = np.array([[up, 0, -x0*up], [0, up, -y0*up], [0, 0, 1.]])
    pre = (lambda g: flat(g, max(5, 12*sc*up))) if k == "T" else (lambda g: np.uint8(np.clip(g, 0, 255)))
    cur = pre(cv2.warpPerspective(img[i], Sh, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)); A, B = [], []
    for r in rs:
        p, Hr = refs[k][r]; T = H @ np.linalg.inv(Hr); T /= T[2, 2]; z = np.sqrt(abs(np.linalg.det(T[:2, :2]))); bx = pr(Hr, poly); src = img[r]
        if z < .85:
            a0, b0 = np.int32(np.clip(bx.min(0) - 40, 0, (680, 1240))); a1, b1 = np.int32(np.clip(bx.max(0) + 40, (30, 30), (718, 1280)))
            src = src.copy(); src[b0:b1, a0:a1] = cv2.GaussianBlur(src[b0:b1, a0:a1], (0, 0), .5*np.sqrt(1/z**2 - 1))
        w = pre(cv2.warpPerspective(src, Sh @ T, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)); pw = pr(Sh @ T, p)
        ok = (pw > 3).all(1) & (pw[:, 0] < size[0]-4) & (pw[:, 1] < size[1]-4); q, ix = lk(w, cur, pw[ok], 17 if k == "T" else 15)
        A.append(pr(np.linalg.inv(Hr), p[ok][ix])); B.append(pr(np.linalg.inv(Sh), q))
    return np.vstack(A), np.vstack(B)
pick = lambda k, i: [r for r in sorted(refs[k]) if r < i][-3:] + [r for r in sorted(refs[k])[:1] if r not in [r for r in sorted(refs[k]) if r < i][-3:]]
# clock: free homography to frame 60, then its plane
Hc = [np.eye(3)]; add_ref("C", 0, Hc[0])
for i in range(1, 61):
    a, b = match("C", i, Hc[-1] if i < 2 else Hc[-1] @ np.linalg.inv(Hc[-2]) @ Hc[-1], pick("C", i)); h, _ = cv2.findHomography(a, b, cv2.RANSAC, 1.2); Hc.append(h)
    if i % 12 == 0: add_ref("C", i, h)
oc = [pr(Hc[i], CLOCK[::4]) for i in fr[1:]]
nC = min((least_squares(lambda n: np.concatenate([proj(pose[i], lift(CLOCK[::4], n)) - oc[k] for k, i in enumerate(fr[1:])]).ravel(), g) for g in
          [np.r_[a, 0, 1]*z for a in (-.5, 0, .5) for z in (.3, .5, .8)]), key=lambda s: s.cost); print("clock plane fit rms %.2f px" % np.sqrt((nC.fun**2).mean()*2)); planes["C"] = nC.x
refs["C"] = {}
for k in "TC": add_ref(k, 0, np.eye(3))
def solve(q0, A, B, w):
    X3 = np.vstack([lift(a, planes[k]) for k, a in zip("TC", A)]); b = np.vstack(B); W = np.concatenate([np.full(len(a), v) for a, v in zip(A, w)])
    return least_squares(lambda q: ((proj(q, X3) - b)*W[:, None]).ravel(), q0, loss="soft_l1", f_scale=.5, x_scale=[.01]*3+[.1]*3).x
pose_s = {0: np.zeros(6)}
for i in range(1, N):
    q = pose[i] if i in pose else 2*pose_s[i-1] - pose_s[i-2]
    for it in range(2):
        m = {k: match(k, i, homo(q, planes[k]), pick(k, i)) for k in "TC"}; A, B = [m[k][0] for k in "TC"], [m[k][1] for k in "TC"]
        q = solve(q, A, B, (1, .5 * min(1, (len(A[0])+20)/max(1, len(A[1])))))
    pose_s[i] = q; e = {}
    for k in "TC":
        d = np.linalg.norm(proj(q, lift(m[k][0], planes[k])) - m[k][1], axis=1); g = d < 1.5; e[k] = (len(d), g.sum(), np.sqrt((d[g]**2).mean()) if g.any() else 9)
        obs += [(i, k, *x, *y) for x, y in zip(m[k][0][g], m[k][1][g])]
    if i % 12 == 0: [add_ref(k, i, homo(q, planes[k])) for k in "TC"]
    if i % 9 == 0 or i == N-1: print("frame %3d  table %3d/%3d %.2f px   clock %3d/%3d %.2f px" % (i, e["T"][1], e["T"][0], e["T"][2], e["C"][1], e["C"][0], e["C"][2]), flush=True)
fo = np.array([(o[0], o[1] == "C", *o[2:]) for o in obs]); np.savez("frames/a/camera_raw.npz", pose=np.array([pose_s[i] for i in range(N)]), nT=planes["T"], nC=planes["C"], obs=fo, F=F)
