"""Output frames 120-185: remove the jump every 5th frame of the original footage -> renders/wake/####.png (named by source frame 0-64).
The footage moves 1, 1, .5, .5, 2 in every 5 frames up to frame 65. In even time, slots 0-2 are the originals, slot 3 is original frame 4,
and only slot 4 is new: the picture half way between originals 4 and 5, made with optical flow in both directions. Usage: smooth_wake.py"""
import os, cv2, numpy as np; from concurrent.futures import ThreadPoolExecutor as TP
cv2.setNumThreads(1); END = 65; I = lambda n: cv2.imread(f"renders/table/{n:04d}.png"); G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
yy, xx = np.mgrid[0:1920, 0:1080].astype(np.float32)
def source(n):
    """what plays at source slot n: ('copy', frame) or ('mid', a, b)"""
    if n >= END or n % 5 < 3: return ("copy", n)
    return ("copy", n + 1) if n % 5 == 3 else ("mid", n, n + 1)
def flow(a, b):
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); d.setPatchSize(12); d.setPatchStride(4); d.setVariationalRefinementIterations(8); d.setVariationalRefinementAlpha(30)
    f = d.calc(a, b, None); f = np.dstack([cv2.medianBlur(f[..., i], 5) for i in (0, 1)]); return G(f, 3.)
W = lambda im, f: cv2.remap(im, xx + f[..., 0], yy + f[..., 1], cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
def mid(a, b):
    """picture half way from a to b"""
    A, B = I(a), I(b); ga, gb = (cv2.cvtColor(np.uint8(G(x.astype(np.float32), 1.0)), cv2.COLOR_BGR2GRAY) for x in (A, B)); fab, fba = flow(ga, gb), flow(gb, ga)
    # flow seen from the middle: one fixed-point step for each side
    ha, hb = -.5*fab, -.5*fba
    for _ in range(4): ha = -.5*cv2.remap(fab, xx + ha[..., 0], yy + ha[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); hb = -.5*cv2.remap(fba, xx + hb[..., 0], yy + hb[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    pa, pb = W(A, ha).astype(np.float32), W(B, hb).astype(np.float32); bad = G(np.hypot(*(ha + hb).transpose(2, 0, 1)), 2.)                      # the two sides should be opposite
    diff = G(np.abs(pa - pb).mean(2), 2.5); o = .5*(pa + pb)
    # where the two sides disagree (a fast hand, things behind the clock) nothing is mixed: that spot comes whole from ONE original, carried along by the calm motion around it
    R = ((bad > 1.6) & (diff > 5) | (diff > 13)).astype(np.uint8); R = cv2.morphologyEx(R, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); R = cv2.dilate(R, cv2.getStructuringElement(2, (45, 45))); R = cv2.morphologyEx(R, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (61, 61))); keep = (1 - R).astype(np.float32); calm = []
    for h in (ha, hb): c = h*keep[..., None]; w = keep.copy(); c = G(c, 28) + 1e-3*G(c, 90); w = G(w, 28) + 1e-3*G(w, 90) + 1e-9; c = c/w[..., None]; m = G(1 - keep, 10)[..., None]; m = np.clip(m*2, 0, 1); calm.append(np.float32(h*(1 - m) + c*m))
    one = [W(A, calm[0]).astype(np.float32), W(B, calm[1]).astype(np.float32)]; soft = np.clip(G(cv2.erode(R, np.ones((15, 15), np.uint8)).astype(np.float32), 5), 0, 1)[..., None]; rim = (soft[..., 0] > .1) & (soft[..., 0] < .9)
    cost = [float(np.abs(x - o).mean(2)[rim].mean()) if rim.any() else 0 for x in one]; pick = int(cost[1] < cost[0]); o = o*(1 - soft) + one[pick]*soft
    # averaging softens grain and detail: put the missing fine detail back at the strength of its neighbours
    hf = lambda x: x - G(x, 1.2); e = lambda x: np.sqrt(G((hf(x)**2).mean(2), 14.)); want = .5*(e(W(A, ha).astype(np.float32)) + e(pb)); n = np.random.default_rng(700 + a).standard_normal(o.shape[:2]).astype(np.float32); n = G(n, .9); n /= hf(n).std(); miss = np.minimum(np.sqrt(np.maximum(want**2 - e(o)**2, 0)), 1.2)*(1 - G(cv2.dilate(R, np.ones((31, 31), np.uint8)).astype(np.float32), 8)); o += (n*miss)[..., None]
    return np.uint8(np.clip(o + .5, 0, 255)), float(R.mean()*100), cost[pick]
def make(n):
    s = source(n); p = f"renders/wake/{n:04d}.png"; r = (n, s)
    if s[0] == "copy": im = I(s[1])
    else: im, bad, diff = mid(s[1], s[2]); r = (n, s, round(bad, 1), round(diff, 1))
    cv2.imwrite(p, im); return r
if __name__ == "__main__":
    os.makedirs("renders/wake", exist_ok=True)
    for r in TP(4).map(make, range(END)): len(r) > 2 and print("new frame", r[0], "between", r[1][1:], "| taken whole from one original: %.1f %% of the picture, border mismatch %.1f" % r[2:])
