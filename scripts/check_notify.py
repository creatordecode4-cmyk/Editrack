"""Part A checks on all 120 frames: text inside x 80-960, y 270-1250, never more than two pills, all gone at the end."""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import notify as N
lo, hi, most = np.full(2, 9999.), np.zeros(2), 0
for f in range(120):
    n = 0
    for k in range(4):
        s = N.state(k, f)
        if not s: continue
        n += s["a"] > .02; ys, xs = np.where(N.tex(k)[:, 300:, 3] > .5); H = N.homog(s, f, k)
        P = np.array([[x/2 - N.MSG[k]["w"]/2, y/2 - N.MSG[k]["h"]/2, 1] for x in (xs.min() + 300, xs.max() + 300) for y in (ys.min(), ys.max())]) @ H.T; P = P[:, :2]/P[:, 2:]
        if s["a"] > .02: lo, hi = np.minimum(lo, P.min(0)), np.maximum(hi, P.max(0))
    most = max(most, n)
ok = lo[0] >= 80 and lo[1] >= 270 and hi[0] <= 960 and hi[1] <= 1250 and most <= 2 and not any(N.state(k, 119) for k in range(4))
print("OK" if ok else "PROBLEM", "| text x %.0f-%.0f, y %.0f-%.0f | most pills at once %d" % (lo[0], hi[0], lo[1], hi[1], most))
