"""Height of the outsole's tread, drawn in pixels of the 4x sole view (sole.png) and looked up in mm. Positive = sticks out downwards.
The sheet draws the sole with the same left and right as the top view, so as the sole of the other foot. Here it is turned to fit this shoe: image right = +Y."""
import numpy as np, cv2; from scipy.ndimage import map_coordinates, distance_transform_edt as edt, gaussian_filter
K = 3; W, H = 760, 1720; CX, Y0, M = 375., 42., .1838; _c = {}
ss = lambda x: (lambda t: t*t*(3 - 2*t))(np.clip(x, 0, 1))
def poly(p): return cv2.fillPoly(np.zeros((H*K, W*K), np.uint8), [np.int32(np.array(p, float)*K*16)], 1, shift=4) > 0
def smooth(p, closed=True): from scipy.interpolate import splprep, splev; p = np.array(p, float); p = np.r_[p, p[:1]] if closed else p; t, _ = splprep(p.T, s=0, per=closed); return np.array(splev(np.linspace(0, 1, 400), t)).T
def line(L, w): a = np.zeros((H*K, W*K), np.uint8); [cv2.polylines(a, [np.int32(np.array(p, float)*K*16)], False, 1, max(1, int(round(w*K))), cv2.LINE_AA, 4) for p in L]; return a > 0
def outline(): import shoe_geo as G; q = G.OUT(np.linspace(0, 1, 1500, endpoint=False)); return np.c_[CX + q[:, 1]/M, q[:, 0]/M + Y0]
def heights():
    if "h" in _c: return _c["h"]
    y, x = np.mgrid[0:H*K, 0:W*K].astype(np.float32)/K; ol = outline(); I = poly(ol); dist = edt(I).astype(np.float32)/K; h = np.full(x.shape, 1.1, np.float32); cx, cy = 275., 548.; r = np.hypot(x - cx, y - cy)
    ring = poly(smooth([(114, 540), (122, 400), (135, 290), (172, 192), (240, 130), (330, 112), (430, 146), (512, 222), (572, 340), (614, 470), (645, 620), (643, 700), (628, 800), (604, 895), (560, 905), (505, 888), (450, 860), (395, 882), (320, 900), (240, 896), (206, 800), (168, 700), (128, 620)]))
    p = (r - 97) % 60.5; b = np.clip((p - 2)/45, 0, 1); prof = np.where(p < 47, .35 + 1.2*np.sqrt(np.clip(1 - (2*b - 1)**2, 0, 1))**.9, np.where((p > 50.5) & (p < 57.5), 1.15, .0)); d_in = edt(ring).astype(np.float32)/K; h[ring] = (prof*ss(d_in/7))[ring]
    fan = poly([(330, 494), (672, 449), (700, 452), (705, 684), (690, 681), (330, 612)]); h[fan & I] = 1.3; spike = poly([(58, 546), (192, 522), (192, 586)]); h[spike & I] = .1; h[poly([(114, 550), (192, 534), (192, 572)])] = 1.2
    h[line([[(330, 496), (700, 446)], [(330, 532), (700, 509)], [(330, 556), (700, 568)], [(330, 586), (700, 624)], [(330, 610), (700, 683)]], 6) & I & (x > 300)] = 0; h[r < 93] = 0; h[r < 78] = 1.45
    # smooth waist, a little lower, and the V shaped bar
    wa = poly(smooth([(250, 912), (262, 916), (340, 916), (405, 896), (450, 872), (502, 902), (560, 920), (590, 916), (590, 930), (578, 1020), (566, 1030), (425, 1066), (280, 1024), (268, 1012)])); dw = edt(wa).astype(np.float32)/K; h = h - .5*ss(dw/5); bar = line([[(268, 1036), (424, 1090), (574, 1058)]], 20); db = edt(bar).astype(np.float32)/K; heel = poly([(190, 1032), (262, 1042), (424, 1092), (580, 1062), (650, 1056), (700, 1720), (60, 1720), (150, 1100)]) & I
    inner = smooth([(262, 1052), (246, 1170), (226, 1290), (216, 1395), (238, 1495), (300, 1578), (390, 1616), (478, 1600), (548, 1530), (572, 1440), (578, 1300), (580, 1180), (580, 1066)], False); ip = poly(np.r_[inner, [(424, 1094)]]); h[heel & ~ip] = 1.35; h[ip] = .45
    c = np.array([385., 1462.]); tear = smooth([(424, 1094), (408, 1180), (385, 1290), (352, 1400), (350, 1445), (385, 1478), (420, 1448), (434, 1400), (436, 1290), (430, 1180)])
    cut = []; L, Rr = [], []
    for k in range(6):                                                                                     # steps: thin ribs towards the centre with blocks outside
        t = 60*k; f = lambda p: np.array(p, float); a = f((262 - .18*t, 1068 + t*1.0)); b_ = f((418 - .17*t, 1118 + t*1.02)); L.append([a, b_]); m0, m1 = a + (b_ - a)*.04, a + (b_ - a)*.46; h[poly([m0 + [0, 7], m1 + [0, 7], m1 + [0, 34], a + (b_ - a)*.36 + [0, 36], a + (b_ - a)*.36 + [0, 53], m0 + [0, 53]]) & ip] = 1.35
        a = f((580, 1076 + t)); b_ = f((436 - .02*t, 1104 + t)); Rr.append([a, b_]); m0, m1 = a + (b_ - a)*.04, a + (b_ - a)*.42; h[poly([m0 + [0, 7], m1 + [0, 7], m1 + [0, 34], a + (b_ - a)*.58 + [0, 30], a + (b_ - a)*.58 + [0, 50], m0 + [0, 53]]) & ip] = 1.35
    rays = []
    for a in np.radians(np.linspace(16, 164, 9)):
        d = np.array([np.cos(a), np.sin(a)]); rays.append([c + d*16, c + d*200]); a2 = a + np.radians(9.2)
        if a < np.radians(160): d2, n2 = np.array([np.cos(a2), np.sin(a2)]), np.array([-np.sin(a2), np.cos(a2)]); h[poly([c + d2*92 + n2*7, c + d2*92 - n2*6, c + d2*230 - n2*18, c + d2*230 + n2*18]) & ip & (y > 1440)] = 1.35
    h[line(L + Rr, 8) & ip & (y < 1452)] = 1.2; h[line(rays, 7) & ip & (y > 1440)] = 1.2; h[poly(tear)] = .2; h[line([tear], 9)] = 1.45; h[poly(c*0 + np.array([424, 1180]) + (tear - [424, 1094])*[.72, .72] + [-9, 0])] = .95; h[line([inner], 7)] = 0
    # cuts through the outer blocks
    nrm = np.gradient(inner, axis=0); nrm = np.c_[-nrm[:, 1], nrm[:, 0]]; nrm /= np.linalg.norm(nrm, axis=1)[:, None]; nrm *= np.sign((nrm*(inner - c)).sum(1).mean()); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(inner, axis=0), axis=1))]
    for q in np.arange(40, s[-1] - 10, 59): i = np.searchsorted(s, q); cut.append([inner[i], inner[i] + nrm[i]*90])
    h[line(cut, 6) & heel & ~ip] = 0; h[line([[(190, 1034), (262, 1046)], [(582, 1066), (660, 1050)]], 6)] = 0; h[bar] = (.5 + 1.0*ss(db/7))[bar]
    h[line([[(655, 752), (720, 744)], [(640, 822), (720, 812)], [(632, 884), (720, 876)], [(622, 948), (720, 940)], [(610, 1010), (720, 1002)]], 5)] = 0
    # fine texture round the toe
    i = np.linalg.norm(ol[None] - np.zeros(2), axis=2)*0; sarc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(ol, axis=0), axis=1))]*M; from scipy.spatial import cKDTree; band = I & ~ring & ~fan & ~spike & (y < 560); yy, xx = np.where(band); _, j = cKDTree(ol).query(np.c_[xx, yy]/K, workers=2); from shoe_parts import toe_tex; f = ss((545 - yy/K)/20)*ss((d_out(ring)[band])/5); h[band] = .95 + toe_tex(sarc[j], dist[band]*M, .45)*f
    h = gaussian_filter(h, 1.15*K); _c["h"] = h.astype(np.float32); return _c["h"]
def d_out(m): return edt(~m).astype(np.float32)/K
def tread(X, Y): return map_coordinates(heights(), [(X/M + Y0)*K, (CX + Y/M)*K], order=1, mode="nearest")
if __name__ == "__main__": import sys; h = heights(); cv2.imwrite(sys.argv[1], cv2.resize(np.uint8(np.clip(h/1.7, 0, 1)*255), (W, H), interpolation=cv2.INTER_AREA))
