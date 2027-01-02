"""Checks on the RENDERED frames 0-374 in renders/abc_v2/: joins, notifications, reading time, Sam's face and edge, flashing, sound. Usage: check_abc.py [SECTIONS like 1 2 3, default all] (sections can run at the same time)"""
import sys, os, cv2, numpy as np; sys.path.insert(0, os.path.dirname(__file__)); import notify as N; from concurrent.futures import ThreadPoolExecutor as TP
cv2.setNumThreads(1); I = lambda n: cv2.imread(f"renders/abc_v2/{n:04d}.png") if n < 375 else cv2.imread(f"renders/table/{n-270:04d}.png"); bl = lambda a: cv2.GaussianBlur(a.astype(np.float32), (0, 0), 3); bad = []; SEC = sys.argv[1:] or list('123456')
def need(ok, txt): print("  OK  " if ok else "  FAIL", txt); ok or bad.append(txt)
if '1' in SEC:
    t = cv2.imread("renders/table/0105.png")
    print("1. joins (frame 375 is the first frame of part D)")
    def step(a, b): return float(np.abs(bl(I(a)) - bl(I(b))).mean())
    for a in (119, 224, 374): s = [step(a + i, a + i + 1) for i in (-2, -1, 0, 1, 2)]; sh = cv2.phaseCorrelate(*[bl(I(x)).mean(2).astype(np.float64) for x in (a, a + 1)], cv2.createHanningWindow((1080, 1920), cv2.CV_64F))[0]; need(s[2] <= max(1.0, 1.5*max(s[1], s[3])) and max(map(abs, sh)) < 1.5, "%d-%d: change %.2f (steps before/after %.2f %.2f | %.2f %.2f), shift %.2f %.2f px" % (a, a+1, s[2], s[0], s[1], s[3], s[4], *sh))
    t = cv2.imread("renders/table/0105.png"); need(np.array_equal(t, I(225)) and np.array_equal(t, I(374)), "225 and 374 are the untouched freeze frame"); need(all(np.array_equal(I(n), cv2.imread(f"renders/table/{n-120:04d}.png")) for n in range(185, 225, 5)), "frames 185-224 are the approved phone shot, unchanged")
if '2' in SEC:
    print("2. notifications")
    for k, m in enumerate(N.MSG):
        S = [(f, s) for f in range(120) if (s := N.state(k, f))]; a = np.array([s["a"] for _, s in S]); y = np.array([s["y"] for _, s in S]); z = np.array([s["s"] for _, s in S]); p = a.argmax(); full = [f for f, s in S if s["a"] > .8]; seen = [f for f, s in S if s["a"] > .3]
        need((np.diff(a[:p+1]) >= 0).all() and (np.diff(a[p:]) <= 1e-9).all() and (np.diff(y) <= 1e-9).all() and (np.diff(z) <= 1e-9).all() and S[-1][0] < 119, "'%s': opacity up once, down once; only drifts upwards (%d px in all); bright %.1f s, readable %.1f s; gone after frame %d" % (m["text"], y[0] - y[-1], len(full)/30, len(seen)/30, S[-1][0]))
    need(max(sum(N.state(k, f) is not None for k in range(4)) for f in range(120)) <= 2, "never more than two at once"); gl = cv2.fillConvexPoly(np.zeros((1920, 1080), np.uint8), np.int32(N.SCREEN), 1); gl = cv2.dilate(gl, np.ones((7, 7))); need(max(float(N.reflection(f)[gl == 0].max()) for f in range(10, 118, 9)) < 1, "reflection adds no light outside the phone's glass")
if '3' in SEC:
    print("3. waking up, frames 120-189: even motion")
    import smooth_wake as SW; A_ = lambda n: cv2.resize(cv2.cvtColor(I(n), cv2.COLOR_BGR2GRAY), (540, 960), interpolation=cv2.INTER_AREA); O_ = lambda n: cv2.resize(cv2.cvtColor(cv2.imread(f"renders/table/{n-120:04d}.png"), cv2.COLOR_BGR2GRAY), (540, 960), interpolation=cv2.INTER_AREA)
    def move(im):
        """camera step per frame, px: points on the clock, the table and the wall"""
        def one(n):
            g, h = im(n), im(n + 1); m = np.zeros_like(g); m[520:900, 20:200] = 255; p = cv2.goodFeaturesToTrack(g, 200, .01, 6, mask=m); q, ok, _ = cv2.calcOpticalFlowPyrLK(g, h, p, None, winSize=(25, 25)); q2, ok2, _ = cv2.calcOpticalFlowPyrLK(h, g, q, None, winSize=(25, 25)); k = (ok[:, 0] & ok2[:, 0]).astype(bool) & (np.hypot(*(p - q2)[:, 0].T) < .3); return 2*float(np.median(np.hypot(*(q - p)[k][:, 0].T)))
        with TP(2) as ex: return np.array(list(ex.map(one, range(120, 189))))
    w, o = move(A_), move(O_); jump = lambda v: np.array([v[i]/np.median(np.r_[v[max(i-4, 0):i], v[i+1:i+5]]) for i in range(65)])
    need(jump(w).max() < 1.6, "largest step compared with its neighbours: x%.2f now, x%.2f in the original footage" % (jump(w).max(), jump(o).max())); need(all(np.array_equal(I(120 + n), cv2.imread(f"renders/table/{SW.source(n)[1]:04d}.png")) for n in range(0, 65, 3) if SW.source(n)[0] == "copy"), "4 of every 5 frames are originals, untouched")
if '4' in SEC:
    t = cv2.imread("renders/table/0105.png")
    print("4. Sam"); sam = np.load("frames/c/sam.npy"); al = sam[..., 3]; import comp_part_c as C; AX, AY = C.AX, C.AY; ss = lambda x: (lambda t: t*t*(3-2*t))(np.clip(x, 0, 1))
    scale = lambda n: C.cam(n - 225)[0]
    def back(n): s = scale(n); return cv2.warpAffine(I(n).astype(np.float32), np.float32([[s, 0, AX*(1-s)], [0, s, AY*(1-s)]]), (1080, 1920), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)      # Sam held still
    yy, xx = np.mgrid[0:1920, 0:1080]; face = (((xx - 452)/88.)**2 + ((yy - 775)/112.)**2 < 1) & (al > .99); ref = t[face].astype(np.float32); ed = (cv2.dilate((al > .5).astype(np.uint8), np.ones((5, 5))) - cv2.erode((al > .5).astype(np.uint8), np.ones((5, 5)))) > 0; ed &= (yy > 640) & (yy < 850)        # head and hair: nothing passes in front of them (boxes land on the shoulders)
    with TP(4) as ex: R = list(ex.map(lambda n: (lambda b: (float(np.corrcoef(b[face].ravel(), ref.ravel())[0, 1]), float(np.percentile(np.abs(b[face] - ref), 99.5)), b[630:1050, 280:900][ed[630:1050, 280:900]].astype(np.float32)))(back(n)), range(225, 375)))
    c = [r[0] for r in R]; w = [r[1] for r in R]; need(min(c) > .985, "face in every frame matches the photo: lowest match %.4f at frame %d, largest local change %.0f/255" % (min(c), 225 + int(np.argmin(c)), max(w)))
    E_ = np.stack([r[2] for r in R]).mean(-1); quiet = [i for i in range(74, 129)]; fl = np.abs(E_[1:-1] - .5*(E_[:-2] + E_[2:])).mean(1); need(fl[[i-1 for i in quiet]].max() < 2.5, "cutout edge, frame-to-frame flicker: %.2f/255 while it holds (grain alone gives about 1), worst in the whole intro %.1f at frame %d" % (fl[[i-1 for i in quiet]].max(), fl.max(), 226 + int(fl.argmax())))
    ring = (cv2.dilate((al > .02).astype(np.uint8), np.ones((31, 31))) > 0) & (al < .5)
    def halo(n):
        """around Sam, where the page has gone: difference from the real picture (its soft shadow allowed for)"""
        s = scale(n); u, c = C.leaf(n - 225); m = (cv2.warpAffine(ring.astype(np.uint8), np.float32([[s, 0, AX*(1-s)], [0, s, AY*(1-s)]]), (1080, 1920)) > 0) & (u < -170); r = C.aff(t.astype(np.float32), s, cv2.BORDER_REPLICATE) if s != 1 else t.astype(np.float32); return float(np.percentile(np.abs(cv2.GaussianBlur(I(n).astype(np.float32) - r, (0, 0), 1.5))[m], 99.9)) if m.sum() > 500 else 0.
    h = [halo(n) for n in range(355, 375)]; need(max(h) < 3, "no halo or gap around Sam while the page turns: largest difference from the real picture %.1f/255 (frame %d)" % (max(h), 355 + int(np.argmax(h))))
if '5' in SEC:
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
if '6' in SEC:
    print("6. sound")
    from scipy.io import wavfile; sr, W_ = wavfile.read("renders/abc.wav"); a, b = round(4*sr), round(7.5*sr); need(len(W_) == round(12.5*sr) and not W_[:a].any() and not W_[b:].any(), "parts A and C are completely silent"); import subprocess; src = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", "assets/ad.mp4", "-t", "3.6", "-f", "s16le", "-ac", "2", "-ar", str(sr), "-"], capture_output=True).stdout, np.int16).reshape(-1, 2)[:b-a]; k = sr//50; need(np.abs(W_[a+k:b-k].astype(int) - src[k:-k]).max() <= 2, "part B is the sound of the original video, nothing added")
print("PROBLEMS:" if bad else "ALL PASSED", bad or "")
