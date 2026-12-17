"""
textures.py  -  2D textures generated with PIL (no downloads needed).

Run:  python3 scripts/textures.py
Makes:
  textures/label.png        cream paper label, torn alpha edge, "NECTARA / Raw Wildflower Honey · 500 g"
  textures/meadow.png       blurred meadow backplate for the honeycomb tunnel exit
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, "textures")
FONTS = os.path.join(ROOT, "fonts")
os.makedirs(TEX, exist_ok=True)

BROWN = (74, 46, 23)        # dark brown ink  #4A2E17
CREAM = (239, 230, 210)     # label paper     #EFE6D2
GOLD = (201, 152, 62)       # gold serif      #C9983E


def font(size, weight=600, italic=False):
    """Cormorant Garamond variable font at a given weight (falls back to Liberation Serif)."""
    name = "CormorantGaramond-Italic[wght].ttf" if italic else "CormorantGaramond[wght].ttf"
    try:
        f = ImageFont.truetype(os.path.join(FONTS, name), size)
        try:
            f.set_variation_by_axes([weight])
        except Exception:
            pass
        return f
    except Exception:
        return ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", size)


def draw_tracked(draw, xy, text, fnt, fill, tracking=0, anchor_center=True):
    """Draw text letter by letter with extra letter-spacing. Returns total width."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + tracking
    return total


def tracked_width(draw, text, fnt, tracking):
    return sum(draw.textlength(ch, font=fnt) for ch in text) + tracking * (len(text) - 1)


def draw_bee(draw, cx, cy, s, col, lw=None):
    """Small line-art bee icon (top view), like the one on the reference label."""
    lw = lw or max(2, int(s * 0.045))
    # wings
    for sx in (-1, 1):
        draw.ellipse([cx + sx * s * 0.08 - (s * 0.62 if sx < 0 else 0), cy - s * 0.42,
                      cx + sx * s * 0.08 + (s * 0.62 if sx > 0 else 0), cy - s * 0.02], outline=col, width=lw)
        draw.ellipse([cx + sx * s * 0.08 - (s * 0.46 if sx < 0 else 0), cy - s * 0.10,
                      cx + sx * s * 0.08 + (s * 0.46 if sx > 0 else 0), cy + s * 0.20], outline=col, width=lw)
    # abdomen (striped), thorax, head
    draw.ellipse([cx - s * 0.17, cy - s * 0.02, cx + s * 0.17, cy + s * 0.56], outline=col, width=lw, fill=None)
    for k in (0.14, 0.27, 0.40):
        hw = s * 0.17 * math.sqrt(max(0.0, 1 - ((k - 0.27) / 0.29) ** 2))
        draw.line([cx - hw, cy + s * k, cx + hw, cy + s * k], fill=col, width=lw)
    draw.ellipse([cx - s * 0.15, cy - s * 0.30, cx + s * 0.15, cy + s * 0.02], fill=col)
    draw.ellipse([cx - s * 0.10, cy - s * 0.46, cx + s * 0.10, cy - s * 0.26], fill=col)
    # antennae
    draw.line([cx - s * 0.04, cy - s * 0.44, cx - s * 0.16, cy - s * 0.60], fill=col, width=lw)
    draw.line([cx + s * 0.04, cy - s * 0.44, cx + s * 0.16, cy - s * 0.60], fill=col, width=lw)


def fbm(h, w, octaves=5, seed=0, base=8):
    """Cheap fractal value noise in [0,1] (bilinear upsampled random grids)."""
    rng = np.random.RandomState(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.rand(max(2, n * h // max(h, w) + 2), max(2, n * w // max(h, w) + 2)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += amp * np.asarray(im, np.float32) / 255.0
        tot += amp
        amp *= 0.5
    return out / tot


def make_label(path=os.path.join(TEX, "label.png"), W=2400, H=1000):
    # paper base with mottling + fibres
    n = fbm(H, W, 6, seed=3, base=6)
    fine = np.random.RandomState(5).rand(H, W).astype(np.float32)
    base = np.array(CREAM, np.float32)[None, None, :] * (0.955 + 0.06 * n[..., None]) * (0.985 + 0.03 * fine[..., None])
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = random.Random(7)
    for _ in range(900):  # paper fibres
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        a, L = rng.uniform(0, math.pi), rng.uniform(15, 70)
        c = rng.choice([(250, 244, 230, 70), (200, 186, 160, 60)])
        d.line([x, y, x + math.cos(a) * L, y + math.sin(a) * L], fill=c, width=1)
    # print
    draw_bee(d, W / 2, H * 0.185, 120, BROWN + (255,))
    f_big = font(300, 650)
    draw_tracked(d, (W / 2, H * 0.275), "NECTARA", f_big, BROWN + (255,), tracking=34)
    f_small = font(104, 520)
    # lining numerals (lnum) so "500 g" reads like the reference label
    d.text((W / 2, H * 0.665), "Raw Wildflower Honey \u00b7 500 g", font=f_small, fill=BROWN + (255,),
           anchor="ma", features=["lnum"])
    # slight ink softness so it reads as print, not vector
    img = img.filter(ImageFilter.GaussianBlur(0.7))
    # torn alpha edge: noisy inset border
    edge = fbm(H, W, 6, seed=11, base=24)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.minimum.reduce([xx, W - 1 - xx, yy, H - 1 - yy])
    thr = 26 + 44 * edge
    alpha = np.clip((dist - thr) / 2.5, 0, 1)
    rgb = np.asarray(img, np.float32)[..., :3]
    # torn fibre rim: lighter + rougher just inside the tear
    rim = np.clip(1 - (dist - thr) / 16.0, 0, 1)[..., None]
    rgb = rgb * (1 - 0.6 * rim) + np.array([252, 248, 238], np.float32) * 0.6 * rim
    out = np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)
    return path


def make_meadow(path=os.path.join(TEX, "meadow.png"), W=1024, H=1024):
    """Soft, already out-of-focus meadow: warm sky, green field, white/violet/yellow flower bokeh."""
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    sky = np.array([255, 246, 214], np.float32)
    far = np.array([196, 214, 120], np.float32)
    near = np.array([70, 118, 44], np.float32)
    t = np.clip((yy - 0.42) / 0.58, 0, 1)
    col = np.where(yy[..., None] < 0.42,
                   sky[None, None, :] * (1 - (yy[..., None] / 0.42) * 0.25) + far[None, None, :] * (yy[..., None] / 0.42) * 0.25,
                   far[None, None, :] * (1 - t[..., None]) + near[None, None, :] * t[..., None])
    col = np.repeat(col, W, axis=1)
    n = fbm(H, W, 5, seed=21, base=10)[..., None]
    col = col * (0.85 + 0.3 * n)
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(4)
    for _ in range(260):
        y = rng.uniform(0.45, 1.0)
        x = rng.uniform(0, 1)
        r = 3 + 22 * (y - 0.42) ** 1.5
        c = rng.choice([(255, 255, 250), (255, 255, 250), (205, 170, 235), (255, 214, 90)])
        d.ellipse([x * W - r, y * H - r, x * W + r, y * H + r], fill=c + (rng.randint(150, 235),))
    # sun bloom, top centre
    sun = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(sun).ellipse([W * 0.36, H * 0.02, W * 0.64, H * 0.30], fill=(255, 240, 200))
    sun = sun.filter(ImageFilter.GaussianBlur(70))
    img = img.filter(ImageFilter.GaussianBlur(5))
    arr = np.clip(np.asarray(img, np.float32) + np.asarray(sun, np.float32) * 0.9, 0, 255).astype(np.uint8)
    Image.fromarray(arr).save(path)
    return path


if __name__ == "__main__":
    print(make_label())
    print(make_meadow())
