"""Prepare the supplied Gemini sparkle PNG (opaque white background).
Outputs (colours are the original pixels; only the white background is removed):
  public/img/gemini-sparkle-clean.png  1200px RGBA, analytic anti-aliased edge
  blender/tex/sparkle_color.png        1024px RGB, colours extended past the edge (3D texture)
  blender/sparkle_profile.json         polar silhouette r(theta), normalised to tip radius 1
"""
import json, math, sys
import numpy as np
from PIL import Image

ROOT = sys.argv[1]
src = np.array(Image.open(f"{ROOT}/public/img/gemini-sparkle.png").convert("RGB")).astype(np.float64)
H, W, _ = src.shape
dark = 255.0 - src.min(axis=2)                  # 0 on white bg, ~200+ inside the star

def bil(img, x, y):
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    x0 = min(max(x0, 0), W - 2); y0 = min(max(y0, 0), H - 2)
    return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
            + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

mask = dark > 100
ys, xs = np.where(mask)
cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
N = 3600
radii = np.zeros(N)
for i in range(N):
    t = 2 * math.pi * i / N
    ct, st = math.cos(t), math.sin(t)
    # march from outside (pure white) inward; first point with ink = edge zone
    r = 330.0
    while r > 5 and bil(dark, cx + ct * r, cy - st * r) < 15:
        r -= 0.25
    vin = bil(dark, cx + ct * (r - 4), cy - st * (r - 4))
    half = vin / 2.0
    rr_ = r
    while rr_ < 330 and bil(dark, cx + ct * rr_, cy - st * rr_) > half:
        rr_ += 0.05
    while rr_ > 5 and bil(dark, cx + ct * rr_, cy - st * rr_) < half:
        rr_ -= 0.05
    radii[i] = rr_
# light smoothing (3 samples) to remove pixel noise
radii = (np.roll(radii, 1) + 2 * radii + np.roll(radii, -1)) / 4
R = radii.max()
print("centre", cx, cy, "tip radius", R, "min radius", radii.min())

# ---- colour extension (nearest-ish fill of the background with edge colours)
col = src.copy()
yy0, xx0 = np.mgrid[0:H, 0:W]
dx0 = xx0 - cx; dy0 = -(yy0 - cy)
th0 = np.mod(np.arctan2(dy0, dx0), 2 * np.pi)
re0 = radii[(th0 / (2 * np.pi) * N).astype(int) % N]
filled = np.hypot(dx0, dy0) < (re0 - 1.5)
col[~filled] = 0
for _ in range(80):
    acc = np.zeros_like(col); cnt = np.zeros(filled.shape)
    for dy, dx in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        sh_f = np.roll(np.roll(filled, dy, 0), dx, 1)
        sh_c = np.roll(np.roll(col, dy, 0), dx, 1)
        acc += sh_c * sh_f[..., None]; cnt += sh_f
    grow = (~filled) & (cnt > 0)
    col[grow] = acc[grow] / cnt[grow][:, None]
    filled = filled | grow
    if filled.all(): break

# crop square centred on the star, side = 2R * 1.04
side = 2 * R * 1.04
def crop_resize(img, out):
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    box = (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2)
    return im.resize((out, out), Image.LANCZOS, box=box)

tex = crop_resize(col, 1024); tex.save(f"{ROOT}/blender/tex/sparkle_color.png")

OUT = 1200
colour = np.array(crop_resize(col, OUT)).astype(np.float64)
s = OUT / side
yy, xx = np.mgrid[0:OUT, 0:OUT]
px = (xx + 0.5 - OUT / 2) / s; py = -(yy + 0.5 - OUT / 2) / s
th = np.mod(np.arctan2(py, px), 2 * np.pi)
rr = np.hypot(px, py)
idx = th / (2 * np.pi) * N
i0 = np.floor(idx).astype(int) % N; fr = idx - np.floor(idx)
redge = radii[i0] * (1 - fr) + radii[(i0 + 1) % N] * fr
alpha = np.clip((redge - rr) * s + 0.5, 0, 1)
rgba = np.dstack([colour, alpha * 255]).astype(np.uint8)
Image.fromarray(rgba, "RGBA").save(f"{ROOT}/public/img/gemini-sparkle-clean.png")

prof = [float(radii[int(i * N / 720)] / R) for i in range(720)]
json.dump({"n": 720, "r": prof, "texture_half_extent": side / 2 / R}, open(f"{ROOT}/blender/sparkle_profile.json", "w"))
print("ok")
