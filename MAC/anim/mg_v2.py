"""MAC ENERGY motion-graphics layer v2 (Phase 5): text lanes, beat-timed kinetic type, title-safe.

Copy (client-approved, no VO, no health/caffeine/sugar claims):
  01 / TASTE   Ice-cold citrus
  02 / FINISH  Electric orange finish
  BREAK / THROUGH   (THROUGH lands on the launch, f1050 = grid beat 49)
  Break the Barrier.   (packshot)
  MAC ENERGY  ·  Coming soon   (end card)

Music grid: 128 BPM, beat 0 = the drop at f361, one beat = 14.0625 frames. Every word lands on a beat.
Kinetic vocabulary (one per element, nothing bounces):
  * mask rise  - each word rises out of its own clip box (expo-out, 9 f), staggered one word per beat
  * rule draw  - 3 px peach rule draws left to right (12 f)
  * slam       - big headline, 4 f scale 1.06 -> 1.0 with alpha snap, on the beat frame
  * break line - a thin barrier line; THROUGH punches up through it and the line splits apart
  * tracking settle - end-card lockup letters close from +14 to +5 units of tracking
  * exit       - masks drop the words back out (6 f) or a fast fade (8 f)
Layout: every block sits inside the 80 % title-safe box (10 % margins); 16:9 and 9:16 have their own lanes.
Units: u = short side / 1080, so 16:9 and 9:16 share sizes.
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FONT_HEAD = os.path.join(ROOT, "assets", "fonts", "Michroma-Regular.ttf")
FONT_LABEL = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FONT_SUB = "/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf"

FPS, NF = 30, 1800
BEAT_F = 30 * 60 / 128

CREAM = (255, 244, 234)
PEACH = (250, 164, 136)
PEACH_LT = (255, 220, 186)
ESPRESSO = (43, 31, 27)


def beat(k):
    return int(round(361 + k * BEAT_F))


def expo_out(t):
    t = min(max(t, 0.0), 1.0)
    return 1.0 if t >= 1 else 1 - 2 ** (-10 * t)


def cubic_in(t):
    t = min(max(t, 0.0), 1.0)
    return t ** 3


# --------------------------------------------------------------------------------------------- the spec
# tone: "dark" = cream text over a mid/dark lane, "light" = espresso text over a light lane (fixed per block, no flicker)
# Tones below are the ones measured on the lanes (scripts/make_mg_board.py): shot 8 light, shots 9/12/13 mid-dark.
# can_front: the assembler lays the can matte back over this block (the can flies in front of THROUGH).
SPEC = [
    dict(id="claim1", kind="claim", t_in=beat(34), t_out=beat(38) - 2, tone="light",
         label="01 / TASTE", words=[("Ice-cold", beat(34), None), ("citrus", beat(35), None)], rule=beat(36)),
    dict(id="claim2", kind="claim", t_in=beat(40), t_out=beat(44) - 2, tone="light",
         label="02 / FINISH",
         words=[("Electric", beat(40), None), ("orange", beat(41), "accent"), ("finish", beat(42), None)],
         rule=beat(43)),
    dict(id="break", kind="break", t_in=beat(48), t_out=beat(54), tone="dark", can_front=True,
         words=[("BREAK", beat(48), None), ("THROUGH", beat(49), "accent")], line=beat(48) + 4),
    dict(id="tagline", kind="tagline", t_in=beat(88), t_out=1708, tone="dark",
         words=[("Break", beat(88), None), ("the", beat(89), None), ("Barrier.", beat(90), None)], scrim=0.42),
    dict(id="endcard", kind="end", t_in=beat(96), t_out=NF + 1, tone="dark",
         words=[("MAC ENERGY", beat(96), None), ("Coming soon", beat(98), "accent")], rule=beat(97)),
]

# Lanes: anchor (x, y) as fractions of the frame and alignment, per aspect. y = baseline of the first line block centre.
LANES = {
    "16x9": dict(claim1=(0.10, 0.36, "l"), claim2=(0.10, 0.36, "l"), brk=(0.90, 0.24, "r"),
                 tagline=(0.10, 0.84, "l"), endcard=(0.10, 0.45, "l")),
    "9x16": dict(claim1=(0.10, 0.16, "l"), claim2=(0.10, 0.16, "l"), brk=(0.10, 0.70, "l"),
                 tagline=(0.10, 0.76, "l"), endcard=(0.50, 0.74, "m")),
}


class MG:
    def __init__(self, W, H, vertical=False, tones=None):
        self.W, self.H, self.v = W, H, vertical
        self.u = (W if vertical else H) / 1080
        self.lanes = LANES["9x16" if vertical else "16x9"]
        self.tones = tones or {}
        u = self.u
        self.f_label = ImageFont.truetype(FONT_LABEL, int(24 * u))
        self.f_claim = ImageFont.truetype(FONT_HEAD, int((72 if not vertical else 68) * u))
        self.f_slam = ImageFont.truetype(FONT_HEAD, int((96 if not vertical else 100) * u))
        self.f_tag = ImageFont.truetype(FONT_HEAD, int((58 if not vertical else 56) * u))
        self.f_end = ImageFont.truetype(FONT_HEAD, int((72 if not vertical else 64) * u))
        self.f_sub = ImageFont.truetype(FONT_SUB, int((48 if not vertical else 46) * u))
        self._cache = {}

    # ---------------------------------------------------------------- helpers
    def _col(self, blk, role):
        tone = self.tones.get(blk["id"], blk["tone"])
        if role == "accent":
            if blk["id"] == "endcard" and tone == "dark":
                return PEACH_LT
            return PEACH if tone == "dark" else (226, 120, 84)     # deeper peach on light lanes for contrast
        if role == "label":
            return PEACH_LT if tone == "dark" else (150, 96, 74)
        return CREAM if tone == "dark" else ESPRESSO

    def _word_img(self, text, font, fill, tracking):
        key = (text, id(font), fill, round(tracking, 2))
        if key in self._cache:
            return self._cache[key]
        asc, desc = font.getmetrics()
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        widths = [d0.textlength(c, font=font) for c in text]
        w = int(math.ceil(sum(widths) + tracking * max(len(text) - 1, 0))) + 4
        h = asc + desc + 4
        im = Image.new("RGBA", (w, h), fill + (0,))
        d = ImageDraw.Draw(im)
        x = 2
        for c, cw in zip(text, widths):
            d.text((x, 2), c, font=font, fill=fill + (255,))
            x += cw + tracking
        self._cache[key] = (im, asc)
        return im, asc

    def _mask_rise(self, layer, img, x, y_base, asc, t, out_t=0.0):
        """Word rises out of a clip box whose bottom sits at the descender line; out_t drops it back down."""
        w, h = img.size
        top = int(y_base - asc - 2)
        k = expo_out(t)
        dy = (1 - k) * h * 0.95 + cubic_in(out_t) * h * 0.95
        if k <= 0.001 or out_t >= 1:
            return
        clip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        clip.alpha_composite(img, (0, int(round(dy))) if dy < h else (0, h - 1))
        layer.alpha_composite(clip, (int(x), top))

    def _rule(self, layer, x, y, length, t, col, alpha=1.0, thick=3):
        L = length * expo_out(t)
        if L < 1:
            return
        d = ImageDraw.Draw(layer)
        d.rectangle([x, y, x + L, y + thick * self.u], fill=col + (int(255 * alpha),))

    def _anchor(self, key):
        fx, fy, al = self.lanes[key]
        return fx * self.W, fy * self.H, al

    # ---------------------------------------------------------------- blocks
    def _claim(self, layer, blk, f):
        u = self.u
        x, y, _ = self._anchor(blk["id"])
        out_t = (f - (blk["t_out"] - 6)) / 6.0 if f >= blk["t_out"] - 6 else 0.0
        # eyebrow label
        lab, la = self._word_img(blk["label"], self.f_label, self._col(blk, "label"), 6 * u)
        self._mask_rise(layer, lab, x, y - 74 * u, la, (f - blk["t_in"] + 3) / 9.0, out_t)
        lh = 92 * u
        if self.v:                                   # vertical: one word per line, all words stacked
            rows = [[w] for w in blk["words"]]
        else:
            rows = [blk["words"]] if blk["id"] == "claim1" else [[w] for w in blk["words"]]   # claim2 stacked: clears the can
        yy = y
        for row in rows:
            xx = x
            for text, fin, role in row:
                img, asc = self._word_img(text, self.f_claim, self._col(blk, role), 1.5 * u)
                self._mask_rise(layer, img, xx, yy, asc, (f - fin) / 9.0, out_t)
                xx += img.size[0] + 22 * u
            yy += lh
        if blk.get("rule"):
            a = 1 - cubic_in(out_t)
            self._rule(layer, x + 2 * u, yy - lh + 34 * u, 120 * u, (f - blk["rule"]) / 12.0, PEACH, a)

    def _break(self, layer, blk, f):
        u = self.u
        x, y, al = self._anchor("brk")
        fade = 1.0 - min(max((f - (blk["t_out"] - 8)) / 8.0, 0), 1)
        (w1, f1, r1), (w2, f2, r2) = blk["words"]
        lh = 128 * u
        # BREAK: slam on its beat
        if f >= f1:
            k = expo_out((f - f1) / 4.0)
            img, asc = self._word_img(w1, self.f_slam, self._col(blk, r1), 4 * u)
            s = 1.06 - 0.06 * k
            im2 = img.resize((max(1, int(img.size[0] * s)), max(1, int(img.size[1] * s))), Image.LANCZOS)
            a = np.asarray(im2).copy(); a[:, :, 3] = (a[:, :, 3] * min(1.0, (f - f1 + 1) / 2.0) * fade).astype(np.uint8)
            im2 = Image.fromarray(a)
            bx = x if al == "l" else x - im2.size[0]
            layer.alpha_composite(im2, (int(bx), int(y - asc * s)))
        # barrier line under BREAK, splits when THROUGH punches through
        ly = y + 46 * u
        full = 520 * u if not self.v else 640 * u
        if al == "r":
            x = x - full
        if f >= blk["line"]:
            dt = expo_out((f - blk["line"]) / 8.0)
            if f < f2:
                self._rule(layer, x, ly, full, (f - blk["line"]) / 8.0, PEACH, fade, thick=3)
            else:
                sp = expo_out((f - f2) / 7.0)
                gap = (90 + 260 * sp) * u
                mid = x + full * 0.42
                d = ImageDraw.Draw(layer)
                col = PEACH + (int(255 * fade * (1 - 0.6 * sp)),)
                d.rectangle([x - 40 * u * sp, ly, mid - gap / 2, ly + 3 * u], fill=col)
                d.rectangle([mid + gap / 2, ly, x + full + 40 * u * sp, ly + 3 * u], fill=col)
        # THROUGH: rises from below the line up through it (no clip above: it breaks the barrier)
        if f >= f2:
            k = expo_out((f - f2) / 6.0)
            img, asc = self._word_img(w2, self.f_slam, self._col(blk, r2), 4 * u)
            yb = y + lh + (1 - k) * 70 * u
            a = np.asarray(img).copy(); a[:, :, 3] = (a[:, :, 3] * min(1.0, (f - f2 + 1) / 2.0) * fade).astype(np.uint8)
            tx = x if al == "l" else x + full - img.size[0]
            layer.alpha_composite(Image.fromarray(a), (int(tx), int(yb - asc)))

    def _tagline(self, layer, blk, f):
        u = self.u
        x, y, _ = self._anchor("tagline")
        fade = 1.0 - min(max((f - (blk["t_out"] - 8)) / 8.0, 0), 1)
        xx = x
        rows = [blk["words"]] if not self.v else [blk["words"][:2], blk["words"][2:]]
        yy = y
        for row in rows:
            xx = x
            for text, fin, role in row:
                img, asc = self._word_img(text, self.f_tag, self._col(blk, role), 2 * u)
                if fade < 1:
                    a = np.asarray(img).copy(); a[:, :, 3] = (a[:, :, 3] * fade).astype(np.uint8); img = Image.fromarray(a)
                self._mask_rise(layer, img, xx, yy, asc, (f - fin) / 9.0)
                xx += img.size[0] + 20 * u
            yy += 70 * u

    def _end(self, layer, blk, f):
        u = self.u
        x, y, al = self._anchor("endcard")
        (w1, f1, _), (w2, f2, r2) = blk["words"]
        if f >= f1:
            k = expo_out((f - f1) / 20.0)
            tr = (14 - 9 * k) * u
            img, asc = self._word_img(w1, self.f_end, self._col(blk, None), tr)
            a = np.asarray(img).copy(); a[:, :, 3] = (a[:, :, 3] * expo_out((f - f1) / 8.0)).astype(np.uint8)
            img = Image.fromarray(a)
            xx = x if al == "l" else x - img.size[0] / 2
            layer.alpha_composite(img, (int(xx), int(y - asc)))
        rl = 100 * u
        rx = x if al == "l" else x - rl / 2
        self._rule(layer, rx, y + 40 * u, rl, (f - blk["rule"]) / 12.0, PEACH)
        img, asc = self._word_img(w2, self.f_sub, self._col(blk, r2), 3 * u)
        xx = x if al == "l" else x - img.size[0] / 2
        self._mask_rise(layer, img, xx, y + 104 * u, asc, (f - f2) / 9.0)

    # ---------------------------------------------------------------- public
    def layer(self, f):
        L = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        for blk in SPEC:
            if not (blk["t_in"] - 4 <= f < blk["t_out"]):
                continue
            {"claim": self._claim, "break": self._break, "tagline": self._tagline, "end": self._end}[blk["kind"]](L, blk, f)
        return L

    def active(self, f):
        return [b["id"] for b in SPEC if b["t_in"] <= f < b["t_out"]]

    def _scrim(self, im, f):
        """Soft warm-dark gradient under a block that sits on a busy lane (bottom 30 %), faded with the block."""
        for blk in SPEC:
            amt = blk.get("scrim")
            if not amt or not (blk["t_in"] - 4 <= f < blk["t_out"]):
                continue
            k = expo_out((f - blk["t_in"] + 4) / 12.0) * (1 - min(max((f - (blk["t_out"] - 8)) / 8.0, 0), 1))
            H, W = self.H, self.W
            y0 = int(H * (0.62 if not self.v else 0.60))
            g = np.clip((np.arange(H - y0) / (H - y0)) ** 1.4, 0, 1) * amt * k
            a = np.zeros((H, W), np.float32); a[y0:, :] = g[:, None]
            s = Image.new("RGBA", (W, H), (34, 24, 20, 0)); s.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
            im = im.convert("RGBA"); im.alpha_composite(s); im = im.convert("RGB")
        return im

    def draw(self, im, f):
        im = self._scrim(im, f)
        L = self.layer(f)
        if L.getbbox() is None:
            return im
        u = self.u
        a = np.asarray(L)[:, :, 3].astype(np.float32)
        # soft contact shadow: warm dark under cream text; a light halo under espresso text
        rgb = np.asarray(L)[:, :, :3].astype(np.float32).mean(axis=2)
        dark_txt = (rgb < 128) & (a > 0)
        a_dark = np.where(dark_txt, a, 0); a_light = np.where(~dark_txt, a, 0)
        out = im.convert("RGBA")
        for amt, col, src, blur in ((0.38, (40, 28, 24), a_light, 7), (0.30, (255, 246, 238), a_dark, 9)):
            if src.max() == 0:
                continue
            sh = Image.fromarray((src * amt).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur * u))
            s = Image.new("RGBA", out.size, col + (0,)); s.putalpha(sh)
            out.alpha_composite(s, (int(2 * u), int(3 * u)) if col[0] < 128 else (0, 0))
        out.alpha_composite(L)
        return out.convert("RGB")


def safe_guides(im, vertical=False):
    W, H = im.size
    d = ImageDraw.Draw(im, "RGBA")
    u = (W if vertical else H) / 1080
    for frac, col in ((0.05, (90, 170, 255, 150)), (0.10, (255, 150, 80, 170))):
        d.rectangle([W * frac, H * frac, W * (1 - frac), H * (1 - frac)], outline=col, width=max(1, int(2 * u)))
    if vertical:                                     # social UI zones (top bar, caption + buttons)
        d.rectangle([0, 0, W, H * 0.08], fill=(255, 0, 80, 40))
        d.rectangle([0, H * 0.82, W, H], fill=(255, 0, 80, 40))
        d.rectangle([W * 0.86, H * 0.45, W, H * 0.82], fill=(255, 0, 80, 40))
    return im
