"""Phase 0 route (d): procedural DualSense meshes, driven by the reference photos.

Pure numpy/scipy/skimage (no bpy).  The front silhouette, the coloured-shell / black split and the
light-bar strips come straight from the photos (ad/ref_extract.py).  Depth is designed:
a screened-Poisson inflation of the silhouette gives a smooth pillow with round grips,
the grips sweep back in z.  Parts are cut with signed-distance booleans and meshed with
marching cubes.  Units: millimetres, x right, y up (towards triggers), z towards the player.

Output: ad/cache/controller_parts.npz  (name_v, name_f, name_n per part) + layout dict.
"""
import os, json, numpy as np, cv2
import scipy.sparse as sp, scipy.sparse.linalg as spl
from scipy import ndimage as ndi
from skimage import measure
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdfutil as su

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')

# ----------------------------------------------------------------------------- layout (mm)
LAYOUT = dict(
    stick=[(-25.3, 0.4), (25.3, 0.4)], stick_cap_r=9.3, socket_r=14.6,
    face_c=(49.9, 22.6), face_off=11.8, face_r=5.1,
    dpad_c=(-49.9, 22.6),
    pill=[(-37.2, 40.2, 10.0), (37.2, 40.2, -10.0)], pill_size=(3.4, 7.6),
    speaker_y=(12.9, 9.9), speaker_dx=2.2, speaker_r=0.55,
    ps=(0.0, 2.1), mute=(0.0, -7.9), mic=(0.0, -11.6), led_y=16.2,
    trig_x=50.0,
)

L = np.load(os.path.join(CACHE, 'layout.npz'))
S, C, LBm = L['S'], L['C'], L['LB']
RES = float(L['RES']); XMAX = float(L['XMAX']); YMAX = float(L['YMAX'])
NY, NX = S.shape
xs = -XMAX + (np.arange(NX) + .5) * RES
ys = -YMAX + (np.arange(NY) + .5) * RES
X2, Y2 = np.meshgrid(xs, ys)            # [j, i]


def sd2(mask, sigma=2.0):
    """smooth signed distance (mm), positive inside. sigma in 0.25 mm units."""
    sigma = sigma * 0.25 / RES
    di = ndi.distance_transform_edt(mask); do = ndi.distance_transform_edt(~mask)
    d = np.where(mask, di - .5, -(do - .5)) * RES
    return ndi.gaussian_filter(d, sigma) if sigma else d


def sd_contour(mask, sigma_mm=2.0, ss=4):
    """signed distance (mm) to the mask outline after low-passing the outline along its arc length
    (removes JPEG/pixel waviness). Exact point-to-curve distance, so no raster terraces."""
    big = cv2.resize(mask.astype(np.uint8), None, fx=ss, fy=ss, interpolation=cv2.INTER_LINEAR)
    big = cv2.GaussianBlur(big.astype(np.float32), (0, 0), ss * 1.2) > 0.5
    cs, _ = cv2.findContours(big.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    h = RES / ss
    polys = []; out = np.zeros(big.shape, np.uint8)
    for c in cs:
        if len(c) < 40: continue
        q = su.smooth_closed(c[:, 0, :].astype(np.float64), sigma_mm / h, 1.0)      # supersampled px units
        cv2.fillPoly(out, [np.round(q * 16).astype(np.int32)], 1, shift=4)
        polys.append(np.stack([-XMAX + (q[:, 0] + .5) * h, -YMAX + (q[:, 1] + .5) * h], 1))
    inside = out.reshape(mask.shape[0], ss, mask.shape[1], ss).mean(axis=(1, 3)) > 0.5
    return su.exact_sd(polys, inside, X2, Y2)


def fill_small(m):
    return ndi.binary_closing(np.pad(m, 20), iterations=int(round(2.0 / RES)))[20:-20, 20:-20]


def sym(a):
    return 0.5 * (a + a[:, ::-1])


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def sstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def inflate(dS, lam):
    """screened Poisson  (lap - 1/lam^2) u = -1/lam^2 in {dS>0}, u=0 outside. u in [0,1)."""
    inside = dS > 0
    n = int(inside.sum()); idx = -np.ones(dS.shape, np.int64); idx[inside] = np.arange(n)
    h2 = RES * RES
    li = lam[inside]
    rows = [np.arange(n)]; cols = [np.arange(n)]; vals = [4 / h2 + 1 / li ** 2]
    jj, ii = np.where(inside)
    for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = idx[np.clip(jj + dj, 0, NY - 1), np.clip(ii + di, 0, NX - 1)]
        ok = nb >= 0
        rows.append(np.arange(n)[ok]); cols.append(nb[ok]); vals.append(np.full(ok.sum(), -1 / h2))
    A = sp.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n))
    u = np.zeros(dS.shape); u[inside] = spl.spsolve(A, 1 / li ** 2)
    # sub-cell accurate rim: near the edge use the half-space solution Q (1 - exp(-d/lam)), d = smooth distance
    base = 1 - np.exp(-np.clip(dS, -6, None) / lam)
    far = dS > 1.2
    Q = np.where(far, u / np.maximum(base, 1e-6), 0)
    ind = ndi.distance_transform_edt(~far, return_distances=False, return_indices=True)
    Q = ndi.gaussian_filter(Q[ind[0], ind[1]], 1.25 / RES)
    w = sstep((dS - 1.2) / 1.5)
    return w * u + (1 - w) * Q * base


def polymask(pts, res, lo, n):
    """rasterise polygon (mm) on a grid of n=(ny,nx) cells starting at lo=(x0,y0)."""
    m = np.zeros(n, np.uint8)
    p = np.round((np.array(pts) - np.array(lo)) / res - .5).astype(np.int32)
    cv2.fillPoly(m, [p], 1)
    return m > 0


def rot2(p, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s], [s, c]]) @ np.asarray(p)


def dpad_poly(k):
    """segment k (0 up,1 right,2 down,3 left) polygon in mm relative to the d-pad centre."""
    base = np.array([(0, 3.0), (4.3, 7.6), (4.3, 12.6), (-4.3, 12.6), (-4.3, 7.6)])
    return np.array([rot2(p, -90 * k) for p in base])


def build_fields():
    dS = sym(sd_contour(S, 2.2))
    # grip parameter: 0 on the main body, 1 at the grip tips
    s = sstep((6.0 - Y2) / (6.0 + 52.5))
    wing = sstep((np.abs(X2) - 30) / 25)                     # 0 centre, 1 at the wings/grips
    zmid = -30.0 * s ** 1.35 * (0.35 + 0.65 * wing)          # grips sweep back; centre lower lip only a little
    Tf = 11.0 + 5.0 * s * wing; Tb = 15.0 + 3.5 * s * wing
    lamf = 7.0 + 6.5 * s * wing; lamb = 9.5 + 5.5 * s * wing
    uf = inflate(dS, lamf); ub = inflate(dS, lamb)
    gf = 2 * uf - uf ** 2; gb = 2 * ub - ub ** 2
    zf = zmid + Tf * np.sqrt(np.clip(gf, 0, 1))
    zb = zmid - Tb * np.sqrt(np.clip(gb, 0, 1))
    return dict(dS=dS, zmid=zmid, Tf=Tf, Tb=Tb, gf=gf, gb=gb, zf=zf, zb=zb)


def regions(F):
    dS = F['dS']
    Cl = C.copy()
    n, lab, st, _ = cv2.connectedComponentsWithStats(Cl.astype(np.uint8))
    Cl = (lab == (1 + np.argmax(st[1:, 4]))) | ndi.binary_dilation(LBm, iterations=int(round(1.0 / RES)))   # blue strip pixels belong to the shell opening
    Cl = fill_small(Cl)
    RC = sym(sd_contour(Cl, 1.6))
    # light-bar centreline x_L(y) (left strip, x<0), mirrored for the right
    lb = LBm & (X2 < 0)
    rows = np.where(lb.any(axis=1))[0]
    yy = ys[rows]; xx = np.array([xs[lb[r]].mean() for r in rows])
    co = np.polyfit(yy, xx, 2)
    xL = np.polyval(co, Y2)                                  # negative
    y_lo, y_hi = yy.min(), yy.max()
    halfw = 0.75
    inner = np.abs(X2) < (-xL + halfw)
    TPo = Cl & inner & (dS > 1.7) & (Y2 > 10)
    # drop anything not connected to the pad centre
    n, lab = cv2.connectedComponents(TPo.astype(np.uint8))
    TPo = lab == lab[np.argmin(np.abs(ys - 35)), NX // 2]
    RTPo = sym(sd_contour(TPo, 1.0))
    strip = (RTPo > 0) & (np.abs(X2) > (-xL - halfw)) & (Y2 > y_lo - 3.5) & (Y2 < y_hi + 1.5)
    RLB = sd2(strip, 1.0)
    TPi = (RTPo > 0.3) & (np.abs(X2) < (-xL - halfw - 0.22))
    RTPi = sym(sd_contour(TPi, 1.0))
    # bumpers: black sliver at the top corners
    K = S & ~Cl
    bump = K & (Y2 > 40) & (np.abs(X2) > 34) & (np.abs(X2) < 66)
    bump = ndi.binary_opening(bump, iterations=int(round(0.5 / RES)))
    RB = sym(sd_contour(bump, 1.0))
    # holes for buttons / d-pad / pills
    hole = np.full(S.shape, -1e3)
    cx, cy = LAYOUT['face_c']; o = LAYOUT['face_off']
    for dx, dy in ((0, o), (o, 0), (0, -o), (-o, 0)):
        hole = np.maximum(hole, LAYOUT['face_r'] + 0.28 - np.hypot(X2 - cx - dx, Y2 - cy - dy))
    dm = np.zeros(S.shape, bool)
    for k in range(4):
        dm |= polymask(dpad_poly(k) + np.array(LAYOUT['dpad_c']), RES, (-XMAX, -YMAX), S.shape)
    hole = np.maximum(hole, sd2(dm, 2.5) + 0.75)             # rounded (r~0.6) + 0.28 gap
    pw, ph = LAYOUT['pill_size']
    for px, py, ang in LAYOUT['pill']:
        q = np.stack([X2 - px, Y2 - py]); a = np.radians(-ang)
        qx = q[0] * np.cos(a) - q[1] * np.sin(a); qy = q[0] * np.sin(a) + q[1] * np.cos(a)
        d = np.hypot(qx, np.clip(np.abs(qy) - (ph - pw) / 2, 0, None))
        hole = np.maximum(hole, pw / 2 + 0.25 - d)
    return dict(RC=RC, RTPo=RTPo, RTPi=RTPi, RLB=RLB, RB=RB, hole=hole, xLco=co, lb_y=(y_lo, y_hi))


def to3(a):          # 2D [j,i] at RES -> [i,j] at VOX (2x2 block mean)
    b = a.reshape(NY // 2, 2, NX // 2, 2).mean(axis=(1, 3))
    return np.ascontiguousarray(b.T.astype(np.float32))


def mc(vol, origin, vox, level=0.0):
    """marching cubes; returns verts (mm), faces, normals pointing out of the solid (vol>0 inside)."""
    v, f, nrm, _ = measure.marching_cubes(vol, level=level, spacing=(vox,) * 3, gradient_direction='descent')
    v = v + np.asarray(origin, np.float32) + vox * 0.5
    return v.astype(np.float32), f[:, ::-1].astype(np.int32), nrm.astype(np.float32)   # outward winding


def keep_big(v, f, nrm, min_frac=0.02):
    """drop tiny disconnected shards."""
    import scipy.sparse.csgraph as cg
    n = len(v)
    A = sp.coo_matrix((np.ones(len(f) * 3), (np.r_[f[:, 0], f[:, 1], f[:, 2]], np.r_[f[:, 1], f[:, 2], f[:, 0]])), shape=(n, n))
    nc, lab = cg.connected_components(A, directed=False)
    cnt = np.bincount(lab)
    keep = cnt[lab] >= cnt.max() * min_frac
    remap = -np.ones(n, np.int64); remap[keep] = np.arange(keep.sum())
    ff = remap[f]; ff = ff[(ff >= 0).all(axis=1)]
    return v[keep], ff.astype(np.int32), nrm[keep]


def main():
    F = build_fields(); R = regions(F)
    VOX = RES * 2
    ZMIN, ZMAX = -49.0, 14.0
    nz = int((ZMAX - ZMIN) / VOX)
    zc = (ZMIN + (np.arange(nz) + .5) * VOX).astype(np.float32)[None, None, :]
    f3 = {k: to3(F[k])[:, :, None] for k in ('zmid', 'Tf', 'Tb', 'gf', 'gb', 'zf', 'dS')}
    r3 = {k: to3(R[k])[:, :, None] for k in ('RC', 'RTPo', 'RTPi', 'RLB', 'RB', 'hole')}
    x3 = (-XMAX + (np.arange(NX // 2) + .5) * VOX).astype(np.float32)[:, None, None]
    y3 = (-YMAX + (np.arange(NY // 2) + .5) * VOX).astype(np.float32)[None, :, None]
    zeta = zc - f3['zmid']
    w = sstep(zeta / 3.0 + 0.5)                               # blend back->front across the equator
    g = f3['gb'] * (1 - w) + f3['gf'] * w
    T = f3['Tb'] * (1 - w) + f3['Tf'] * w
    Fv = (g - (zeta / T) ** 2).astype(np.float32)
    gx, gy, gz = np.gradient(Fv, VOX)
    Fd = Fv / np.sqrt(gx * gx + gy * gy + gz * gz + 1e-6)     # ~ signed distance (mm) near the surface
    del gx, gy, gz, g, T, w
    Fd = np.clip(Fd, -6, 6)
    org = (-XMAX, -YMAX, ZMIN)
    parts = {}
    zf3 = f3['zf']

    # ---- black gloss core (body shrunk 1.2 mm) with stick sockets
    core = Fd - 1.2
    for sx, sy in LAYOUT['stick']:
        j = int((sy + YMAX) / VOX); i = int((sx + XMAX) / VOX)
        z0 = float(zf3[i, j, 0]) - 1.2
        rr = np.hypot(x3 - sx, y3 - sy)
        q = np.clip(rr / LAYOUT['socket_r'], 0, 1.2)
        bump = 2.5 * np.clip(1 - q ** 2, 0, 1) ** 0.8 * sstep((1.03 - q) / 0.06)      # low dome with a defined edge
        core = core + bump * sstep((zc - f3['zmid'] + 2.0) / 4.0)          # front side only
        well = np.minimum(10.4 - rr, zc - (z0 - 7.0))        # stick well
        core = smin(core, -well, 0.9)
    parts['core'] = keep_big(*mc(core.astype(np.float32), org, VOX))
    del core

    # ---- coloured shell
    bumpzone = sstep(r3['RB'] / 2.0 + 0.5)
    zcut = f3['zmid'] - 4.0 - 4.6 * bumpzone
    zone = np.maximum(r3['RC'], zcut - zc)
    shell = smin(Fd, zone, 0.9)
    pocket = np.minimum(np.maximum(r3['RTPo'], r3['hole']), zc - (zf3 - 4.5))
    shell = smin(shell, -pocket, 0.6)
    parts['shell'] = keep_big(*mc(shell.astype(np.float32), org, VOX))
    del shell, zone, pocket

    # ---- touchpad plate, light-bar strips, bumpers
    tp = smin(Fd, r3['RTPi'], 0.6); tp = np.minimum(tp, zc - (zf3 - 2.6))
    parts['touchpad'] = keep_big(*mc(tp.astype(np.float32), org, VOX))
    lbv = np.minimum(np.minimum(Fd - 0.30, r3['RLB']), zc - (zf3 - 2.6))
    v, f, nrm = mc(lbv.astype(np.float32), org, VOX)
    parts['lightbar'] = (v, f, nrm)
    bp = smin(Fd, r3['RB'] - 0.15, 0.6); bp = np.minimum(bp, zc - (f3['zmid'] - 8.4))
    v, f, nrm = mc(bp.astype(np.float32), org, VOX)
    for side, name in ((-1, 'L1'), (1, 'R1')):
        vm = (v[:, 0] * side) > 0
        remap = -np.ones(len(v), np.int64); remap[vm] = np.arange(vm.sum())
        ff = remap[f]; ff = ff[(ff >= 0).all(axis=1)]
        parts[name] = (v[vm], ff.astype(np.int32), nrm[vm])
    del tp, lbv, bp, Fd

    # ---- small analytic parts on fine local grids --------------------------------------
    def local(fn, lo, hi, vox=0.15):
        ax = [np.arange(lo[a] + vox / 2, hi[a], vox, dtype=np.float32) for a in range(3)]
        Xl, Yl, Zl = np.meshgrid(*ax, indexing='ij')
        return mc(fn(Xl, Yl, Zl).astype(np.float32), lo, vox)

    # d-pad segment (local frame: centre of the pad at origin, z=0 at the shell surface)
    pm_res = 0.05; lo2 = (-6.5, 1.0); n2 = (int(13.5 / pm_res), int(13 / pm_res))
    pm = polymask(dpad_poly(0), pm_res, lo2, n2)
    di = ndi.distance_transform_edt(pm); do = ndi.distance_transform_edt(~pm)
    dd = ndi.gaussian_filter(np.where(pm, di - .5, -(do - .5)) * pm_res, 0.45 / pm_res) + 0.47
    def dpad_fn(Xl, Yl, Zl):
        ii = np.clip(((Xl - lo2[0]) / pm_res - .5), 0, n2[1] - 1.001); jj = np.clip(((Yl - lo2[1]) / pm_res - .5), 0, n2[0] - 1.001)
        d2 = ndi.map_coordinates(dd, [jj.ravel(), ii.ravel()], order=1).reshape(Xl.shape)
        top = 1.55 - 0.035 * ((Yl - 8.5) ** 2) * 0.12 - Zl              # gently dished top
        return smin(smin(d2, top, 0.9), Zl + 4.0, 0.2)
    parts['dpad_seg'] = local(dpad_fn, (-6.6, 1.2, -4.2), (6.6, 14.4, 2.1))

    # L2 / R2 trigger (local frame: hinge on the x axis at origin; +y up, -z back)
    def trig_fn(Xl, Yl, Zl):
        t = np.linspace(0, 1, 70)
        cy = 0.4 - 18.0 * t; cz = -3.0 - 12.0 * t ** 0.7          # outer face: arc from the top edge down the back
        rad = 4.5 - 1.0 * t
        d = np.full(Xl.shape, 1e3, np.float32)
        for a in range(len(t)):                                   # capsules stretched 10 mm into the body (+z)
            dz = Zl - np.clip(Zl, cz[a], cz[a] + 6.0)
            d = np.minimum(d, np.hypot(Yl - cy[a], dz) - rad[a])
        halfw = 11.0 - 0.8 * np.clip((0.4 - Yl) / 18, 0, 1)
        body = smin(-d, halfw - np.abs(Xl), 3.2)
        # shallow concave finger rest across the width on the outer face
        scoop = 0.55 * np.clip(1 - (Xl / 9.5) ** 2, 0, 1) * np.clip(np.sin(np.pi * np.clip((0.4 - Yl) / 18, 0, 1)), 0, 1)
        return body - scoop * np.clip((cz.min() + 16 - Zl) / 16, 0, 1)
    parts['trigger'] = local(trig_fn, (-12.5, -23.5, -21.5), (12.5, 6.5, 9.5), vox=0.2)

    # PS-button placeholder (neutral rounded lozenge, NO logo) and mute bar
    def ps_fn(Xl, Yl, Zl):
        d2 = 1.0 - np.sqrt((Xl / 4.6) ** 2 + (Yl / 3.3) ** 2)
        d2 = d2 * 3.3
        return smin(d2, 0.9 - 0.02 * (Xl ** 2 + Yl ** 2) - Zl, 0.7)
    parts['ps_button'] = local(ps_fn, (-5.2, -3.9, -1.5), (5.2, 3.9, 1.3), vox=0.1)

    out = {}
    for k, (v, f, nrm) in parts.items():
        out[k + '_v'] = v; out[k + '_f'] = f; out[k + '_n'] = nrm
        print(f'{k:10s} verts {len(v):8d} tris {len(f):8d}  bbox {v.min(0).round(1)} {v.max(0).round(1)}')
    out['zf'] = F['zf'].astype(np.float32); out['zmid'] = F['zmid'].astype(np.float32); out['zb'] = F['zb'].astype(np.float32)
    out['RES'] = RES; out['XMAX'] = XMAX; out['YMAX'] = YMAX
    out['xLco'] = R['xLco']; out['lb_y'] = np.array(R['lb_y'])
    np.savez_compressed(os.path.join(CACHE, 'controller_parts.npz'), **out)
    json.dump(LAYOUT, open(os.path.join(CACHE, 'controller_layout.json'), 'w'))
    dbg = np.zeros(S.shape + (3,), np.uint8)
    dbg[S] = 50; dbg[R['RC'] > 0] = (40, 40, 190); dbg[R['RTPo'] > 0] = (90, 90, 230); dbg[R['RTPi'] > 0] = (150, 150, 250)
    dbg[R['RLB'] > 0] = (255, 140, 0); dbg[R['RB'] > 0] = (0, 200, 200); dbg[R['hole'] > 0] = (0, 0, 0)
    cv2.imwrite(os.path.join(CACHE, 'regions_debug.png'), dbg[::-1])


if __name__ == '__main__':
    main()
