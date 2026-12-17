"""Phase 5 MG design board: type spec, beat timeline, 16:9 and 9:16 key frames rendered with anim/mg_v2.py.

python3 scripts/make_mg_board.py <stills_dir> <out.png>
Stills are 960x540 shot renders named sNN_fFFFF.png (picture only; the board upsamples to 1920x1080, draws the MG
at full size, then scales down, so text is drawn exactly as the assembler will draw it).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "anim"))
import mg_v2 as M  # noqa: E402

SD, OUT = sys.argv[1], sys.argv[2]
SHOT_OF = [(1, 0), (2, 90), (3, 210), (4, 300), (5, 360), (6, 480), (7, 660), (8, 810), (9, 990), (10, 1200),
           (11, 1410), (12, 1590), (13, 1710)]


def shot(f):
    s = 1
    for n, a in SHOT_OF:
        if f >= a:
            s = n
    return s


def still(f):
    p = os.path.join(SD, f"s{shot(f):02d}_f{f:04d}.png")
    return Image.open(p).convert("RGB").resize((1920, 1080), Image.LANCZOS)


def vcrop(im):                      # 9:16 centre crop of the 16:9 frame (mock only; final 9:16 gets its own cameras)
    W, H = im.size
    w = int(H * 9 / 16)
    return im.crop(((W - w) // 2, 0, (W - w) // 2 + w, H)).resize((1080, 1920), Image.LANCZOS)


# ---- tones: measure each block's lane on its stills, espresso text if the lane is light
LANE_FR = {"claim1": [870, 892], "claim2": [926, 955], "break": [1036, 1050, 1056, 1095],
           "tagline": [1615, 1640, 1680], "endcard": [1725, 1745, 1799]}
LANE_KEY = {"claim1": "claim1", "claim2": "claim2", "break": "brk", "tagline": "tagline", "endcard": "endcard"}
tones, report = {}, []
for bid, frs in LANE_FR.items():
    fx, fy, al = M.LANES["16x9"][LANE_KEY[bid]]
    lum = []
    for f in frs:
        a = np.asarray(still(f), np.float32) / 255
        x0 = int(fx * 1920) if al == "l" else int(fx * 1920 - 400)
        y0, y1 = int(fy * 1080 - 140), int(fy * 1080 + 200)
        reg = a[max(0, y0):y1, x0:x0 + 760]
        lum.append(float((reg @ np.array([0.2126, 0.7152, 0.0722])).mean()))
    m = float(np.mean(lum))
    tones[bid] = "light" if m > 0.55 else "dark"
    report.append(f"{bid}: lane luma {m:.2f} -> {'espresso' if tones[bid] == 'light' else 'cream'} text")
print("\n".join(report))

KEY_H = [(870, "01 TASTE  f870"), (955, "02 FINISH  f955"), (1036, "BREAK  f1036 (beat 48)"),
         (1056, "THROUGH  f1056 (launch beat 49 = f1050)"), (1095, "hold  f1095"), (1640, "tagline  f1640"),
         (1745, "end card  f1745"), (1799, "last frame  f1799")]
KEY_V = [(870, "01 TASTE"), (955, "02 FINISH"), (1056, "BREAK THROUGH"), (1640, "tagline"), (1745, "end card"),
         (1799, "last frame")]

mgH = M.MG(1920, 1080, False, tones)
mgV = M.MG(1080, 1920, True, tones)

BG = (18, 17, 20)
TW = 2400
board_h = 3200
B = Image.new("RGB", (TW, board_h), BG)
d = ImageDraw.Draw(B)
fH = ImageFont.truetype(M.FONT_HEAD, 34)
fL = ImageFont.truetype(M.FONT_LABEL, 20)
fS = ImageFont.truetype(M.FONT_LABEL, 17)
d.text((40, 28), "MAC ENERGY  ·  Phase 5  ·  Motion-graphics design board", font=fH, fill=M.CREAM)
d.text((40, 76), "Text lanes inside 80 % title safe (orange box) · every word on the 128 BPM grid (beat 0 = drop f361) · "
                 "no VO · taste lines only", font=fL, fill=(190, 180, 172))

# ---- A. type + colour spec
y = 130
d.text((40, y), "A  TYPE + COLOUR", font=fL, fill=M.PEACH)
spec = Image.new("RGB", (TW - 80, 300), (232, 222, 212))
sd = ImageDraw.Draw(spec)
sd.text((30, 30), "Ice-cold citrus", font=ImageFont.truetype(M.FONT_HEAD, 60), fill=M.ESPRESSO)
sd.text((30, 110), "Michroma  ·  headlines, claims, BREAK / THROUGH, tagline, MAC ENERGY", font=fL, fill=(90, 70, 60))
sd.text((30, 160), "01 / TASTE", font=ImageFont.truetype(M.FONT_LABEL, 24), fill=(150, 96, 74))
sd.text((200, 160), "Coming soon", font=ImageFont.truetype(M.FONT_SUB, 40), fill=(226, 120, 84))
sd.text((30, 220), "Inter SemiBold (labels, tracked caps)  ·  Inter Display Medium (sub line)", font=fL, fill=(90, 70, 60))
sw = [("Espresso text", M.ESPRESSO), ("Cream text", M.CREAM), ("Peach accent", M.PEACH),
      ("Deep peach (on light)", (226, 120, 84)), ("Label clay", (150, 96, 74)), ("Peach light", M.PEACH_LT)]
for i, (n, c) in enumerate(sw):
    x = 1240 + (i % 3) * 360
    yy = 30 + (i // 3) * 130
    sd.rectangle([x, yy, x + 90, yy + 90], fill=c, outline=(120, 110, 100))
    sd.text((x + 104, yy + 20), n, font=fS, fill=(60, 50, 45))
    sd.text((x + 104, yy + 50), "#%02X%02X%02X" % c, font=fS, fill=(60, 50, 45))
B.paste(spec, (40, y + 34))

# ---- B. timeline
y = 500
d.text((40, y), "B  TIMELINE  (60 s · 1800 f · shots, beats, text events)", font=fL, fill=M.PEACH)
x0, x1, ty = 40, TW - 40, y + 50
fx = lambda f: x0 + (x1 - x0) * f / 1800
for n, a in SHOT_OF:
    b = dict(SHOT_OF).get(n + 1, 1800)
    d.rectangle([fx(a), ty, fx(b) - 2, ty + 40], fill=(48, 44, 46) if n % 2 else (62, 57, 58))
    d.text((fx(a) + 6, ty + 10), f"S{n}", font=fS, fill=(210, 200, 190))
k = 0
while M.beat(k) < 1800:
    xb = fx(M.beat(k))
    d.line([xb, ty + 44, xb, ty + (58 if k % 4 == 0 else 50)], fill=(120, 112, 108), width=1)
    k += 1
k = -1
while M.beat(k) > 0:
    xb = fx(M.beat(k)); d.line([xb, ty + 44, xb, ty + 50], fill=(80, 76, 74)); k -= 1
ev_y = ty + 72
for i, blk in enumerate(M.SPEC):
    row = ev_y + (i % 2) * 52
    d.rectangle([fx(blk["t_in"]), row, fx(min(blk["t_out"], 1800)), row + 36], fill=(110, 62, 46))
    for w, fin, _ in blk["words"]:
        d.line([fx(fin), row - 4, fx(fin), row + 40], fill=M.PEACH, width=3)
    lab = f'{blk["id"]}  f{blk["t_in"]}–{min(blk["t_out"], 1800)}'
    d.text((fx(blk["t_in"]) + 6, row + 8), lab, font=fS, fill=M.CREAM)
d.text((x0, ev_y + 116), "peach ticks = word-in frames (on beats) · S9 launch f1050 = beat 49 = THROUGH · end card f1711 = beat 96 (final hit)",
       font=fS, fill=(170, 160, 152))

# ---- C. 16:9 key frames
y = ev_y + 170
d.text((40, y), "C  16:9 KEY FRAMES  (picture = current 960x540 stills, pre-grade; MG drawn by mg_v2 at 1920x1080)",
       font=fL, fill=M.PEACH)
cw, ch = 570, 321
for i, (f, lab) in enumerate(KEY_H):
    im = mgH.draw(still(f), f)
    im = M.safe_guides(im)
    x = 40 + (i % 4) * (cw + 14)
    yy = y + 40 + (i // 4) * (ch + 46)
    B.paste(im.resize((cw, ch), Image.LANCZOS), (x, yy))
    d.text((x, yy + ch + 8), lab, font=fS, fill=(210, 200, 190))

# ---- D. 9:16 key frames (mock on a centre crop)
y = y + 40 + 2 * (ch + 46) + 20
d.text((40, y), "D  9:16 KEY FRAMES  (centre-crop mock; pink = social-app UI zones to keep clear)", font=fL,
       fill=M.PEACH)
vw, vh = 360, 640
for i, (f, lab) in enumerate(KEY_V):
    im = mgV.draw(vcrop(still(f)), f)
    im = M.safe_guides(im, True)
    x = 40 + i * (vw + 34)
    B.paste(im.resize((vw, vh), Image.LANCZOS), (x, y + 40))
    d.text((x, y + 40 + vh + 8), f"{lab}  f{f}", font=fS, fill=(210, 200, 190))
yend = y + 40 + vh + 50
d.text((40, yend), "Tones measured on each lane: " + " · ".join(report), font=fS, fill=(170, 160, 152))
B = B.crop((0, 0, TW, yend + 50))
B.save(OUT)
print("BOARD", OUT, B.size)
