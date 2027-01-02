"""Generate the phone textures into models/textures (all original, no logos)."""
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = "models/textures/"
rng = np.random.default_rng(7)

def pnoise(h, w, sy, sx):
    """Tileable gaussian-filtered noise, unit variance. sy/sx = blur in px."""
    f = np.fft.fft2(rng.standard_normal((h, w)))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.fftfreq(w)[None]
    n = np.fft.ifft2(f * np.exp(-2 * np.pi**2 * ((fy * sy)**2 + (fx * sx)**2))).real
    return (n - n.mean()) / n.std()

def save(name, a): cv2.imwrite(OUT + name, np.clip(a * 255, 0, 255).astype(np.uint8))

def orm(name, rough, metal):
    """glTF packing: G = roughness, B = metallic (OpenCV is BGR)."""
    save(name, np.dstack([np.full_like(rough, metal), rough, np.ones_like(rough)]))

def brushed():
    h, w = 512, 2048                       # tile = 12 mm x 60 mm
    n = .6 * pnoise(h, w, .7, 260) + .4 * pnoise(h, w, 1.8, 420) + .15 * pnoise(h, w, .5, 40)
    orm("titanium_orm.png", .35 + .035 * n, 1.0)
    gy = (np.roll(n, -1, 0) - np.roll(n, 1, 0)) * .5
    nx, ny = np.zeros_like(n), -gy * .05
    l = np.sqrt(nx**2 + ny**2 + 1)
    save("titanium_normal.png", np.dstack([1 / l, ny / l, nx / l]) * .5 + .5)

def fingerprints():
    w, h = 1420, 2940                      # 20 px per mm
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = .035 + .010 * np.clip(pnoise(h, w, 120, 90), -1, 2)
    for cx, cy, ang, s, a in [(.70, .70, 25, 1, .11), (.60, .80, 12, 1.05, .08), (.28, .60, -20, .95, .07),
                              (.78, .36, 35, .9, .06), (.35, .87, -8, 1, .08)]:
        t = np.radians(ang); dx, dy = xx - cx * w, yy - cy * h
        u = (dx * np.cos(t) + dy * np.sin(t)) / (150 * s); v = (-dx * np.sin(t) + dy * np.cos(t)) / (200 * s)
        d = np.sqrt(u**2 + v**2)
        warp = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 30)
        warp /= warp.std()
        ridges = .5 + .5 * np.sin(2 * np.pi * (np.sqrt((u * 1.1)**2 + (v + .25)**2) * 15 + .35 * warp))
        mask = np.clip((1 - d) * 1.8, 0, 1) * np.clip(.80 + .18 * warp, 0, 1)
        r += 1.7 * a * mask * (.25 + .75 * ridges)
    save("glass_rough.png", np.dstack([np.zeros_like(r), r, np.ones_like(r)]))

def lockscreen():
    W, H = 1290, 2812
    y, x = np.mgrid[0:H, 0:W].astype(np.float32); y /= H; x /= W
    top, bot = np.array([27, 40, 60.]), np.array([15, 23, 37.])
    g = top + (bot - top) * y[..., None]
    glow = np.exp(-(((x - .5) / .75)**2 + ((y - 1.02) / .30)**2))[..., None]
    g = g + glow * np.array([0x1A, 0x51, 0x94]) * .22      # shoe-blue accent
    g += rng.normal(0, .8, g.shape)                         # dither, no banding
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf", 350)
    d.text((W / 2, 640), "10:10", font=f, fill=(238, 243, 250, 255), anchor="mm")
    c, cy = W / 2, 345                                      # plain padlock
    d.arc((c - 23, cy - 52, c + 23, cy + 4), 180, 360, fill=(238, 243, 250, 255), width=8)
    d.line((c - 19.5, cy - 24, c - 19.5, cy), fill=(238, 243, 250, 255), width=8)
    d.line((c + 19.5, cy - 24, c + 19.5, cy), fill=(238, 243, 250, 255), width=8)
    d.rounded_rectangle((c - 34, cy - 4, c + 34, cy + 46), 11, fill=(238, 243, 250, 255))
    im.convert("RGB").save(OUT + "lockscreen.png")

brushed(); fingerprints(); lockscreen()
