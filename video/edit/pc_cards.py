"""Cut three panels out of the "PC gamer waiting" collage and put the GTA 6 cover on their green monitors.
usage: python3 edit/pc_cards.py COLLAGE.png   (run edit/clean_mark.py on the collage first: logo at 1256,648 r 60)
         -> public/pc/pc{1,2,3}.png (2x upscaled)"""
import sys
import numpy as np
from scipy import ndimage
from PIL import Image, ImageFilter

src = Image.open(sys.argv[1]).convert('RGB')
PANELS = {'pc1': (921, 388, 1376, 768), 'pc2': (921, 0, 1376, 379), 'pc3': (0, 388, 455, 768)}  # slumped, chin on hand, sitting
UP = 2

def screen(w, h):
    """what the monitor shows: the GTA 6 cover art, filling the screen, a touch of screen glow"""
    s = Image.open('public/img/gta6.jpg').convert('RGB')
    k = max(w / s.width, h / s.height)
    s = s.resize((round(s.width * k), round(s.height * k)), Image.LANCZOS)
    s = s.crop(((s.width - w) // 2, (s.height - h) // 2, (s.width - w) // 2 + w, (s.height - h) // 2 + h))
    return Image.fromarray(np.clip(np.asarray(s).astype(float) * 1.06 + 6, 0, 255).astype(np.uint8))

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
    SW, SH = 739 * 2, 415 * 2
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
