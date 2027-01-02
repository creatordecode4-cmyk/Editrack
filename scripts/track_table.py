"""Track the wooden tabletop, source frames 0-147 -> frames/a/table_H.npz
Each frame is matched to warped reference frames (no chained drift), lighting removed, RANSAC homography.
Table coordinates = pixels of source frame 0."""
import cv2, numpy as np
import sys
N = int(sys.argv[1]) if len(sys.argv) > 1 else 148
POLY = np.float32([(0,965),(190,985),(420,950),(455,830),(530,822),(465,1170),(0,1140)])
img = [cv2.cvtColor(cv2.imread(f"frames/a/{i:04d}.png"), cv2.COLOR_BGR2GRAY).astype(np.float32) for i in range(N)]
def flat(g, s):
    """Log high-pass with local contrast normalisation: keeps knots and grain, drops sun and shadow."""
    l = np.log(g + 8); h = l - cv2.GaussianBlur(l, (0, 0), s); sd = np.sqrt(cv2.GaussianBlur(h * h, (0, 0), s * 2)) + .012
    return np.clip(128 + 45 * cv2.GaussianBlur(h / sd, (0, 0), .7), 0, 255).astype(np.uint8)
P = lambda H, p: cv2.perspectiveTransform(np.float32(p).reshape(-1, 1, 2), H).reshape(-1, 2)
LK = dict(winSize=(21, 21), maxLevel=2, criteria=(3, 40, .003))
def track(a, b, p):
    p = np.float32(p).reshape(-1, 1, 2)
    if len(p) < 8: return np.zeros((0, 2)), np.zeros(0, int)
    q, s1, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **LK); r, s2, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, **LK)
    ok = (s1.ravel() == 1) & (s2.ravel() == 1) & (np.linalg.norm((p - r).reshape(-1, 2), axis=1) < .5)
    return q.reshape(-1, 2)[ok], np.where(ok)[0]
H = [np.eye(3)]; refs = {}; obs = []; stats = []
def region(i):
    """Visible wood: the given polygon, plus the table left of it as the camera pulls back. Clock excluded by polygon shape."""
    m = np.zeros(img[0].shape, np.uint8); cv2.fillPoly(m, [np.int32(P(H[i], POLY))], 255)
    if i > 20:
        ext = np.float32([(-330, 1010), (0, 965), (0, 1140), (-330, 1115)])
        cv2.fillPoly(m, [np.int32(P(H[i], ext))], 255)
    return cv2.erode(m, np.ones((5, 5)))
def add_ref(i):
    sc = np.sqrt(abs(np.linalg.det(H[i][:2, :2]))); f = flat(img[i], max(5, 14 * sc))
    p = cv2.goodFeaturesToTrack(f, 500, .01, max(3, 9 * sc), mask=region(i)).reshape(-1, 2)
    refs[i] = p; return len(p)
add_ref(0)
for i in range(1, N):
    blur = {}
    G = H[i-1] @ np.linalg.inv(H[i-2]) @ H[i-1] if i > 1 else H[0]
    for it in range(2):
        A, B = [], []
        # work only on the table's bounding box: much faster than the whole frame
        g = G / G[2, 2]; s = max(4, 12 * np.sqrt(abs(np.linalg.det(g[:2, :2])))); bb = P(g, np.vstack([POLY, [(-330, 1010), (-330, 1115)]])) 
        x0, y0 = np.clip(np.int32(bb.min(0) - 50), 0, (700, 1250)); x1, y1 = np.clip(np.int32(bb.max(0) + 50), (20, 20), (718, 1280)); off = np.array([x0, y0])
        cur = flat(img[i][y0:y1, x0:x1], s); Sh = np.array([[1, 0, -x0], [0, 1, -y0], [0, 0, 1.]])
        for r in sorted(refs)[-3:] + [k for k in (0,) if k not in sorted(refs)[-3:]]:
            T = G @ np.linalg.inv(H[r]);
            T = T / T[2, 2]; k = np.sqrt(abs(np.linalg.det(T[:2, :2]))); src = img[r]
            if k < .8 and it == 0 and (r, i) not in blur: blur[(r, i)] = cv2.GaussianBlur(src, (0, 0), .5 * np.sqrt(1 / k**2 - 1))
            src = blur.get((r, i), src)
            w = cv2.warpPerspective(src, Sh @ T, (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            pw = P(T, refs[r]); ok = (pw[:, 0] > x0 + 2) & (pw[:, 0] < x1 - 3) & (pw[:, 1] < y1 - 3) & (pw[:, 1] > y0 + 2)
            q, idx = track(flat(w, s), cur, pw[ok] - off); q = q + off
            A.append(P(np.linalg.inv(H[r]), refs[r][ok][idx])); B.append(q)
        a, b = np.vstack(A), np.vstack(B)
        Hn, inl = cv2.findHomography(a, b, cv2.USAC_MAGSAC, 1.0, maxIters=1000, confidence=.995); G = Hn
    inl = inl.ravel() > 0; e = np.linalg.norm(P(G, a[inl]) - b[inl], axis=1)
    H.append(G / G[2, 2]); obs.append((np.full(inl.sum(), i), a[inl], b[inl])); stats.append((i, len(a), inl.sum(), np.sqrt((e**2).mean())))
    if i % 12 == 0: add_ref(i)
    if '-v' in sys.argv and i % 3 == 0: print(i, len(a), inl.sum(), round(float(np.sqrt((e**2).mean())), 2), 'corner', P(H[i], [(475, 1172)])[0].round(1), 'back', P(H[i], [(540, 822)])[0].round(1), flush=True)
H = np.array(H)
np.savez("frames/a/table_H.npz", H=H, f=np.concatenate([o[0] for o in obs]), a=np.vstack([o[1] for o in obs]), b=np.vstack([o[2] for o in obs]))
for s in stats[::10] + stats[-1:]: print("frame %3d  matches %4d  inliers %4d  rms %.2f px" % s)
