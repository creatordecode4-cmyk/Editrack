"""Post-FX on the rendered frames with OpenCV (no re-render needed):
star matte (/cam-star-reveal), whip blur + light leak (/cam-whip-spin, /cam-light-leak),
/cam-punch-cut on every hard cut (zoom, zoom blur, RGB split, soft flash), end-card text, final fade.

  python3 postfx.py [src=anim] [--review]     -> out/<src>/post/f_0000.png  (+ out/<src>/review/ with burn-in)
"""
import os, sys, json, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import animate as an, camera_moves as cm
from camera_moves import s5

INTER = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
BLUE = np.array([1.0, 0.36, 0.106], np.float32)          # #1B5CFF as BGR
VIOLET = np.array([1.0, 0.235, 0.54], np.float32)        # #8A3CFF
LEAK_A = np.array([0.275, 0.55, 1.0], np.float32)        # warm orange #FF8C46
LEAK_B = np.array([0.16, 0.20, 1.0], np.float32)         # red-orange
TAGLINE = 'FEEL EVERY PLAY.'


def screen(a, b): return 1.0 - (1.0 - a) * (1.0 - b)


def zoom(img, z, shift=(0, 0)):
    h, w = img.shape[:2]
    M = np.float32([[z, 0, (1 - z) * w / 2 + shift[0]], [0, z, (1 - z) * h / 2 + shift[1]]])
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def zoom_blur(img, z0, z1, n=7):
    return sum(zoom(img, z0 + (z1 - z0) * i / (n - 1)) for i in range(n)) / n


def rgb_split(img, px):
    if px < 0.3: return img
    out = img.copy(); out[..., 2] = zoom(img, 1.0, (-px, 0))[..., 2]; out[..., 0] = zoom(img, 1.0, (px, 0))[..., 0]
    return out


class Post:
    def __init__(self, src='anim'):
        self.dir = os.path.join(HERE, 'out', src)
        im = cv2.imread(os.path.join(self.dir, 'black', 'f_0000.png')); self.h, self.w = im.shape[:2]; self.k = self.w / 1920.0
        self._text = None

    def load(self, layer, f):
        im = cv2.imread(os.path.join(self.dir, layer, 'f_%04d.png' % f))
        if im is None: raise FileNotFoundError('%s frame %d is not rendered' % (layer, f))
        return im.astype(np.float32) / 255.0

    def meta(self, layer, f):
        with open(os.path.join(self.dir, layer, 'f_%04d.json' % f)) as fh: return json.load(fh)

    # ---- /cam-star-reveal
    def star(self, f):
        a, b = an.STAR; A, B = self.load('black', f), self.load('white', f)
        m = self.meta('black', f); cx, cy = m['barR'][0] * self.w, m['barR'][1] * self.h
        far = max(math.hypot(cx - x, cy - y) for x in (0, self.w) for y in (0, self.h))
        R = 2.9 * far * s5((f - a) / (b - a)) ** 1.25 + 0.5          # 2.9x: the concave star must still cover the corners at u = 1
        M = cm.star_mask(self.w, self.h, cx, cy, R, np)
        out = A * (1 - M[..., None]) + B * M[..., None]
        soft = cv2.GaussianBlur(M, (0, 0), 12 * self.k + 0.6)          # edge glow, 12 px at 1080p
        edge = np.clip(4 * soft * (1 - soft), 0, 1)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        t = np.clip(np.hypot(xx - cx, yy - cy) / (0.6 * far), 0, 1)[..., None]     # blue at the light bar -> violet outwards
        glow = edge[..., None] * (BLUE * (1 - t) + VIOLET * t) * 1.25 + (edge ** 4)[..., None] * 0.55
        burst = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * (28 * self.k + 6) ** 2))[..., None] * BLUE * 1.2 * (1 - s5((f - a) / 14.0))
        return screen(out, np.clip(glow + burst, 0, 1))

    def base(self, f):
        if f < an.STAR[0]: return self.load('black', f)
        if f < an.STAR[1]: return self.star(f)
        if f < 480: return self.load('white', f)
        return self.load('red', f)

    # ---- /cam-whip-spin + /cam-light-leak
    def whip(self, im, f):
        a, b = an.WHIP; u = (f - a) / (b - a)
        if not 0 <= u <= 1: return im
        L = int(round(min(40.0, 60.0 * math.sin(math.pi * u)) * self.k))
        if L >= 2: im = cv2.blur(im, (L, 1))
        env = math.sin(math.pi * u) ** 1.2
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        lx = (-0.25 + 1.5 * u) * self.w; ly = (0.42 + 0.1 * math.sin(3 * u)) * self.h
        blob = np.exp(-(((xx - lx) / (0.34 * self.w)) ** 2 + ((yy - ly) / (0.62 * self.h)) ** 2))[..., None]
        streak = np.exp(-(((xx - lx * 0.8) / (0.6 * self.w)) ** 2 + ((yy - 0.3 * self.h) / (0.09 * self.h)) ** 2))[..., None]
        leak = (blob * (LEAK_A * (1 - u) + LEAK_B * u) + 0.5 * streak * LEAK_A) * 0.75 * env
        return screen(im, np.clip(leak, 0, 1))

    # ---- /cam-punch-cut
    def punch(self, im, f):
        for c in an.CUTS:
            d = f - c
            if d == -2: im = zoom_blur(im, 1.0, 1.02)
            elif d == -1: im = zoom_blur(im, 1.02, 1.05)
            elif 0 <= d < 7:
                z = 1.08 - 0.08 * cm.ease_out((d + 1) / 7.0, 3.0)
                zn = 1.08 - 0.08 * cm.ease_out((d + 2) / 7.0, 3.0)
                im = zoom_blur(im, z, zn) if d < 4 else zoom(im, z)
                im = rgb_split(im, 9.0 * self.k * (1 - d / 7.0) ** 1.5)
                if d < 2: im = screen(im, np.float32([1.0, 0.92, 0.86]) * (0.30, 0.12)[d])
        return im

    # ---- end card
    def text_layer(self):
        if self._text is None:
            S = 3; W, H = self.w * S, self.h * S
            im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
            size = int(H * 0.066); font = ImageFont.truetype(INTER, size); track = size * 0.20
            widths = [d.textlength(ch, font=font) for ch in TAGLINE]; total = sum(widths) + track * (len(TAGLINE) - 1)
            if total > 0.52 * W:                       # never wider than the plate's safe area (plate = 65 % of the frame)
                sc = 0.52 * W / total; size = int(size * sc); font = ImageFont.truetype(INTER, size); track = size * 0.20
                widths = [d.textlength(ch, font=font) for ch in TAGLINE]; total = sum(widths) + track * (len(TAGLINE) - 1)
            x = (W - total) / 2; y = H * 0.475
            for ch, wd in zip(TAGLINE, widths):
                d.text((x, y), ch, font=font, fill=255, anchor='lm'); x += wd + track
            slot = Image.new('L', (W, H), 0); ds = ImageDraw.Draw(slot)                 # empty brand slot (placeholder, no logo)
            sw, sh = 0.15 * W, 0.062 * H; cx, cy = W / 2, H * 0.612
            ds.rounded_rectangle((cx - sw / 2, cy - sh / 2, cx + sw / 2, cy + sh / 2), radius=sh * 0.3, outline=255, width=max(2, S))
            f2 = ImageFont.truetype(INTER, int(H * 0.021)); lab = 'YOUR BRAND'; tw = sum(ds.textlength(c, font=f2) for c in lab) + f2.size * 0.25 * (len(lab) - 1)
            x = cx - tw / 2
            for c in lab:
                ds.text((x, cy), c, font=f2, fill=150, anchor='lm'); x += ds.textlength(c, font=f2) + f2.size * 0.25
            small = lambda i: np.asarray(i.resize((self.w, self.h), Image.LANCZOS), np.float32) / 255.0
            self._text = (small(im), small(slot))
        return self._text

    def endcard(self, im, f):
        if f < 840: return im
        txt, slot = self.text_layer(); p = an.pulse(f)
        a = s5((f - 846) / 16.0); a2 = s5((f - 856) / 16.0)
        glow = cv2.GaussianBlur(txt, (0, 0), 14 * self.k + 0.8)
        col = np.float32([0.96, 0.937, 0.929])                                             # #EDEFF5
        im = screen(im, (glow[..., None] * BLUE * (0.55 + 0.6 * p)) * a)
        im = im * (1 - txt[..., None] * a) + col * txt[..., None] * a
        im = im * (1 - slot[..., None] * a2 * 0.55) + np.float32([1.0, 0.72, 0.55]) * slot[..., None] * a2 * 0.55
        return im

    def frame(self, f):
        im = self.base(f)
        im = self.whip(im, f); im = self.punch(im, f); im = self.endcard(im, f)
        im = im * (1 - s5((f - 880) / 19.0))                                               # last heartbeat at 0:29, then fade
        return np.clip(im, 0, 1)


def burn(im, f):
    """review burn-in: timecode, frame, the active /cam-* command and a pulse meter."""
    h, w = im.shape[:2]; pil = Image.fromarray(cv2.cvtColor((im * 255).astype(np.uint8), cv2.COLOR_BGR2RGB)); d = ImageDraw.Draw(pil)
    font = ImageFont.truetype(INTER, max(10, h // 30))
    cmd = next((c for a, b, c in an.PLAN if a <= f < b), '')
    d.text((8, h - 8), '%d:%05.2f  f%03d   %s' % (f // 1800, (f % 1800) / 30.0, f, cmd), font=font, fill=(255, 255, 255), anchor='lb', stroke_width=2, stroke_fill=(0, 0, 0))
    p = min(an.pulse(f) / 1.6, 1.0); x0, y0 = w - 14, h - 10
    d.rectangle((x0, y0 - 60, x0 + 6, y0), outline=(255, 255, 255)); d.rectangle((x0, y0 - 60 * p, x0 + 6, y0), fill=(60, 120, 255))
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR).astype(np.float32) / 255.0


def main():
    src = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else 'anim'
    review = '--review' in sys.argv
    P = Post(src); out = os.path.join(P.dir, 'post'); os.makedirs(out, exist_ok=True)
    rev = os.path.join(P.dir, 'review'); os.makedirs(rev, exist_ok=True)
    for f in range(an.NF):
        im = P.frame(f)
        cv2.imwrite(os.path.join(out, 'f_%04d.png' % f), (im * 255 + 0.5).astype(np.uint8))
        if review: cv2.imwrite(os.path.join(rev, 'f_%04d.png' % f), (burn(im, f) * 255 + 0.5).astype(np.uint8))
    print('post-FX done:', out)


if __name__ == '__main__':
    main()
