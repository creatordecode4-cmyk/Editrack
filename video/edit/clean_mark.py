"""Paint out a small light logo mark (the AI-image sparkle in a corner) by filling it from its surroundings.
usage: python3 edit/clean_mark.py IN OUT X Y R      (X, Y = centre of the mark, R = search radius in px)"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

def clean(im, x, y, r):
    a = np.asarray(im.convert('RGB')).astype(float)
    x0, y0 = max(0, x - r), max(0, y - r)
    win = a[y0:y + r, x0:x + r]
    lum = win.mean(axis=2)
    bg = ndimage.median_filter(lum, size=r)  # local background, wider than the mark's strokes
    mask = (lum - bg) > 12
    lab, n = ndimage.label(mask)
    if n:
        cy, cx = y - y0, x - x0  # keep the blob(s) nearest the given centre
        d = [np.hypot(*(np.array(ndimage.center_of_mass(mask, lab, k + 1)) - (cy, cx))) for k in range(n)]
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        keep = [k + 1 for k in range(n) if d[k] < r * 0.6 and sizes[k] > 20]
        mask = np.isin(lab, keep)
    mask = ndimage.binary_dilation(mask, iterations=3)
    fill = win.copy()
    fill[mask] = np.nan
    # diffuse the surrounding colour inwards until the hole is filled, then smooth it
    for _ in range(400):
        m = np.isnan(fill[..., 0])
        if not m.any(): break
        f0 = np.where(np.isnan(fill), 0, fill); w = (~np.isnan(fill[..., :1])).astype(float)
        k = np.ones((3, 3, 1))
        s = ndimage.convolve(f0, k, mode='nearest'); c = ndimage.convolve(w, k, mode='nearest')
        fill[m] = (s / np.maximum(c, 1e-6))[m] * np.where(c[m] > 0, 1, np.nan)
    for _ in range(30):
        fill[mask] = ndimage.uniform_filter(fill, size=(5, 5, 1))[mask]
    # keep the grain: add back a little noise matched to the surroundings
    noise = np.random.default_rng(1).normal(0, win[~mask].std(axis=0).mean() * 0.08, fill.shape)
    fill[mask] += noise[mask]
    a[y0:y + r, x0:x + r] = fill
    return Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)), int(mask.sum())

if __name__ == '__main__':
    src, out, x, y, r = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6])
    im, n = clean(Image.open(src), x, y, r)
    im.save(out)
    print(out, 'pixels filled', n)
