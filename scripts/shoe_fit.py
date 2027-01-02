"""The same seams are visible from the side (X, Z) and from the top (X, Y): together they give 3D points the upper has to pass through. Fits the table K of shoe_geo.py to them and prints it."""
import numpy as np, sys; from scipy.optimize import least_squares; from scipy.spatial import cKDTree; from scipy.interpolate import interp1d
import shoe_geo as G; from shoe_trace import side, top
T = []
def seam(s, l, r):                                          # side view pixels (by x), top view pixels left and right (by y)
    x, z = side(*np.array(s, float).T); f = interp1d(x, z, fill_value="extrapolate")
    for p in (l, r): X, Y = top(*np.array(p, float).T); T.extend(np.c_[X, Y, f(X)])
seam([(150, 568), (211, 592), (313, 603), (400, 610), (450, 625), (490, 653), (545, 655), (585, 622)], [(240, 150), (190, 200), (165, 250), (150, 300), (135, 360), (115, 430), (100, 490), (92, 540)], [(415, 150), (478, 200), (503, 265), (530, 350), (560, 430), (590, 490), (603, 540)])      # mesh window of the toe
seam([(470, 533), (500, 537), (560, 523), (690, 481), (785, 421), (880, 388), (955, 338), (1080, 297), (1152, 261)], [(175, 456), (150, 490), (137, 560), (130, 640), (137, 720), (135, 800), (125, 900), (113, 1000), (122, 1110)], [(512, 456), (537, 490), (550, 560), (555, 640), (555, 760), (570, 900), (587, 1000), (568, 1110)])  # eyelet piece
seam([(700, 540), (787, 531), (900, 531)], [(108, 768)], [(583, 768)]); T = np.array(T)
C = np.array([side(*p) for p in [(97, 600), (115, 575), (140, 556), (180, 541), (250, 521), (350, 497), (440, 477)]])
p, t = np.meshgrid(np.linspace(0, 1, 420, endpoint=False), np.linspace(.03, .97, 46), indexing="ij"); tt = np.linspace(.02, 1, 200); c0 = [4, 5, 6, 7]; R = range(0, 10); K0 = G.K.copy(); sc = np.array([14, 2.5, 14, 8.])
def put(x): K = K0.copy(); K[np.ix_(R, c0)] += x.reshape(-1, 4)*sc; return K
def res(x):
    G.KS = G.spl(put(x)); P = G.upper(p, t); N = G.normals(P).reshape(-1, 3); P = P.reshape(-1, 3); d, i = cKDTree(P).query(T); r = ((T - P[i])*N[i]).sum(1); L = G.upper(np.zeros(200), tt)[:, [0, 2]]; e, _ = cKDTree(L).query(C); dx = np.diff(x.reshape(-1, 4), axis=0).ravel(); return np.r_[r, e*1.5, x*.9, dx*1.5]
r0 = res(np.zeros(40)); s = least_squares(res, np.zeros(40), diff_step=1e-2, max_nfev=12, bounds=(-1.6, 1.6)); r = s.fun; n = len(T); print("seams to surface, mm: before rms %.2f max %.2f, after rms %.2f max %.2f; toe line %.2f" % (np.sqrt((r0[:n]**2).mean()), abs(r0[:n]).max(), np.sqrt((r[:n]**2).mean()), abs(r[:n]).max(), r[n:n+7].max()/1.5)); print(np.round(r[:n], 1))
for k in put(s.x): print("              (" + ", ".join("%.4g" % v for v in k) + "),")
