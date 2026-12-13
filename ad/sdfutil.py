"""Shared signed-distance helpers for the procedural asset builders."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree


def sstep(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def smin(a, b, k):
    h = np.clip(k - np.abs(a - b), 0, None) / k
    return np.minimum(a, b) - h * h * k * 0.25


def smax(a, b, k):
    return -smin(-a, -b, k)


def smooth_closed(pts, sigma, step):
    """resample a closed polyline at `step` and low-pass it along its arc length (sigma in the same units)."""
    p = np.asarray(pts, np.float64)
    seg = np.hypot(*np.diff(np.r_[p, p[:1]], axis=0).T); t = np.r_[0, np.cumsum(seg)]
    n = max(16, int(t[-1] / step)); tt = np.linspace(0, t[-1], n, endpoint=False)
    q = np.stack([np.interp(tt, t, np.r_[p[:, a], p[0, a]]) for a in (0, 1)], 1)
    if sigma > 0:
        q = np.stack([ndi.gaussian_filter1d(q[:, a], sigma / step, mode='wrap') for a in (0, 1)], 1)
    return q


def exact_sd(polys, inside, U, V, fine=0.01):
    """exact (terrace-free) signed distance on grid points (U,V) to closed polylines `polys`;
    sign from the boolean array `inside` (same shape as U)."""
    pts = [smooth_closed(q, 0, fine) for q in polys]
    tree = cKDTree(np.concatenate(pts))
    d, _ = tree.query(np.stack([U.ravel(), V.ravel()], 1), workers=-1)
    d = d.reshape(U.shape)
    return np.where(inside, d, -d)
