"""Lid height map (top-down, 50 x 50 mm, 2048 px): panel bead, opening score line,
rivet boss, slight embossed ring. Used as a bump map on the lid. Front of can = -Y = image bottom."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, SIZE_MM = 2048, 50.0
PX = N / SIZE_MM
def P(x, y):  # mm (lid coords, +Y = back of can) -> px
    return (N / 2 + x * PX, N / 2 - y * PX)
h = Image.new("L", (N, N), 128)
d = ImageDraw.Draw(h)
# panel bead ring (raised) at r = 19.6 mm
for r, v, w in [(19.6, 175, 0.9), (17.8, 150, 0.5)]:
    x0, y0 = P(-r, r); x1, y1 = P(r, -r)
    d.ellipse([x0, y0, x1, y1], outline=v, width=max(2, int(w * PX)))
# opening: teardrop toward the front (-Y), slightly debossed panel + thin score groove
pts = []
for k in range(181):
    t = math.radians(k * 2)
    # teardrop param: wide end at front
    x = 6.2 * math.sin(t) * (0.75 + 0.25 * math.cos(t))
    y = -8.6 + 6.5 * math.cos(t)
    pts.append(P(x, y))
d.polygon(pts, fill=118)
d.line(pts + [pts[0]], fill=70, width=max(2, int(0.22 * PX)))
# rivet boss + bead around it
cx, cy = 0.0, 1.0
for r, v in [(3.6, 150), (2.6, 128)]:
    x0, y0 = P(cx - r, cy + r); x1, y1 = P(cx + r, cy - r)
    d.ellipse([x0, y0, x1, y1], fill=v)
# reinforcement emboss behind the tab ring (common on real lids)
x0, y0 = P(-4.5, 15.5); x1, y1 = P(4.5, 8.5)
d.rounded_rectangle([x0, y0, x1, y1], radius=int(2 * PX), outline=150, width=int(0.5 * PX))
h = h.filter(ImageFilter.GaussianBlur(2.2))
a = np.asarray(h, float)
n = np.asarray(Image.fromarray(np.random.default_rng(2).integers(0, 255, (256, 256), dtype=np.uint8)).resize((N, N), Image.BICUBIC), float)
a += (n - 128) * 0.02                                   # faint stamping micro-texture
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(ROOT, "assets", "label", "lid_height.png"))
print("lid ok")
