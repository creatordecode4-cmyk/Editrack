"""Shape of the sneaker, numpy only. Millimetres, axes as in shoe_trace.py. Everything runs around the shoe with phi: 0 = toe tip, .5 = heel, 0-.5 is the side with -Y (side view).
upper(phi, t): t 0 at the sole .. 1 at the opening. sole_wall(phi, w): w 0 at the bottom .. 1 at the top rim."""
import numpy as np, cv2
from scipy.interpolate import CubicSpline, PchipInterpolator, interp1d; from scipy.ndimage import gaussian_filter1d as gf, gaussian_filter as gf3
from shoe_trace import side, top
TR = np.load("frames/shoe/trace.npz"); ss = lambda x: (lambda t: t*t*(3 - 2*t))(np.clip(x, 0, 1)); mix = lambda a, b, t: a + (b - a)*t
# ---- outline of the sole from the top view: closed curve, even steps
NO = 4000; R = TR["top_rows"]; x1, l = top(R[:, 1], R[:, 0])[0], top(R[:, 1], R[:, 0])[1]; r = top(R[:, 2], R[:, 0])[1]; k = (x1 > 6) & (x1 < 294)
P = np.r_[np.c_[x1, l][k], [[298.6, l[-1]*.5 + r[-1]*.5 - 7], [300, (l[-1] + r[-1])/2], [298.6, l[-1]*.5 + r[-1]*.5 + 7]], np.c_[x1, r][k][::-1], [[1.6, (l[0] + r[0])/2 + 9], [0, (l[0] + r[0])/2], [1.6, (l[0] + r[0])/2 - 9]]]
def even(P, n, s=0.):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[P, P[:1]], axis=0), axis=1))]; q = np.linspace(0, d[-1], n, endpoint=False); Q = np.c_[[np.interp(q, d, np.r_[P[:, i], P[:1, i]]) for i in range(P.shape[1])]].T; return gf(Q, s*n/d[-1], axis=0, mode="wrap") if s else Q
Q = even(P, NO, 5.5); Q[:, 0] = (Q[:, 0] - Q[:, 0].min())/np.ptp(Q[:, 0])*300; Q = np.roll(Q, -Q[:, 0].argmin(), 0); h = Q[:, 0].argmax(); PH = np.r_[np.linspace(0, .5, h, endpoint=False), np.linspace(.5, 1, NO - h, endpoint=False)]
def per(y, s=0.): y = gf(y, s, axis=0, mode="wrap") if s else y; return CubicSpline(np.r_[PH, 1.], np.r_[y, y[:1]], bc_type="periodic")
OUT = per(Q); d_ = np.gradient(np.r_[Q[-3:], Q, Q[:3]], axis=0)[3:-3]; n_ = np.c_[-d_[:, 1], d_[:, 0]]; n_ /= np.linalg.norm(n_, axis=1)[:, None]; n_ *= np.sign((n_*(Q - Q.mean(0))).sum(1).mean()); NRM = per(n_, 12)
ARC = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
def phi_at(X, lat=True):
    """phi where the outline passes X on the -Y side (lat) or the +Y side"""
    i = np.arange(0, h) if lat else np.arange(NO - 1, h, -1); return np.interp(X, Q[i, 0], PH[i])
# ---- heights along the shoe (X), from the side view
pc = lambda pts: (lambda x, z: PchipInterpolator(x, z, extrapolate=True))(*side(*np.array(pts, float).T)); cs = lambda pts: (lambda x, z: CubicSpline(x, z, bc_type="natural"))(*side(*np.array(pts, float).T))
ZT = cs([(60, 634), (80, 641), (150, 669), (240, 698), (330, 718), (420, 729), (510, 737), (600, 741), (690, 741), (780, 736), (870, 726), (1050, 703), (1230, 681), (1410, 667), (1590, 648), (1700, 630)])        # top rim of the sole
ztop = lambda X: ZT(np.clip(X, 2, 298)); zbot = cs([(53, 806), (150, 834), (250, 862), (350, 882), (450, 895), (600, 905), (760, 909), (1000, 910), (1200, 909), (1400, 904), (1560, 893), (1708, 874)])
zstrip = cs([(600, 832), (700, 829), (850, 818), (1000, 804), (1200, 790), (1400, 778), (1560, 767), (1708, 752)]); zgroove = lambda X: ztop(X) - np.interp(X, [0, 60, 120, 230, 300], [7.5, 5.4, 5.4, 6.6, 8.6])
# ---- sole side wall
RB = per(np.interp(Q[:, 0], [0, 14, 45, 90, 250, 285, 300], [19, 17, 9, 5.5, 5.5, 8, 9.5]), 40)                                                          # radius of the bottom edge
INT = per(np.interp(Q[:, 0], [0, 12, 40, 90, 270, 300], [5.2, 4.4, 2.6, 1.6, 1.6, 2.2]), 40)                                                                     # the top rim lies this far inside the outline
def sole_wall(ph, w, disp=0.):
    """w: 0 bottom edge .. .25 end of the round edge .. 1 top rim"""
    O, n = OUT(ph), NRM(ph); n = n/np.linalg.norm(n, axis=-1, keepdims=True); rb, it = RB(ph), INT(ph); a = np.clip(w/.25, 0, 1)*np.pi/2; e = rb*(1 - np.sin(a)); X = O[..., 0] - n[..., 0]*e; zb = zbot(np.clip(X, 0, 300)); zt = ztop(O[..., 0]); z0 = zb + rb*(1 - np.cos(a)); v = np.clip((w - .25)/.75, 0, 1); z = z0 + (zt - zb - rb)*v; e = e + it*v**3.2; xy = O - n*(e - disp)[..., None]; return np.dstack([xy, z]) if xy.ndim == 3 else np.c_[xy, z]
# ---- upper: one Bezier curve from the sole to the opening for every phi
INB = per(np.interp(Q[:, 0], [0, 15, 60, 150, 270, 300], [7.4, 7.2, 6.3, 5.6, 5.3, 5.3]), 40)
#       X on the outline, opening (X, Y from the middle, Z), up / out at the sole, out / down at the opening, thickness of the edge
K = np.array([(0, 81, 0, 80.5, 20.01, 0.8607, 48.51, 11.09, 2.6),
              (10, 81.6, -10, 80.8, 14.62, 0.8539, 41.16, 11.45, 2.6),
              (32, 85, -18, 82.5, 11.38, 0.7357, 24.92, 12.02, 2.6),
              (62, 95, -22, 87, 5.586, -0.02646, 16.15, 11.55, 2.6),
              (94, 120, -24, 99.8, 10.96, 0.1486, 17.1, 10.97, 2.6),
              (128, 147, -26, 114, 19.24, 1.157, 17.25, 13.24, 2.8),
              (160, 168, -29, 128, 32.34, 1.858, 18.03, 13.88, 3),
              (184, 187, -33, 126, 38.39, 2.37, 22.77, 12.56, 3.4),
              (206, 207, -36, 112, 34.37, 2.567, 23.65, 11.58, 6.5),
              (232, 236, -37, 97.8, 27.97, 2.423, 17.12, 11.38, 12),
              (252, 255.5, -35.5, 104, 34, 2.6, 11, 18, 17),
              (270, 268.5, -31, 117, 38, 2.6, 13, 23, 18),
              (286, 277.5, -21.5, 123.8, 38, 2.5, 13.5, 25, 16.5),
              (297, 281.6, -11, 127.2, 34, 2, 12, 26, 12.5),
              (300, 282.8, 0, 128.1, 32, 1.7, 11.2, 26.4, 10.5)]); MID = -2.
lat, med = phi_at(K[:, 0], True), phi_at(K[:, 0], False); lat[0], lat[-1], med[0], med[-1] = 0, .5, 1, .5; kp = np.r_[lat, med[-2:0:-1], 1.]
def spl(K): kv = np.r_[K[:, 1:], K[-2:0:-1, 1:]*[1, -1, 1, 1, 1, 1, 1, 1], K[:1, 1:]]; kv[:, 1] += MID; return per(CubicSpline(kp, kv, bc_type="periodic")(PH), 45)
KS = spl(K)
def upper(ph, t):
    """-> points; ph, t broadcast together"""
    O, n, k = OUT(ph), NRM(ph), KS(ph); n = n/np.linalg.norm(n, axis=-1, keepdims=True); B = np.concatenate([O - n*INB(ph)[..., None], (ztop(O[..., 0]) - 3.)[..., None]], -1); n3 = np.concatenate([n, 0*n[..., :1]], -1); up = np.array([0, 0, 1.]); T = k[..., 0:3]; c = T[..., :2] - B[..., :2]; L = np.linalg.norm(c, axis=-1, keepdims=True); dirn = -c/np.maximum(L, 1e-6); w = ss((L - 8)/22.); dn = dirn*w + n*(1 - w); dn /= np.linalg.norm(dn, axis=-1, keepdims=True)
    P1 = B + n3*k[..., 4:5] + up*(k[..., 3:4] + 3); P2 = T + np.concatenate([dn*k[..., 5:6], -k[..., 6:7]], -1); t = np.asarray(t)[..., None]; return B*(1-t)**3 + 3*P1*t*(1-t)**2 + 3*P2*t*t*(1-t) + T*t**3
edge_t = lambda ph: KS(ph)[..., 7]
def normals(P, wrap=True):
    """outward normals of a grid (phi, t, 3)"""
    a = np.roll(P, -1, 0) - np.roll(P, 1, 0) if wrap else np.gradient(P, axis=0); b = np.gradient(P, axis=1); n = np.cross(a, b); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n
def grid(nu, nv, f=upper, t=None): ph = np.linspace(0, 1, nu, endpoint=False); t = np.linspace(0, 1, nv) if t is None else t; A, B = np.meshgrid(ph, t, indexing="ij"); return A, B, f(A, B)
def quads(nu, nv, wrap=True, flip=False):
    i = np.arange(nu if wrap else nu - 1)[:, None]; j = np.arange(nv - 1)[None]; a = (i*nv + j); b = ((i + 1) % nu)*nv + j; F = np.stack([a, b, b + 1, a + 1], -1).reshape(-1, 4); return F[:, ::-1] if flip else F
def lining(P, N, g, nr=14):
    """outer grid -> rolled edge and inside surface, as more rows of the same grid (starting at the last row of P)"""
    T, n = P[:, -1], N[:, -1].copy(); tg = P[:, -1] - P[:, -2]; tg /= np.linalg.norm(tg, axis=1)[:, None]; a = np.linspace(0, np.pi, nr)[1:]; r = (g/2)[:, None]; C = T - n*r; lift = np.interp(T[:, 0], [180, 195, 207, 218, 233, 250, 262, 275], [0, 2.5, 5.5, 7.4, 8.3, 6.5, 3.6, 1.3])[:, None]*np.array([0, 0, 1.]); roll = np.stack([C + n*r*np.cos(q) + (tg*r*1.25 + lift)*np.sin(q)**.8 for q in a], 1); t = np.linspace(1, 0, P.shape[1])[1:]; gg = 2.6 + (g[:, None] - 2.6)*ss((t - .25)/.75)[None]; inn = (P - 0)[:, ::-1][:, 1:] - N[:, ::-1][:, 1:]*gg[..., None]; L = np.concatenate([roll, inn], 1); a = np.r_[np.linspace(0, 1, nr)[1:], np.ones(inn.shape[1])]; a = (ss(a)*.97)[None, :, None]; s = ss((P[:, :1, 0] - 205)/40)[..., None]; return L*(1 - a*s) + gf3(L, [len(P)*.022, 0, 0], mode=["wrap", "nearest", "nearest"])*a*s
# ---- tongue: centre line in the side view, half width, how far the sides bend down, thickness
tc = np.array([side(*p) for p in [(480, 478), (560, 440), (700, 362), (830, 284), (930, 202), (1020, 127), (1080, 80), (1118, 63), (1146, 82), (1158, 112)]]); td = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tc, axis=0), axis=1))]; td /= td[-1]; TC = CubicSpline(td, tc)
HW = CubicSpline([0, .3, .55, .75, .9, 1], [19, 24, 27.5, 32.5, 35.5, 35.5]); DEP = CubicSpline([0, .3, .55, .75, .9, 1], [4, 7, 14, 28, 39, 42.])
def tongue(u, v):
    """u -1..1 across, v 0..1 from the toe end to the top -> top surface, unit normal of the centre line"""
    v = v*(1 - .13*(1 - np.sqrt(np.clip(1 - np.clip((np.abs(u) - .55)/.45, 0, 1)**2, 0, 1)))*ss((v - .6)/.4)); c, d = TC(v), TC(v, 1); d = d/np.linalg.norm(d, axis=-1, keepdims=True); q = np.abs(u)**2.2*DEP(v); a = np.sin(np.clip(np.abs(u), 0, 1)*1.2)/np.sin(1.2); n = np.stack([-d[..., 1], d[..., 0]], -1); back = ss((v - .6)/.4)*np.abs(u)**2*13; xz = c + q[..., None]*np.array([.12, -.99]) + np.stack([back, 0*back], -1); return np.stack([xz[..., 0], MID + np.sign(u)*a*HW(v), xz[..., 1]], -1), np.stack([n[..., 0], 0*u, n[..., 1]], -1)
