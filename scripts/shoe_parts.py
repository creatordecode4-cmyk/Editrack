"""All parts of the sneaker as meshes (numpy). build() -> {name: dict(V, F, N, uv, attrs, mat, part)}. Parts: laces, tongue, upper, insole, midsole, strip, outsole.
Every leather piece is cut out of the upper's surface along an outline traced from the sheet, then gets its own thickness, a round edge, a stitch groove and real threads."""
import numpy as np, cv2; from scipy.spatial import cKDTree; from scipy.interpolate import splprep, splev; from scipy.ndimage import map_coordinates, gaussian_filter
import shoe_geo as G; from shoe_geo import ss, mix, MID; from shoe_trace import side, top, MS, GZ
unit = lambda v: v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9); up = G.upper
def frame(ph, t):
    """point, outward normal and the two tangents (per unit phi, t) at free places"""
    e, f = 2e-4, 2e-3; P = up(ph % 1, t); a = (up((ph + e) % 1, t) - up((ph - e) % 1, t))/(2*e); b = (up(ph % 1, np.minimum(t + f, 1)) - up(ph % 1, np.maximum(t - f, 0)))/(np.minimum(t + f, 1) - np.maximum(t - f, 0))[..., None]; return P, unit(np.cross(a, b)), a, b
# ---- places on the sheet -> (phi, t)
NU, NV = 1600, 190; A, T_, P0 = G.grid(NU, NV); N0 = G.normals(P0); _f = (slice(None, None, 2), slice(None, None, 1)); fa, ft, fp, fn = A[_f].ravel(), T_[_f].ravel(), P0[_f].reshape(-1, 3), N0[_f].reshape(-1, 3); LAT = fa < .5; TREE = {}
def find(q, ax, s, key):
    """nearest place on one side of the shoe (s -1: -Y side, 1: +Y side, 0: both) as seen along one axis"""
    if (key, s) not in TREE: m = (LAT if s < 0 else ~LAT if s > 0 else np.ones(len(fa), bool)) & {"side": fn[:, 1]*(s or 1) > .02, "top": fn[:, 2] > .04, "back": fn[:, 0] > .05}[key]; TREE[key, s] = (np.where(m)[0], cKDTree(fp[m][:, ax]))
    i, tr = TREE[key, s]; d, j = tr.query(q, 5); w = 1/(d + .05)**2; w /= w.sum(1, keepdims=True); f0 = fa[i[j[:, :1]]]; return np.c_[f0[:, 0] + (((fa[i[j]] - f0 + .5) % 1 - .5)*w).sum(1), (ft[i[j]]*w).sum(1)]            # phi jumps from 1 to 0 at the toe: average the differences
def curve(p, n=60, s=0., closed=False): p = np.asarray(p, float); k = min(3, len(p) - 1); tck, _ = splprep(p.T, s=s, k=k); return np.array(splev(np.linspace(0, 1, n), tck)).T
def sd(p, s=-1, n=70, smooth=True): q = np.array(side(*np.array(p, float).T)).T; q = curve(q, n) if smooth else np.concatenate([mix(q[i], q[i+1], np.linspace(0, 1, 30)[:, None]) for i in range(len(q) - 1)]); return find(q, [0, 2], s, "side")                     # side view pixels
def tp(p, n=60): q = np.array(top(*np.array(p, float).T)).T; return find(curve(q, n), [0, 1], 0, "top")
def yz(p, n=60): return find(curve(p, n), [1, 2], 0, "back")
sgn = lambda a: np.c_[(a[:, 0] + .5) % 1 - .5, a[:, 1]]                                                         # phi around the toe: -.5 .. .5
class Panel:
    """segs: list of (points (phi, t), stitched?) that close to one outline"""
    def __init__(s, name, segs, th, r=.5, under=(), rows=(2.3,), puff=.35, mat="leather", groove=.34):
        s.name, s.th, s.r, s.under, s.rows, s.puff, s.mat, s.groove = name, th, r, list(under), rows, puff, mat, groove; pts = np.concatenate([a for a, _ in segs]); fl = np.concatenate([np.full(len(a), bool(b)) for a, b in segs]); s.c = pts[:, 0].mean(); q = np.r_[pts, pts[:1]]; X = up(q[:, 0] % 1, q[:, 1]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; n = int(d[-1]/.12); u = np.linspace(0, d[-1], n, endpoint=False); s.pt = np.c_[np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])]; s.fl = np.r_[fl, fl[:1]][np.clip(np.searchsorted(d, u, side="right") - 1, 0, len(fl) - 1)]; s.X, s.Nn, a, b = frame(s.pt[:, 0], s.pt[:, 1]); s.tan = unit(np.roll(s.X, -2, 0) - np.roll(s.X, 2, 0)); s.tree = cKDTree(s.X)
        lo, hi = s.pt.min(0) - [.004, .02], s.pt.max(0) + [.004, .02]; s.lo, s.sc = lo, np.array([6000, 2400])/(hi - lo); s.im = cv2.fillPoly(np.zeros((2400, 6000), np.uint8), [np.int32(np.round((s.pt - lo)*s.sc*16))], 1, shift=4); i = np.arange(0, n, 40); c = np.cross(s.Nn, s.tan); q2 = s.X[i] + c[i]*.5; s.ori = 1.; s.ori = np.sign(np.median(s.sdf(s._inv(i, c[i]*.5), q2)[0])) or 1.
    def _inv(s, i, v): P, N, a, b = frame(s.pt[i, 0], s.pt[i, 1]); g11, g12, g22 = (a*a).sum(1), (a*b).sum(1), (b*b).sum(1); va, vb = (v*a).sum(1), (v*b).sum(1); D = g11*g22 - g12**2; return s.pt[i] + np.c_[(va*g22 - vb*g12)/D, (vb*g11 - va*g12)/D]
    def sdf(s, pt, X):
        """distance to the outline in mm, + inside; and its direction of growth"""
        d, i = s.tree.query(X); v = X - s.X[i]; v = v - (v*s.tan[i]).sum(1, keepdims=True)*s.tan[i]*(np.abs((v*s.tan[i]).sum(1, keepdims=True)) < .1); d = np.linalg.norm(v, axis=1); ph = (pt[:, 0] - s.c + .5) % 1 - .5 + s.c; x = np.round((np.c_[ph, pt[:, 1]] - s.lo)*s.sc).astype(int); ok = (x[:, 0] >= 0) & (x[:, 1] >= 0) & (x[:, 0] < 6000) & (x[:, 1] < 2400); ins = np.zeros(len(X), bool); ins[ok] = s.im[x[ok, 1], x[ok, 0]] > 0; c = np.cross(s.Nn[i], s.tan[i])*s.ori; near = d < .12; ins[near] = (v[near]*c[near]).sum(1) > 0; sg = np.where(ins, 1., -1.); g = sg[:, None]*v/np.maximum(d, 1e-9)[:, None]; g[d < .04] = c[d < .04]; return sg*d, g
    def prof(s, d):
        """height over what lies below, and slope"""
        q = np.clip(d/s.r, 0, 1); h = s.th*np.sqrt(np.clip(1 - (1 - q)**2, 0, 1)); dh = np.where(d < s.r, s.th*(1 - q)/np.maximum(np.sqrt(np.clip(1 - (1 - q)**2, 1e-4, 1)), .05)/s.r, 0.); h = h + s.puff*ss(d/9); x = np.clip(d/9, 0, 1); dh = dh + s.puff*6*x*(1 - x)/9
        for k in s.rows: e = s.groove*np.exp(-((d - k)/.55)**2); h = h - e; dh = dh + e*2*(d - k)/.55**2
        return h, dh
    def below(s, pt, X):
        h = np.zeros(len(X)); g = np.zeros((len(X), 3))
        for p in s.under: d, n = p.sdf(pt, X); w = 13.; T = p.th + p.puff*.6; x = np.clip((d + w)/w, 0, 1); h += T*x*x*(3 - 2*x); g += (T*6*x*(1 - x)/w)[:, None]*n
        return h, g
    def surf(s, pt, lift=0.):
        """finished outside of the piece at (phi, t): point, normal"""
        X, N, a, b = frame(pt[:, 0], pt[:, 1]); d, g = s.sdf(pt, X); h, dh = s.prof(np.maximum(d, 0)); hb, gb = s.below(pt, X); return X + N*(h + hb + lift)[:, None], unit(N - dh[:, None]*g - gb), d
    def mesh(s):
        ph = A[:, 0]; lo, hi = s.pt.min(0), s.pt.max(0); i = np.arange(int(np.floor(lo[0]*NU)) - 1, int(np.ceil(hi[0]*NU)) + 2); j = np.arange(max(int(lo[1]*(NV-1)) - 1, 0), min(int(np.ceil(hi[1]*(NV-1))) + 2, NV)); U = np.stack(np.meshgrid(i/NU, j/(NV-1), indexing="ij"), -1).reshape(-1, 2); F = G.quads(len(i), len(j), False); F = np.r_[F[:, [0, 1, 2]], F[:, [0, 2, 3]]]; X = up(U[:, 0] % 1, U[:, 1]); d, _ = s.sdf(U, X)
        lev = [0.] + [s.r*(1 - np.cos(a)) for a in np.radians([12, 26, 42, 58, 74, 90])]
        for k in s.rows: lev += [k - .8, k - .4, k, k + .4, k + .8]
        for L in sorted(set(np.round(lev, 3))): U, d, F = split(U, d, F, L); F = F[d[F].mean(1) > 0] if L == 0 else F
        u, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); U, d = U[u], d[u]; V, N, dd = s.surf(U); e = d <= 1e-6; X, n0, *_ = frame(U[:, 0], U[:, 1]); dd, g = s.sdf(U, X); hb, _ = s.below(U, X); V[e] = (X + n0*(hb - .7)[:, None])[e]; N[e] = -g[e]; s.out = (V, F, N, U, d); return s.out
    def stitches(s, L=2.3, gap=1.0, r=.36, lift=.10):
        """threads that follow the stitched edges"""
        o = []
        for k in s.rows:
            c = np.cross(s.Nn, s.tan)*s.ori; i = np.arange(len(s.pt)); q = s._inv(i, c*k); q[:, 1] = np.clip(q[:, 1], 0, 1)
            for _ in range(3):                                                                      # exactly k mm from the edge, so the thread lies in its groove
                P_, N_, a, b = frame(q[:, 0], q[:, 1]); d, g = s.sdf(q, P_); v = g*np.clip(k - d, -.6, .6)[:, None]; g11, g12, g22 = (a*a).sum(1), (a*b).sum(1), (b*b).sum(1); va, vb = (v*a).sum(1), (v*b).sum(1); D_ = g11*g22 - g12**2; q = q + np.c_[(va*g22 - vb*g12)/D_, (vb*g11 - va*g12)/D_]; q[:, 1] = np.clip(q[:, 1], 0, .9995)
            X = up(q[:, 0] % 1, q[:, 1]); d, _ = s.sdf(q, X); ok = s.fl & (d > k - .12) & (q[:, 1] > .01); V, N, _ = s.surf(q, lift); o += threads(V, N, ok, L, gap, r)
        return o
def split(U, d, F, L):
    """cut triangles along the line d = L"""
    a = d[F] > L + 1e-7; n = a.sum(1); eq = np.abs(d[F] - L) < 1e-7; cut = (n > 0) & (n < 3) & ((~a & ~eq).any(1)); K = F[~cut]; C = F[cut]; a = a[cut]
    if not len(C): return U, d, F
    one = a.sum(1) == 1; odd = np.where(one, a.argmax(1), (~a).argmax(1)); C = np.stack([C[np.arange(len(C)), (odd + k) % 3] for k in range(3)], 1); E = np.r_[C[:, [0, 1]], C[:, [0, 2]]]; Es = np.sort(E, 1); u, inv = np.unique(Es, axis=0, return_inverse=True); inv = inv.ravel(); w = np.clip((L - d[u[:, 0]])/(d[u[:, 1]] - d[u[:, 0]] + 1e-12), 0, 1)[:, None]; U2 = U[u[:, 0]]*(1 - w) + U[u[:, 1]]*w; m = len(U); p, q = m + inv[:len(C)], m + inv[len(C):]; return np.r_[U, U2], np.r_[d, np.full(len(u), L)], np.r_[K, np.c_[C[:, 0], p, q], np.c_[p, C[:, 1], C[:, 2]], np.c_[p, C[:, 2], q]]
def threads(V, N, ok, L=2.3, gap=1.0, r=.36):
    """capsules along a line of surface points"""
    o = []; br = np.where(np.diff(ok.astype(int)) != 0)[0] + 1
    for seg in np.split(np.arange(len(V)), br):
        if not ok[seg[0]] or len(seg) < 12: continue
        x = V[seg]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]; m = int((s[-1] + gap)/(L + gap))
        if m < 1: continue
        st = (L + gap)*s[-1]/max(m*(L + gap) - gap, 1e-6)
        for k in range(m):
            z = np.linspace(k*st, min(k*st + L*st/(L + gap), s[-1]), 9); c = np.stack([np.interp(z, s, x[:, i]) for i in range(3)], 1); n = unit(np.stack([np.interp(z, s, N[seg][:, i]) for i in range(3)], 1)); w = np.linspace(-1, 1, 9); c = c + n*(.30*(1 - w**4) - .22)[:, None]*r/.36; o.append(tube(c, n, r*np.sqrt(np.clip(1 - np.abs(w)**5, .02, 1)), r*.9*np.sqrt(np.clip(1 - np.abs(w)**5, .02, 1)), 8))
    return o
def tube(c, n, a, b, m=16, p=2., cap=True):
    """sweep: centre line c, up direction n, half width a, half height b (per point), superellipse power p -> V, F, N, uv"""
    k = len(c); t = unit(np.gradient(c, axis=0)); w = unit(np.cross(t, n)); n = unit(np.cross(w, t)); q = np.linspace(0, 2*np.pi, m, endpoint=False); cq, sq = np.cos(q), np.sin(q); e = 2/p; x = np.sign(cq)*np.abs(cq)**e; y = np.sign(sq)*np.abs(sq)**e; a, b = np.broadcast_to(a, k), np.broadcast_to(b, k); V = c[:, None] + w[:, None]*(a[:, None]*x)[..., None] + n[:, None]*(b[:, None]*y)[..., None]; nx, ny = np.sign(x)*np.abs(x)**(p - 1)/np.maximum(a, 1e-3)[:, None], np.sign(y)*np.abs(y)**(p - 1)/np.maximum(b, 1e-3)[:, None]; N = unit(w[:, None]*nx[..., None] + n[:, None]*ny[..., None]); i = np.arange(k - 1)[:, None]; j = np.arange(m)[None]; F = np.stack([i*m + j, i*m + (j+1) % m, (i+1)*m + (j+1) % m, (i+1)*m + j], -1).reshape(-1, 4); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; uv = np.stack([np.broadcast_to(s[:, None], (k, m)), np.broadcast_to(a[:, None]*x, (k, m))], -1); V, N, uv = V.reshape(-1, 3), N.reshape(-1, 3), uv.reshape(-1, 2)
    if cap: V = np.r_[V, c[:1], c[-1:]]; N = np.r_[N, -t[:1], t[-1:]]; uv = np.r_[uv, [[0, 0], [s[-1], 0]]]; j = np.arange(0, m, 2); F = np.r_[F, np.c_[np.full(len(j), k*m), (j+2) % m, (j+1) % m, j], np.c_[np.full(len(j), k*m + 1), (k-1)*m + j, (k-1)*m + (j+1) % m, (k-1)*m + (j+2) % m]]
    return V, F[:, ::-1], N, uv
def join(L):
    """several (V, F, N, uv) -> one; triangles are written as quads with a doubled corner"""
    V, F, N, U = [], [], [], []; k = 0
    for v, f, n, u in L: V.append(v); N.append(n); U.append(u); F.append((f if f.shape[1] == 4 else np.c_[f, f[:, 2]]) + k); k += len(v)
    return np.concatenate(V), np.concatenate(F), np.concatenate(N), np.concatenate(U)
def panels():
    """outlines from the sheet (pixels of the 4x crops)"""
    M = lambda f: (f(-1), f(1)[::-1]); R = {}
    low = lambda a, b: np.c_[np.linspace(a, b, 200), np.zeros(200)]
    # quarter: whole side and heel, both sides in one
    qt = lambda s: sd([(655, 440), (800, 370), (930, 318), (1040, 327), (1100, 368), (1160, 411), (1215, 447), (1260, 463), (1350, 445), (1500, 408), (1600, 384)], s, 160); qf = lambda s: sd([(705, 742), (690, 690), (668, 600), (655, 500), (655, 440)], s); a, b = qf(-1), qf(1); R["quarter"] = Panel("quarter", [(low(b[0, 0], a[0, 0]), 0), (a, 0), (qt(-1), 1), (qt(1)[::-1], 1), (b[::-1], 0)], 1.1, rows=(2.2,)); Q = R["quarter"]
    # toe cap with its two long arms
    win = [(551, 486), (560, 507), (572, 528), (584, 560), (590, 590), (582, 625), (562, 647), (535, 657), (508, 656), (482, 643), (455, 625), (425, 613), (380, 608), (320, 604)]; rear = [(868, 742), (845, 712), (795, 655), (738, 592), (700, 540), (683, 498), (673, 458)]; f = lambda s: sgn(sd(win, s, 110)); g = lambda s: sgn(sd(rear, s, 90)); arc = sgn(tp([(150, 300), (176, 226), (215, 172), (265, 143), (325, 132), (385, 143), (437, 172), (478, 226), (506, 300)], 120)); gl, gm = g(-1), g(1); w1, w2 = f(-1), f(1)
    def blend(a, b, n=14): """join two traced lines smoothly"""; return curve(np.r_[a[-n-6:-n:3], b[n:n+6:3]], 30)
    ring = np.r_[w1[:-14], blend(w1, arc), arc[14:-14], blend(arc, w2[::-1]), w2[::-1][14:]]; k = np.minimum(np.arange(len(ring)), np.arange(len(ring))[::-1])[:, None]; from scipy.ndimage import gaussian_filter1d as g1; q_ = np.clip((k - 45)/20., 0, 1); ring = ring*(1 - q_) + g1(ring, 9, axis=0)*q_; R["toecap"] = Panel("toecap", [(low(gm[0, 0], gl[0, 0]), 0), (gl, 1), (np.linspace(gl[-1], w1[0], 20), 0), (ring, 1), (np.linspace(w2[0], gm[-1], 20), 0), (gm[::-1], 1)], 1.25, rows=(2.0, 4.0), under=[Q])
    # lower heel piece
    ct = lambda s: sd([(1266, 702), (1284, 640), (1306, 588), (1338, 535), (1382, 494), (1440, 468), (1520, 438), (1600, 408), (1650, 396)], s, 130); a, b = ct(-1), ct(1); R["counter"] = Panel("counter", [(a, 1), (np.linspace(a[-1], b[-1], 60), 0), (b[::-1], 1), (low(b[0, 0], a[0, 0]), 0)], 1.1, rows=(2.0, 4.0), under=[Q]); C = R["counter"]
    for s, n in ((-1, "bolt_L"), (1, "bolt_R")):
        k = lambda p, sm=True: sd(p, s, 60, sm); up1 = k([(1053, 499), (1150, 480), (1300, 442), (1450, 404), (1550, 378), (1625, 362)]); lo1 = k([(1650, 392), (1560, 425), (1480, 452), (1385, 496), (1290, 531), (1100, 589), (893, 647)]); R[n] = Panel(n, [(k([(780, 530), (1077, 397)], False), 1), (k([(1077, 397), (1053, 499)], False), 1), (up1, 1), (k([(1625, 362), (1650, 392)], False), 0), (lo1, 1), (k([(893, 647), (943, 542)], False), 1), (k([(943, 542), (780, 530)], False), 1)], 1.15, r=.5, rows=(1.9,), under=[Q, C], mat="blue", puff=.3)
    # eyelet piece
    out = [(560, 523), (620, 508), (690, 481), (740, 452), (785, 421), (830, 402), (880, 388), (915, 366), (955, 338), (1010, 318), (1080, 297), (1152, 261)]; e1, e2 = sgn(sd(out, -1, 150)), sgn(sd(out, 1, 150)); fr = sgn(tp([(138, 552), (140, 524), (151, 486), (173, 456), (212, 436), (270, 424), (343, 418), (412, 424), (472, 436), (512, 456), (535, 486), (546, 524), (549, 552)], 140)); j1 = curve(np.r_[e1[14:5:-4], fr[6:14:4]], 24); j2 = curve(np.r_[fr[-13:-5:4], e2[6:15:4]], 24); cl, cm = e1[-1, 0], e2[-1, 0]; inner = np.c_[np.linspace(cl, cm, 400), np.full(400, .997)]; R["eyestay"] = Panel("eyestay", [(e1[14:], 1), (np.array([[cl, .94], [cl, .997]]), 0), (inner, 1), (np.array([[cm, .997], [cm, .94]]), 0), (e2[::-1][:-14], 1), (j2[::-1], 1), (fr[::-1][5:-5], 1), (j1[::-1], 1)], 1.5, r=.6, rows=(2.4,), under=[Q, R["toecap"]], puff=.4)
    # heel cap
    hs = [(1462, 330), (1488, 358), (1515, 377), (1555, 385), (1600, 386)]; h1, h2 = sd(hs, -1, 60), sd(hs, 1, 60); hb = yz([(MID + q, z) for q, z in ((-26, 95.2), (-20, 93.8), (-14, 90.6), (-7, 88), (0, 87.2), (7, 88), (14, 90.6), (20, 93.8), (26, 95.2))], 120); j1 = curve(np.r_[h1[-16:-8:3], hb[16:25:4]], 30); j2 = curve(np.r_[hb[-24:-15:4], h2[::-1][9:17:3]], 30); tl = np.c_[np.linspace(h2[0, 0], h1[0, 0], 300), np.full(300, .997)]; R["heelcap"] = Panel("heelcap", [(h1[:-16], 1), (j1, 1), (hb[25:-24], 1), (j2, 1), (h2[::-1][17:], 1), (tl, 1)], 1.35, r=.6, rows=(2.3,), under=[Q, C, R["bolt_L"], R["bolt_R"]], puff=.5); return R
# ---------------- the sole
arc = lambda ph: np.interp(ph, np.r_[G.PH, 1], np.r_[G.ARC, G.ARC[-1]]); SPN = lambda O: np.stack([np.clip(O[..., 0], 45, 262), 0*O[..., 0] + MID], -1)
zpart = G.pc([(53, 700), (70, 722), (130, 768), (200, 808), (300, 836), (430, 866), (600, 873), (1000, 877), (1500, 870), (1708, 836)])                      # where outsole and foam meet
def wall(ph, z, disp=0.):
    O = G.OUT(ph); X = np.clip(O[..., 0], 0, 300); zb, zt, rb = G.zbot(X), G.ztop(X), G.RB(ph); q = np.clip((z - zb)/rb, 0, 1); w = np.where(z < zb + rb, .25*np.arccos(1 - q)/(np.pi/2), .25 + .75*(z - zb - rb)/(zt - zb - rb)); return G.sole_wall(ph, w, disp)
def toe_tex(s, v, d):
    """fine texture at the toe: small staggered bumps; s along the edge, v across"""
    k = np.floor(v/1.75); x = ((s/2.5 + .5*(k % 2)) % 1 - .5)*2; y = ((v/1.75) % 1 - .5)*2; return d*np.clip(1 - x*x*.95 - y*y*.9, 0, 1)**.7
NS = 2600
def rings(edge, z, n, inv=False):
    """fill from a closed edge (nu, 2) to the spine; z(xy, q) height"""
    q = np.linspace(0, 1, n)[1:]; xy = np.stack([mix(edge, SPN(edge), k) for k in q], 1); return np.concatenate([xy, z(xy, q[None])[..., None]], -1)
def midsole():
    ph = np.linspace(0, 1, NS, endpoint=False); O = G.OUT(ph); X = np.clip(O[:, 0], 0, 300); s = arc(ph); zp, zt, zg = zpart(X) + .02, G.ztop(X), G.zgroove(X); zs = np.clip(G.zstrip(np.maximum(X, 100)), zp + 3, zg - 3); on = ss((X - 103.5)/1.2); R_ = []; a = lambda z, d=0.: R_.append((z, d + 0*z))
    a(zp, -.5); a(zp + .25, -.2)
    for k in np.linspace(0, 1, 12): a(mix(zp + .5, zs - 2.0, k))
    for dz, d in ((-1.8, 0), (-1.66, -.3), (-1.6, -1.9), (-.6, -1.9), (.6, -1.9), (1.6, -1.9), (1.66, -.3), (1.8, 0)): a(zs + dz, d*on)
    for k in np.linspace(0, 1, 10): a(mix(zs + 2.1, zg - 1.1, k))
    dash = ss((np.abs((s % 7.6) - 3.8) - 1.7)/-.35); g = -.55 - .75*dash
    for dz, f in ((-.75, 0), (-.5, .25), (-.28, .9), (0, 1), (.28, .9), (.5, .25), (.75, 0)): a(zg + dz, g*f - .25*ss((dz + .75)/1.5))
    for k in np.linspace(0, 1, 8)[1:]: a(mix(zg + .75, zt - 1.3, k), -.25)
    for q in np.radians([20, 40, 60, 80, 90]): a(zt - 1.3*(1 - np.sin(q)), -.25 - 1.3*(1 - np.cos(q)))
    W = np.stack([wall(ph, z, d) for z, d in R_], 1); n = G.NRM(ph); n = unit(n); T = W[:, -1]; ins = []
    for e, dz in ((.8, 0), (1.5, -.3), (1.9, -1.2), (2.2, -3.5), (2.6, -6.2)): ins.append(np.c_[T[:, :2] - n*e, T[:, 2] + dz])
    I = np.stack(ins, 1); B = rings(I[:, -1, :2], lambda p, q: G.ztop(np.clip(p[..., 0], 2, 298)) - 6.2, 40); D = rings(W[:, 0, :2], lambda p, q: zpart(np.clip(p[..., 0], 0, 300)) + .02 + 1.2*ss((q - .03)/.06), 60)[:, ::-1]; P = np.concatenate([D, W, I, B], 1); return grid_part(P)
def grid_part(P, mat="blue_foam", **k): N = G.normals(P); V = P.reshape(-1, 3); nu, nv = P.shape[:2]; return dict(V=V, F=G.quads(nu, nv), N=N.reshape(-1, 3), mat=mat, **k)
def outsole():
    from shoe_tread import tread; ph = np.linspace(0, 1, NS, endpoint=False); O = G.OUT(ph); X = np.clip(O[:, 0], 0, 300); s = arc(ph); zp, zb, rb = zpart(X), G.zbot(X), G.RB(ph); W = []; am = np.arccos(1 - np.minimum(1, .97*(zp - zb)/rb)); hm = rb*(1 - np.cos(am));
    for k in np.r_[np.linspace(0, 1, 76), np.linspace(1, 2, 38)[1:]]:                                    # even steps round the edge, then up the wall
        z = zb + rb*(1 - np.cos(am*min(k, 1))) + (zp - zb - hm)*max(k - 1, 0); h = z - zb; toe = ss((86 - X)/10)*ss((zp - z)/1.2)*ss(h/1.5); d = toe_tex(s, h + .6, .62)*toe - .25*toe; kk = (X - 74.5)/10.5; near = np.abs(kk - np.round(kk))*10.5; sp = ss((1.0 - near)/.35)*ss((5.6 - h)/.5)*((kk > -.3) & (kk < 18.4)); d = d - 2.4*sp - .45*ss((z - zp + .55)/.5); p_ = wall(ph, z); td = 1.9*np.clip(1.4 - tread(p_[:, 0], p_[:, 1]), -.1, 2)*(1 - ss((h/rb - .3)/.65)); ca = np.clip(1 - h/rb, 0, 1); sa = np.sqrt(1 - ca**2); d = d*ss(h/.8) - td*sa; W.append(wall(ph, z, d) + np.c_[0*h, 0*h, td*ca])
    W = np.stack(W, 1); m = 210; q = np.linspace(0, 1, m)**1.12; e = W[:, 0, :2]; e0 = wall(ph, zb)[:, :2]; xy = np.stack([mix(e0, SPN(e0), k) + (e - e0)*(1 - ss(k/.05)) for k in q[1:]], 1); z = G.zbot(np.clip(xy[..., 0], 0, 300)) + 1.9*np.clip(1.4 - tread(xy[..., 0], xy[..., 1]), -.1, 2); B = np.concatenate([xy, z[..., None]], -1)[:, ::-1]; U = rings(W[:, -1, :2], lambda p, q: zpart(np.clip(p[..., 0], 0, 300)) - .02 + 1.2*ss((q - .03)/.06), 60); return grid_part(np.concatenate([B, W, U], 1), "blue_rubber")
def strip():
    a, b = phi0(104.2); ph = np.linspace(a, b, 1400); O = G.OUT(ph); n = unit(G.NRM(ph)); X = O[:, 0]; z = G.zstrip(X); c = wall(ph, z, -1.1); k = np.minimum(np.arange(1400), np.arange(1400)[::-1]); e = np.sqrt(np.clip(1 - (1 - np.clip(k/6, 0, 1))**2, .02, 1)); V, F, N, uv = tube(c, np.c_[n, 0*X], 1.3*e, .95*np.ones(1400), 24, 5.); return dict(V=V, F=F, N=N, uv=uv, mat="glow")
phi0 = lambda X: (float(G.phi_at(X, True)), float(G.phi_at(X, False)))
def insole():
    ph = np.linspace(0, 1, 900, endpoint=False); P = up(ph, 0*ph + .07); N = np.c_[unit(G.NRM(ph)), 0*ph]; E = P - N*3.3; e = E[:, :2]; zt = lambda p: G.ztop(np.clip(p[..., 0], 2, 298)); c = lambda p, q: zt(p) - 1.2 + 2.8*(1 - ss(q/.22)) + 1.2*ss((p[..., 0] - 120)/40)*ss((215 - p[..., 0])/40)*ss((p[..., 1] - 5)/25); R_ = [np.c_[e*1., zt(e) - 5.8], np.c_[e + N[:, :2]*.25, zt(e) - 5.4], np.c_[e + N[:, :2]*.25, zt(e) + .9], np.c_[e, zt(e) + 1.5]]; T = rings(e, c, 70); T = T; B = rings(e - N[:, :2]*.4, lambda p, q: zt(p) - 5.9, 30)[:, ::-1]; G_ = np.concatenate([B, np.stack(R_, 1), T], 1); d = grid_part(G_, "insole"); d["uv"] = d["V"][:, :2]; return d
# ---------------- upper: fabric body with padded collar
def body():
    nu, nv = 1400, 150; A_, B_, P = G.grid(nu, nv); N = G.normals(P); g = G.edge_t(A_[:, 0]); L = G.lining(P, N, g, 22); Q = np.concatenate([P, L], 1); NN = G.normals(Q); NN[:, :nv-1] = N[:, :nv-1]; X = Q[..., 0]; n = unit(G.NRM(A_[:, 0])); V = Q.reshape(-1, 3)
    xs = np.arange(0, 131, .5); ys = np.arange(-62, 63, .5); tr = cKDTree(P.reshape(-1, 3)[:, :2]); gx, gy = np.meshgrid(xs, ys, indexing="ij"); d, i = tr.query(np.c_[gx.ravel(), gy.ravel()], 4); w = 1/(d + .1); Z = gaussian_filter(((P.reshape(-1, 3)[i, 2]*w).sum(1)/w.sum(1)).reshape(gx.shape), 2); ds = np.sqrt(.25 + np.diff(Z, axis=1, prepend=Z[:, :1])**2); cs = np.cumsum(ds, 1); cs -= cs[:, len(ys)//2:len(ys)//2+1]                   # cloth length across the toe
    c = np.stack([np.clip(V[:, 0]/.5, 0, len(xs)-1), np.clip((V[:, 1] + 62)/.5, 0, len(ys)-1)]); toe = np.c_[V[:, 0], map_coordinates(cs, c, order=1)]; l = np.cumsum(np.linalg.norm(np.diff(Q, axis=1, prepend=Q[:, :1]), axis=2), 1); sd_ = np.c_[np.broadcast_to(arc(A_[:, :1]), l.shape).ravel(), l.ravel()]; uv = np.where((V[:, :1] < 128), toe, sd_); F = G.quads(nu, Q.shape[1]); j = np.broadcast_to(np.arange(Q.shape[1] - 1)[None], (nu, Q.shape[1] - 1)).ravel(); xf = np.broadcast_to(KX(A_[:, 0])[:, None], (nu, Q.shape[1] - 1)).ravel(); mi = np.where(j < nv - 2, 0, np.where(xf < 190, 1, 2)); return dict(V=V, F=F, N=NN.reshape(-1, 3), uv=uv, mat=["mesh", "leather_plain", "lining"], mi=mi)
KX = lambda ph: G.KS(ph)[..., 0]
# ---------------- tongue
def tongue():
    nu, nv = 181, 260; u = np.linspace(-1, 1, nu); v = np.linspace(0, 1, nv); uu, vv = np.meshgrid(u, v, indexing="ij"); T, n = G.tongue(uu, vv); nn = G.normals(T, False); nn *= np.sign((nn*n).sum(-1).mean()); th = (3.2 + 4.6*ss((vv - .45)/.4)); ex = np.minimum((1 - np.abs(uu))*30, (1 - vv)*95); pr = np.sqrt(np.clip(1 - (1 - np.clip(ex/(th*.55), 0, 1))**2, 0, 1)); M = T - nn*(th/2)[..., None]; gr = .55*np.exp(-((ex - 4.6)/.5)**2); A_ = M + nn*(th/2*pr - gr)[..., None]; B = M - nn*(th/2*pr)[..., None]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G.TC(v), axis=0), axis=1))]; uv = np.stack([np.broadcast_to(l, uu.shape), uu*G.HW(vv)*1.12], -1); nA, nB = G.normals(A_, False), G.normals(B, False); nA *= np.sign((nA*nn).sum(-1).mean()); nB *= -np.sign((nB*nn).sum(-1).mean()); F = G.quads(nu, nv, False); f = G.normals(A_, False); flip = (f*nn).sum(-1).mean() < 0; F1 = F[:, ::-1] if flip else F; F2 = F if flip else F[:, ::-1]; k = nu*nv; c = ex.reshape(-1)[F].mean(1); mi = np.r_[np.where(c < 4.6, 1, 0), np.full(len(F), 1)]
    return dict(V=np.r_[A_.reshape(-1, 3), B.reshape(-1, 3)], F=np.r_[F1, F2 + k], N=np.r_[nA.reshape(-1, 3), nB.reshape(-1, 3)], uv=np.r_[uv.reshape(-1, 2), uv.reshape(-1, 2)], mat=["mesh", "lining"], mi=mi)
def on_tongue(Y, v, lift=0.):
    """point of the tongue's outside at Y (mm from the sheet's zero) and v"""
    g = np.linspace(-1, 1, 801); Y = np.atleast_1d(Y).astype(float); v = np.broadcast_to(v, Y.shape); a = np.sin(np.abs(g)*1.2)/np.sin(1.2)*np.sign(g); u = np.array([np.interp(y, MID + a*G.HW(w), g) for y, w in zip(Y, v)]); P, n = G.tongue(u, v); e = 1e-3; pu = G.tongue(u + e, v)[0] - G.tongue(u - e, v)[0]; pv = G.tongue(u, v + e)[0] - G.tongue(u, v - e)[0]; m = unit(np.cross(pu, pv)); m *= np.sign((m*n).sum(-1))[..., None]; return P + m*lift, m
def v_at(X): g = np.linspace(0, 1, 2001); return np.interp(X, np.maximum.accumulate(G.TC(g)[:, 0]), g)
def label():
    w0, w1 = (243 - 355)*.1845, (453 - 355)*.1845; nu, nv = 121, 161; y = np.linspace(w0, w1, nu); v = np.linspace(.685, .965, nv); yy, vv = np.meshgrid(y, v, indexing="ij"); P, n = on_tongue(yy.ravel(), vv.ravel()); P, n = P.reshape(nu, nv, 3), n.reshape(nu, nv, 3); d = np.minimum.reduce([yy - w0, w1 - yy, (vv - v[0])*95, (v[-1] - vv)*95]); h = .75*np.sqrt(np.clip(1 - (1 - np.clip(d/.7, 0, 1))**2, 0, 1)) - .12*np.exp(-((d - 1.9)/.35)**2); h = np.where(d <= 1e-6, -.6, h); Q = P + n*h[..., None]; N = G.normals(Q, False); s = np.sign((N*n).sum(-1).mean()); return dict(V=Q.reshape(-1, 3), F=G.quads(nu, nv, False, s < 0), N=(N*s).reshape(-1, 3), mat="label")
# ---------------- laces: points from the top view (pixels), then lifted onto eyelet piece and tongue
def laces(R):
    E = R["eyestay"]; eye = lambda p: sgn(find(np.array(top(*np.array(p, float).reshape(-1, 2).T)).T, [0, 1], 0, "top"))
    def es(p, lift): V, N, _ = E.surf(eye(p), lift); return V[0], N[0]
    def tg(p, lift): X, Y = top(*p); q, m = on_tongue([Y], v_at(X), lift); return q[0], m[0]
    def un(p, dz): X, N, *_ = frame(*eye(p).T); return X[0] - N[0]*dz, N[0]
    L = []; holes = []; HB, HW_ = 1.3, 3.25; lift = HB + .2
    def lace(c, w):
        P = np.array([a for a, _ in c]); M = np.array([b for _, b in c]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**.8)]; from scipy.interpolate import CubicSpline as CS, PchipInterpolator as PI; q = np.linspace(0, s[-1], 170); L.append(tube(CS(s, P)(q), unit(PI(s, M)(q)), PI(s, np.array(w)*HW_)(q), HB*PI(s, 1 + .45*(1 - np.array(w)))(q), 28, 2.7))
    hl = [(172, 535), (174, 625), (175, 711), (173, 799), (164, 890), (147, 995)]; hr = [(505, 535), (507, 624), (511, 711), (515, 799), (526, 890), (543, 992)]; mir = lambda p: (688 - p[0], p[1])
    for h in [(x - 4.5, y) for x, y in hl] + [(x + 4.5, y) for x, y in hr]: V, N = es(h, .06); holes.append((V, N))
    # first bar
    lace([es((172, 535), -2.2), es((178, 534), .9), es((196, 530), lift), es((226, 526), lift + .1), tg((290, 522), 3.0), tg((344, 521), 3.1), tg((398, 522), 3.0), es((458, 526), lift + .1), es((486, 530), lift), es((500, 534), .9), es((505, 535), -2.2)], [.6, .75, 1, 1, 1, 1, 1, 1, 1, .75, .6])
    for top_, side_ in ((1, 0), (0, 1)):
        m = (lambda p: p) if not side_ else mir; hi = 4.3 if top_ else 1.7
        lace([un(m((196, 546)), 4.6), un(m((224, 552)), 4.2), tg(m((262, 560)), 1.5), tg(m((344, 577)), hi), tg(m((420, 596)), 1.5), un(m((462, 607)), 4.2), un(m((492, 615)), 4.6)], [1, 1, 1, 1, 1, 1, 1])
        for i, y in ((1, 625), (2, 711), (3, 799)):
            h = (hl if not side_ else hr)[i]; k = -1 if side_ else 1; f = lambda dx, dy: (h[0] + k*dx, y + dy); g = lambda x, dy: m((x, y + dy)); lace([es(h, -2.2), es(f(6, -1), .9), es(f(24, -5), lift + .5), es(f(52, -7), lift + .3), tg(g(284, 4), 2.3), tg(g(344, 22), hi), tg(g(408, 42), 1.9), un(g(456, 57), 4.0), un(g(492, 68), 4.6)], [.6, .75, 1, 1, 1, 1, 1, 1, 1])
        h, e = (hl if not side_ else hr)[4], (hr if not side_ else hl)[5]; k = -1 if side_ else 1; lace([es(h, -2.2), es((h[0] + k*6, 888), .9), es((h[0] + k*24, 882), lift), es((h[0] + k*50, 877), lift + .1), tg(m((278, 878)), 2.5), tg(m((344, 893)), hi), tg(m((404, 914)), 2.5), es(m((474, 938)), lift + .15), es((e[0] - k*34, 962), lift), es((e[0] - k*7, 986), .9), es(e, -2.2)], [.6, .75, 1, 1, 1, 1, 1, 1, 1, .75, .6])
    V, F, N, uv = join(L); K = []
    c = [tg((344, y), z) for y, z in ((766, .2), (770, 2.2), (780, 5.4), (800, 6.5), (816, 6.6), (832, 6.5), (852, 5.2), (862, 2.3), (866, .2))]; from scipy.interpolate import CubicSpline as CS; P = np.array([a for a, _ in c]); M = np.array([b for _, b in c]); q = np.linspace(0, 8, 90); K = tube(CS(range(9), P)(q), unit(CS(range(9), M)(q)), 5.9, .62, 40, 7.)
    H = []; rim = []
    for v, n in holes:
        t1 = unit(np.cross(n, [0, 1, 0])); t2 = np.cross(n, t1); a = np.linspace(0, 2*np.pi, 28, endpoint=False); ring = v + 1.75*(np.cos(a)[:, None]*t1 + np.sin(a)[:, None]*t2); k = np.arange(0, 28, 2); f = np.c_[np.full(14, 28), k, k + 1, (k + 2) % 28]; H.append((np.r_[ring, v[None]], f, np.tile(n, (29, 1)), np.zeros((29, 2)))); b = np.linspace(0, 2*np.pi, 41); cc = v + 2.0*(np.cos(b)[:, None]*t1 + np.sin(b)[:, None]*t2); rim.append(tube(cc, np.tile(n, (41, 1)), .42, .3, 10, 2., False))
    d = lambda x, mat: dict(V=x[0], F=x[1], N=x[2], uv=x[3], mat=mat); return d((V, F, N, uv), "lace"), d(K, "leather_plain"), d(join(H), "dark"), d(join(rim), "leather_plain")
def piping():
    """thin seam between the mesh panel and the padded collar"""
    L = []; x = KX(G.PH)
    for s in (-1, 1):
        k = (G.PH < .5) if s < 0 else (G.PH > .5); p = G.PH[k & (x > 183) & (x < 268)]; p = np.linspace(p[0], p[-1], 500); P, N, *_ = frame(p, 0*p + .975); L.append(tube(P + N*.25, N, 1.05, .95, 14))
    x = join(L); return dict(V=x[0], F=x[1], N=x[2], uv=x[3], mat="lining", part="upper")
def build():
    O = {}; R = panels(); th_w, th_b = [], []
    for n, p in R.items(): V, F, N, U, d = p.mesh(); O[n] = dict(V=V, F=F, N=N, mat=p.mat, attrs=dict(edge=np.maximum(d, 0)), part="upper"); (th_b if p.mat == "blue" else th_w).extend(p.stitches())
    for s, b in ((-1, "bolt_L"), (1, "bolt_R")):                                                                             # the single seam that crosses the bolt's tail
        q = sd([(1262, 466), (1283, 484), (1284, 510), (1272, 548), (1243, 612), (1216, 676), (1212, 690)], s, 700); X = up(q[:, 0], q[:, 1]); B = R[b]; d, _ = B.sdf(q, X); V, N, _ = R["quarter"].surf(q, .1); V2, N2, _ = B.surf(q, .1); on = d > .2; V[on], N[on] = V2[on], N2[on]; th_w.extend(threads(V, N, np.ones(len(q), bool)))
    d = lambda x, mat: dict(V=x[0], F=x[1], N=x[2], uv=x[3], mat=mat, part="upper"); O["stitches_white"] = d(join(th_w), "thread"); O["stitches_blue"] = d(join(th_b), "thread_blue"); O["body"] = dict(body(), part="upper"); O["collar_piping"] = piping(); O["tongue"] = dict(tongue(), part="tongue"); O["tongue_label"] = dict(label(), part="tongue"); a, k, h, r_ = laces(R); O["laces"] = dict(a, part="laces"); O["lace_keeper"] = dict(k, part="tongue"); O["eyelet_holes"] = dict(h, part="upper"); O["eyelet_rims"] = dict(r_, part="upper"); O["insole"] = dict(insole(), part="insole"); O["midsole"] = dict(midsole(), part="midsole"); O["light_strip"] = dict(strip(), part="strip"); O["outsole"] = dict(outsole(), part="outsole"); return O
