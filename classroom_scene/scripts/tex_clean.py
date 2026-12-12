"""Clean + upscale the character's base-colour atlas (skin only is retouched).
- 2x Lanczos upscale (1024 -> 2048) + gentle unsharp mask
- skin regions (HSV mask, eroded so UV-island borders are untouched): median de-blotch,
  baked shadow / dirt evened out towards the local skin tone, red blotches desaturated a little
Usage: python -I tex_clean.py in.png out.png [debug_mask.png]
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

src, dst = sys.argv[1], sys.argv[2]
img = Image.open(src).convert('RGB')
S = img.width * 2
img = img.resize((S, S), Image.LANCZOS)
rgb = np.asarray(img).astype(np.float32) / 255.0
hsv = np.asarray(img.convert('HSV')).astype(np.float32) / 255.0
h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]


def band(x, lo, hi, soft):
    return np.clip((x - (lo - soft)) / soft, 0, 1) * np.clip(((hi + soft) - x) / soft, 0, 1)


hue = np.maximum(band(h, 0.0, 0.11, 0.03), band(h, 0.975, 1.0, 0.02))   # include deep reds (hue wraps at 1)
m = hue * band(s, 0.2, 0.86, 0.08) * band(v, 0.10, 0.97, 0.06)
mi = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(3))
m = np.asarray(mi).astype(np.float32)[..., None] / 255.0

# 1) de-blotch: median then light blur
sm = np.asarray(img.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.GaussianBlur(1.0))).astype(np.float32) / 255.0
skin = rgb * 0.45 + sm * 0.55


# 2) even out baked shading: normalised blur of skin only (no bleeding from cloth)
def nblur(x, r):
    num = np.stack([np.asarray(Image.fromarray((x[..., c] * m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))) for c in range(3)], -1).astype(np.float32)
    den = np.asarray(Image.fromarray((m[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)[..., None]
    return num / np.maximum(den, 1.0)


low = nblur(skin, 28)
w = m[..., 0] > 0.5
target = np.median(skin[w], axis=0)
fac = np.clip(target / np.maximum(low, 1e-3), 0.8, 1.8)
skin = skin * (1.0 + 0.5 * (fac - 1.0))
# 3) calm red/purple blotches: pull saturation of the reddest pixels down a little
lum = skin.mean(-1, keepdims=True)
red = np.clip((skin[..., 0:1] - skin[..., 2:3]) - 0.22, 0, 1) * 2.5
skin = skin * (1 - 0.35 * red) + lum * (0.35 * red)
out = rgb * (1 - m) + np.clip(skin, 0, 1) * m
res = Image.fromarray((out * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=2))
res.save(dst)
if len(sys.argv) > 3:
    Image.fromarray((m[..., 0] * 255).astype(np.uint8)).save(sys.argv[3])
print('skin coverage %.1f%%' % (100 * w.mean()), 'target', np.round(target, 3), 'saved', dst, res.size)
