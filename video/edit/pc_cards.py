"""Cut three panels out of the "PC gamer waiting" collage and put a "GTA 6 / not on PC" screen on their green monitors.
usage: python3 edit/pc_cards.py COLLAGE.png   -> public/pc/pc{1,2,3}.png (2x upscaled)"""
import sys
import numpy as np
from scipy import ndimage
from PIL import Image, ImageDraw, ImageFilter, ImageFont

src = Image.open(sys.argv[1]).convert('RGB')
PANELS = {'pc1': (921, 388, 1376, 768), 'pc2': (921, 0, 1376, 379), 'pc3': (0, 388, 455, 768)}  # slumped, chin on hand, sitting
UP = 2
BOLD = '/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf'
MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'

def screen(w, h):
    """what the monitor shows: a dark launcher page, GTA 6 title, red NOT ON PC badge"""
    s = Image.new('RGB', (w, h), (14, 12, 28))
    px = np.asarray(s).astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    glow = np.exp(-(((xx - w * 0.5) / (w * 0.6)) ** 2 + ((yy - h * 0.35) / (h * 0.6)) ** 2))
    px += glow[..., None] * np.array([90, 40, 120])
    s = Image.fromarray(np.clip(px, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(s)
    f1 = ImageFont.truetype(BOLD, int(h * 0.30))
    d.text((w / 2, h * 0.36), 'GTA 6', font=f1, fill=(255, 255, 255), anchor='mm')
    f2 = ImageFont.truetype(MONO, int(h * 0.11))
    bw, bh = w * 0.62, h * 0.2
    d.rounded_rectangle((w / 2 - bw / 2, h * 0.62, w / 2 + bw / 2, h * 0.62 + bh), radius=bh / 2, fill=(229, 72, 77))
    d.text((w / 2, h * 0.62 + bh / 2), 'NOT ON PC', font=f2, fill=(255, 255, 255), anchor='mm')
    return s

for name, box in PANELS.items():
    im = src.crop(box)
    im = im.resize((im.width * UP, im.height * UP), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    key = np.clip((g - np.maximum(r, b) - 8) / 30, 0, 1)  # 1 = green screen
    m = Image.fromarray((key * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    lab, n = ndimage.label(np.asarray(m) > 128)  # the monitor is the biggest green blob (the PC case has green rings too)
    big = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    m = Image.fromarray((np.asarray(m) * ndimage.binary_dilation(big, iterations=3)).astype(np.uint8))
    ys, xs = np.nonzero(big)
    # the monitor is seen at an angle: take its four corners from the blob and warp the screen onto that quad
    pts = np.stack([xs, ys], 1).astype(float)
    tl, br = pts[(xs + ys).argmin()], pts[(xs + ys).argmax()]
    tr, bl = pts[(xs - ys).argmax()], pts[(ys - xs).argmax()]
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
    SW, SH = 800, 450
    scr = screen(SW, SH)
    def coeffs(dst, srcq):  # PIL perspective: maps output (dst) pixel -> input (src) pixel
        A, B = [], []
        for (X, Y), (u, v) in zip(dst, srcq):
            A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y], [0, 0, 0, X, Y, 1, -v * X, -v * Y]]; B += [u, v]
        return np.linalg.solve(np.array(A, float), np.array(B, float))
    c = coeffs([tl, tr, br, bl], [(0, 0), (SW, 0), (SW, SH), (0, SH)])
    warped = scr.transform(im.size, Image.PERSPECTIVE, tuple(c), Image.BICUBIC)
    layer = warped
    out = Image.composite(layer, im, m)
    # keep a little of the green spill on the frame edges from looking neon: desaturate green fringes
    o = np.asarray(out).astype(float)
    spill = np.clip((o[..., 1] - np.maximum(o[..., 0], o[..., 2]) - 10) / 40, 0, 1)[..., None]
    o = o * (1 - spill) + o.mean(axis=2, keepdims=True) * spill
    Image.fromarray(np.clip(o, 0, 255).astype(np.uint8)).save(f'public/pc/{name}.png')
    print(name, out.size, 'screen', (x0, y0, x1, y1))
