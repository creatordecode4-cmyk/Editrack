"""Phase 0 route (d): procedural PS5-style console (upright), built from general knowledge of the
design -- NOT verified against user photos (none supplied yet).  390 x 104 x 260 mm.

Frame (mm): x width, y depth (front = -y), z up.  Parts: panel (right side; mirrored in Blender),
core (gloss black centre), vents (matte fins + gap floor, right side), led (emissive strip, right side).
Output: ad/cache/console_parts.npz
"""
import os, numpy as np, cv2
from scipy import ndimage as ndi
from skimage import measure
import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdfutil as su

HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, 'cache')
H, D = 390.0, 260.0
T = 3.6                       # panel thickness
VOX = 0.8


def sstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def panel_x(y, z):
    """mid-surface of the right panel: x = X(y, z)."""
    v = np.clip(z / H, 0, 1.05); w = y / (D / 2)
    x0 = 35.0 + 5.5 * np.sin(np.pi * np.clip(v, 0, 1) * 0.9) + 13.5 * sstep((v - 0.70) / 0.32) ** 1.4
    x = x0 - 7.5 * np.abs(w) ** 4 * (1 - 0.55 * sstep((v - 0.6) / 0.4))      # edges curl in, less at the collar
    x = x + 4.0 * sstep((v - 0.82) / 0.18) * w * w                            # collar corners kick out
    return x


def outline_sd(poly, res, lo, n, sigma_mm):
    """exact signed distance (mm, + inside) on the (y,z) grid to a polygon whose corners are rounded by an
    arc-length low-pass of the outline."""
    q = su.smooth_closed(poly, sigma_mm, 0.2)
    ss = 4
    msk = np.zeros((n[1] * ss, n[0] * ss), np.uint8)
    cv2.fillPoly(msk, [np.round(((q - np.asarray(lo)) / (res / ss) - 0.5) * 16).astype(np.int32)], 1, shift=4)
    inside = msk.reshape(n[1], ss, n[0], ss).mean(axis=(1, 3)).T > 0.5                # [y, z]
    yc = lo[0] + (np.arange(n[0]) + .5) * res; zc = lo[1] + (np.arange(n[1]) + .5) * res
    Yg, Zg = np.meshgrid(yc, zc, indexing='ij')
    return su.exact_sd([q], inside, Yg, Zg).astype(np.float32)


def mc(vol, origin, vox):
    v, f, nrm, _ = measure.marching_cubes(vol, level=0.0, spacing=(vox,) * 3, gradient_direction='descent')
    return (v + np.asarray(origin, np.float32) + vox / 2).astype(np.float32), f[:, ::-1].astype(np.int32), nrm.astype(np.float32)


def main():
    y0, y1, z0, z1 = -D / 2 - 8, D / 2 + 8, -4.0, H + 10
    ny, nz = int((y1 - y0) / VOX), int((z1 - z0) / VOX)
    yc = y0 + (np.arange(ny) + .5) * VOX; zc = z0 + (np.arange(nz) + .5) * VOX
    # ---- panel outline in (y, z): swooping top edge, pointed upper corners, soft lower corners
    ws = np.linspace(-1, 1, 81)
    top = [(w * D / 2, H - 17 + (17 if w < 0 else 11) * abs(w) ** 2.4) for w in ws[::-1]]
    front = [(-D / 2 + 5.0 * (1 - z / H) ** 1.5, z) for z in np.linspace(H * 0.93, 34, 30)]
    bottom = [(-D / 2 + 26, 12.0), (D / 2 - 26, 12.0)]
    back = [(D / 2 - 3.0 * (1 - z / H), z) for z in np.linspace(34, H * 0.95, 30)]
    Op = outline_sd(top + front + bottom + back, VOX, (y0, z0), (ny, nz), 7.0)
    # ---- core outline: inset, flat front so ports sit on a plane
    core_poly = [(-D / 2 + 9, H - 33), (-D / 2 + 9, 6), (D / 2 - 9, 6), (D / 2 - 9, H - 33)]
    cp_top = [(w * D / 2 * 0.93, H - 33 + 5.0 * abs(w) ** 2) for w in ws[::-1]]
    Oc = outline_sd(cp_top + [(-D / 2 + 9, 6), (D / 2 - 9, 6)], VOX, (y0, z0), (ny, nz), 5.0)

    Y, Z = np.meshgrid(yc, zc, indexing='ij')
    Xp = panel_x(Y, Z).astype(np.float32)
    gy, gz = np.gradient(Xp, VOX)
    slope = np.sqrt(1 + gy * gy + gz * gz).astype(np.float32)
    v = Z / H
    gap = (2.2 + 8.0 * sstep((v - 0.50) / 0.30) * (0.55 + 0.45 * sstep((-Y / (D / 2) + 0.2) / 0.8))).astype(np.float32)
    Xc = np.minimum(Xp - T / 2 - gap, 44.0).astype(np.float32)               # core half width

    parts = {}
    # panel (right)
    xa = 20.0; nx = int((58.0 - xa) / VOX); xc = xa + (np.arange(nx) + .5) * VOX
    X3 = xc[:, None, None].astype(np.float32)
    plate = (T / 2 - np.abs(X3 - Xp[None]) / slope[None])
    pan = smin(plate, Op[None], 2.2)
    parts['panel'] = mc(pan.astype(np.float32), (xa, y0, z0), VOX)
    # vents + led (right): fill the gap between core and panel
    ingap = np.minimum(X3 - (Xc[None] - 1.5), (Xp[None] - T / 2 + 0.3) - X3)   # >0 inside the gap (overlapping both a little)
    ph = 5.2
    slat_top = 0.55 - np.abs(((Y + 1000.0) % ph) - ph / 2)                    # planes normal to y
    slat_front = 0.55 - np.abs(((Z + 1000.0) % ph) - ph / 2)                  # planes normal to z
    frontness = sstep((-Y - (D / 2 - 55)) / 12.0)                              # 1 near the front edge
    slat = np.where(frontness > 0.5, slat_front, slat_top).astype(np.float32)
    fins = np.minimum(np.minimum(ingap, slat[None]), (Oc - 1.0)[None])
    fins = np.minimum(fins, (15.5 - Oc)[None])
    floor = np.minimum(ingap, (Oc - 15.0)[None])
    vent = np.maximum(fins, floor)
    vent = np.minimum(vent, (v[None] - 0.30) * H)                              # only the upper 70 %
    parts['vents'] = mc(vent.astype(np.float32), (xa, y0, z0), VOX)
    ledmask = sstep((v - 0.52) / 0.06) * np.maximum(sstep((v - 0.80) / 0.1) * 0 + frontness, sstep((Oc - 0) / 1) * sstep((Z - (H - 80)) / 10) * sstep((-Y + 20) / 30))
    led = np.minimum(np.minimum(ingap - 0.6, (Oc - 13.4)[None]), (15.2 - Oc)[None])
    led = np.minimum(led, (ledmask[None] - 0.5) * 20)
    parts['led'] = mc(led.astype(np.float32), (xa, y0, z0), VOX)
    del pan, plate, ingap, fins, floor, vent, led
    # core (full width)
    xb = -46.0; nxc = int(92.0 / VOX); xcc = xb + (np.arange(nxc) + .5) * VOX
    Xc3 = xcc[:, None, None].astype(np.float32)
    core = smin(Xc[None] - np.abs(Xc3), Oc[None], 3.5)
    parts['core'] = mc(core.astype(np.float32), (xb, y0, z0), VOX)
    out = {}
    for k, (vv, f, n) in parts.items():
        out[k + '_v'] = vv; out[k + '_f'] = f; out[k + '_n'] = n
        print(f'{k:8s} verts {len(vv):8d} tris {len(f):8d} bbox {vv.min(0).round(1)} {vv.max(0).round(1)}')
    out['core_front_y'] = -D / 2 + 9
    np.savez_compressed(os.path.join(CACHE, 'console_parts.npz'), **out)


if __name__ == '__main__':
    main()
