"""Checks on the RENDERED frames 0-374 in renders/abc/: joins, notifications, reading time, Sam's face and edge, flashing. About a minute. Usage: check_abc.py"""
import sys, os, cv2, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import notify as N; from concurrent.futures import ThreadPoolExecutor as TP
cv2.setNumThreads(1); I = lambda n: cv2.imread(f"renders/abc/{n:04d}.png") if n < 375 else cv2.imread(f"renders/table/{n-270:04d}.png"); bl = lambda a: cv2.GaussianBlur(a.astype(np.float32), (0, 0), 3); bad = []
def need(ok, txt): print("  OK  " if ok else "  FAIL", txt); ok or bad.append(txt)
print("1. joins (frame 375 is the first frame of part D)")
def step(a, b): return float(np.abs(bl(I(a)) - bl(I(b))).mean())
for a in (119, 224, 374): s = [step(a + i, a + i + 1) for i in (-2, -1, 0, 1, 2)]; sh = cv2.phaseCorrelate(*[bl(I(x)).mean(2).astype(np.float64) for x in (a, a + 1)], cv2.createHanningWindow((1080, 1920), cv2.CV_64F))[0]; need(s[2] <= max(1.0, 1.5*max(s[1], s[3])) and max(map(abs, sh)) < 1.5, "%d-%d: change %.2f (steps before/after %.2f %.2f | %.2f %.2f), shift %.2f %.2f px" % (a, a+1, s[2], s[0], s[1], s[3], s[4], *sh))
t = cv2.imread("renders/table/0105.png"); need(np.array_equal(t, I(225)) and np.array_equal(t, I(374)), "225 and 374 are the untouched freeze frame"); need(all(np.array_equal(I(n), cv2.imread(f"renders/table/{n-120:04d}.png")) for n in range(120, 225, 8)), "part B is the approved phone shot, unchanged")
print("2. notifications")
for k, m in enumerate(N.MSG):
    S = [(f, s) for f in range(120) if (s := N.state(k, f))]; a = np.array([s["a"] for _, s in S]); y = np.array([s["y"] for _, s in S]); z = np.array([s["s"] for _, s in S]); p = a.argmax(); full = [f for f, s in S if s["a"] > .8]; seen = [f for f, s in S if s["a"] > .3]
    need((np.diff(a[:p+1]) >= 0).all() and (np.diff(a[p:]) <= 1e-9).all() and (np.diff(y) <= 1e-9).all() and (np.diff(z) <= 1e-9).all() and S[-1][0] < 119, "'%s': opacity up once, down once; only drifts upwards (%d px in all); bright %.1f s, readable %.1f s; gone after frame %d" % (m["text"], y[0] - y[-1], len(full)/30, len(seen)/30, S[-1][0]))
need(max(sum(N.state(k, f) is not None for k in range(4)) for f in range(120)) <= 2, "never more than two at once"); gl = cv2.fillConvexPoly(np.zeros((1920, 1080), np.uint8), np.int32(N.SCREEN), 1); gl = cv2.dilate(gl, np.ones((7, 7))); need(max(float(N.reflection(f)[gl == 0].max()) for f in range(10, 118, 9)) < 1, "reflection adds no light outside the phone's glass")
print("4. Sam"); sam = np.load("frames/c/sam.npy"); al = sam[..., 3]; AX, AY = 470, 1150; ss = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x, 0, 1))
def scale(n): l = n - 225; e = np.clip((l - 141)/8., 0, 1) if l > 141 else 0; return 1 + .07*ss(l/130.)*(1 - ss(e))
def back(n): s = scale(n); return cv2.warpAffine(I(n).astype(np.float32), np.float32([[s, 0, AX*(1-s)], [0, s, AY*(1-s)]]), (1080, 1920), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)      # Sam held still
yy, xx = np.mgrid[0:1920, 0:1080]; face = (((xx - 452)/88.)**2 + ((yy - 775)/112.)**2 < 1) & (al > .99); ref = t[face].astype(np.float32); ed = (cv2.dilate((al > .5).astype(np.uint8), np.ones((5, 5))) - cv2.erode((al > .5).astype(np.uint8), np.ones((5, 5)))) > 0; ed &= (yy > 640) & (yy < 1040)
with TP(4) as ex: R = list(ex.map(lambda n: (lambda b: (float(np.corrcoef(b[face].ravel(), ref.ravel())[0, 1]), float(np.percentile(np.abs(b[face] - ref), 99.5)), b[630:1050, 280:900][ed[630:1050, 280:900]].astype(np.float32)))(back(n)), range(225, 375)))
c = [r[0] for r in R]; w = [r[1] for r in R]; need(min(c) > .985, "face in every frame matches the photo: lowest match %.4f at frame %d, largest local change %.0f/255" % (min(c), 225 + int(np.argmin(c)), max(w)))
E_ = np.stack([r[2] for r in R]).mean(-1); quiet = [i for i in range(112, 140)]; fl = np.abs(E_[1:-1] - .5*(E_[:-2] + E_[2:])).mean(1); need(fl[[i-1 for i in quiet]].max() < 2.5, "cutout edge, frame-to-frame flicker: %.2f/255 while it holds (grain alone gives about 1), worst in the whole intro %.1f at frame %d" % (fl[[i-1 for i in quiet]].max(), fl.max(), 226 + int(fl.argmax())))
print("5. flashing (limit: no area changes light-dark-light more than 3 times in one second)")
def lum(n): a = cv2.resize(I(n), (54, 96), interpolation=cv2.INTER_AREA).astype(np.float32)/255; a = np.where(a <= .04045, a/12.92, ((a + .055)/1.055)**2.4); return a @ np.array([.0722, .7152, .2126], np.float32)
with TP(4) as ex: Y = np.stack(list(ex.map(lum, range(375))))
def turns(v):
    """frames where brightness has swung by 10 % of full white and turned round"""
    o = []; ext = v[0]; d = 0
    for i, x in enumerate(v):
        if d >= 0 and x > ext or d <= 0 and x < ext:
            if d == 0 and abs(x - v[0]) >= .1: d = 1 if x > v[0] else -1; o.append(i)
            if d: ext = x
        elif d and abs(x - ext) >= .1 and min(x, ext) < .8: d = -d; ext = x; o.append(i)
    return o
cnt = np.zeros((345, 96*54), int)
for j, v in enumerate(Y.reshape(375, -1).T):
    for i in turns(v): cnt[max(0, i - 29):i + 1, j] += 1
area = (cnt > 6).mean(1); need(area.max() < .01, "more than 3 flashes in a second: %.2f %% of the picture at most" % (100*area.max())); m = Y.mean((1, 2)); d = np.diff(m); need(len([i for i in range(1, 374) if abs(d[i]) > .03 and abs(d[i-1]) > .03 and d[i]*d[i-1] < 0]) == 0, "whole picture never blinks; largest single step %.3f at frame %d" % (np.abs(d).max(), 1 + int(np.abs(d).argmax())))
print("PROBLEMS:" if bad else "ALL PASSED", bad or "")
