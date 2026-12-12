"""Film finishing for rendered frames (display-referred PNG after AgX).
warm-orange highlights / cool-teal shadows, bloom, soft anamorphic flare streak,
vignette, light chromatic aberration, fine per-frame film grain.
Usage: python post.py in.png out.png [frame_number]
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

def blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    small = im.resize((im.width // 4, im.height // 4), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(radius / 4))
    return np.asarray(small.resize(im.size, Image.BILINEAR)).astype(np.float32) / 255

def hblur(arr, length):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    w, h = im.size
    small = im.resize((w // 8, h // 8), Image.BILINEAR)
    s = np.asarray(small).astype(np.float32)
    k = int(length / 8) | 1
    ker = np.exp(-np.linspace(-3, 3, k) ** 2)
    ker /= ker.sum()
    out = np.stack([np.apply_along_axis(lambda r: np.convolve(r, ker, 'same'), 1, s[..., c]) for c in range(3)], -1)
    return np.asarray(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)).astype(np.float32) / 255

def finish(img, frame=0, grain=0.0075, bloom=0.20, flare=0.10):
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255
    h, w, _ = a.shape
    lum = (a * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    # split tone: teal shadows, orange highlights (kept subtle)
    sh = np.clip(1 - lum / 0.45, 0, 1) ** 1.5
    hi = np.clip((lum - 0.55) / 0.45, 0, 1)
    a = a + sh * np.array([-0.030, 0.004, 0.040]) + hi * np.array([0.012, 0.006, -0.010])
    # blue cinematic balance: cool mids, slightly reduced saturation in shadows
    a = a * np.array([0.94, 0.985, 1.05])
    g = (a * [0.2126, 0.7152, 0.0722]).sum(-1, keepdims=True)
    a = g + (a - g) * (0.90 + 0.12 * np.clip(lum / 0.6, 0, 1))
    # gentle S-curve contrast
    a = np.clip(a, 0, 1)
    a = a + 0.04 * (a - 0.5) * (1 - np.abs(2 * a - 1))
    # bloom from highlights
    bright = np.clip((a - 0.72) / 0.28, 0, 1) * a
    a = 1 - (1 - a) * (1 - bloom * (0.6 * blur(bright, 18) + 0.4 * blur(bright, 70)))
    # anamorphic streak (light lens flare), warm tint
    hot = np.clip((lum - 0.88) / 0.12, 0, 1) * np.array([1.0, 0.75, 0.45])
    if hot.max() > 0.01:
        a = 1 - (1 - a) * (1 - flare * hblur(hot, w * 0.35) * 2.2)
    # chromatic aberration (lateral, edges only)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2)
    r2 = nx * nx + ny * ny
    shift = (1.2 * r2 * w / 1920).astype(np.int32)
    if shift.max() > 0:
        xr = np.clip(xx.astype(np.int32) + (np.sign(nx) * shift).astype(np.int32), 0, w - 1)
        xb = np.clip(xx.astype(np.int32) - (np.sign(nx) * shift).astype(np.int32), 0, w - 1)
        yi = yy.astype(np.int32)
        a = np.stack([a[yi, xr, 0], a[..., 1], a[yi, xb, 2]], -1)
    # vignette
    a = a * (1 - 0.28 * np.clip(r2 * 0.55, 0, 1) ** 1.3)[..., None]
    # grain: luminance-weighted, per-frame seed, slightly clumped
    rng = np.random.default_rng(1000 + frame)
    g = rng.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
    g = np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))[:h, :w]
    g = g + 0.5 * rng.normal(0, 1, (h, w)).astype(np.float32)
    lum2 = (a * [0.2126, 0.7152, 0.0722]).sum(-1)
    a = a + (grain * g * (0.35 + 0.65 * (1 - np.abs(2 * lum2 - 1))))[..., None]
    return Image.fromarray(np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8))

if __name__ == '__main__':
    fr = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    finish(Image.open(sys.argv[1]), fr).save(sys.argv[2], quality=95)
