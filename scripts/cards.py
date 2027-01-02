"""Mia's message cards for part A: texts, timing, textures and motion. Used by render_cards.py and comp_part_a.py."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFont
N = 120; K = 2.0                                               # texture pixels per output pixel
GREEN, INK, GREY, PAPER = (22, 138, 76), (24, 30, 28), (96, 106, 102), (250, 249, 245)
F = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
#        frame, text, time, size (w, h) in output px when in front, scale of type
MSG = [dict(f=12, text="Where are you?", time="10:08", w=640, h=160, px=62),
       dict(f=36, text="What time will you get here?", time="10:09", w=880, h=160, px=61),
       dict(f=60, text="How much longer??", time="10:10", w=730, h=160, px=62),
       dict(f=86, text="YOU'RE LATE.", time="10:10", w=876, h=344, px=124)]
RAD = 40; OUT = 105                                            # corner radius, first exit frame
def texture(k):
    m = MSG[k]; big = k == 3; W, H = int(m["w"]*K), int(m["h"]*K); im = Image.new("RGB", (W, H), GREEN); d = ImageDraw.Draw(im); b = int(6*K)
    if not big: d.rounded_rectangle((b, b, W-b, H-b), int((RAD-6)*K), fill=PAPER)
    nm = 62 if not big else 84; pad = int((34 if not big else 52)*K); fn, ft, fm = (ImageFont.truetype(F % s, int(p*K)) for s, p in (("Bold", nm), ("Medium", nm), ("ExtraBold" if big else "SemiBold", m["px"])))
    c1, c2, c3 = ((255,)*3, (205, 236, 218), (255,)*3) if big else (GREEN, GREY, INK); cap = .727
    y1 = int((.27 if not big else .27)*H + cap*nm*K/2); y2 = int((.70 if not big else .68)*H + cap*m["px"]*K/2)
    d.text((pad, y1), "Mia", font=fn, fill=c1, anchor="ls"); d.text((W-pad, y1), m["time"], font=ft, fill=c2, anchor="rs")
    avail = W - 2*pad; tw = d.textlength(m["text"], font=fm)
    if tw > avail: fm = ImageFont.truetype(F % ("ExtraBold" if big else "SemiBold"), int(m["px"]*K*avail/tw)); print(k, "text shrunk to", round(m["px"]*avail/tw, 1), "px")
    d.text((pad, y2), m["text"], font=fm, fill=c3, anchor="ls"); return im
# ---- motion: where each card's centre is (output px), how big (1 = front size) and how far back
def herm(t, ks):
    x, y = np.array(ks, float).T; t = np.clip(t, x[0], x[-1]); d = np.gradient(y, x); d[0] = d[-1] = 0; i = min(np.searchsorted(x, t, "right") - 1, len(x) - 2); h = x[i+1] - x[i]; u = (t - x[i])/h
    return (2*u**3-3*u**2+1)*y[i] + (u**3-2*u**2+u)*h*d[i] + (-2*u**3+3*u**2)*y[i+1] + (u**3-u**2)*h*d[i+1]
SPR = [(0, 0), (.15, .08), (.35, .33), (.55, .70), (.77, 1.03), (.89, .994), (1, 1)]
spring = lambda f, f0: herm((f - f0)/12., SPR)
#          slot after 0, 1, 2 newer cards (y, scale, metres from lens); the big card pushes everything further up and back
SLOT = [(680, 1., .330), (508, .955, .345), (344, .91, .360)]; PUSH = {0: (314, .80, .420), 1: (370, .81, .405), 2: (428, .82, .390)}
START = (478, 1590)                                            # middle of the phone screen
def state(k, f):
    """-> None or dict(x, y, s, d, lay, rx, ry, rz): lay 1 = flat on the phone, 0 = facing the camera"""
    m = MSG[k]; f0 = m["f"]
    if f < f0: return None
    seq = [(f0, (590, 1., .300) if k == 3 else SLOT[0])]
    for j in range(k+1, 4): seq.append((MSG[j]["f"], PUSH[k] if j == 3 else SLOT[j-k]))
    y, s, d = seq[0][1]
    for g, q in seq[1:]:
        u = spring(f - 1.5, g) if f > g else 0; y, s, d = (a + (b - a)*u for a, b in zip((y, s, d), q))
    x = 540.; u = spring(f, f0); lay = np.clip(1 - u/.55, 0, 1)**1.3; k_ = min(u, 1)
    if f < f0 + 12:                                           # out of the screen, round the right side of the clock, up to the stack
        P = [np.array(START, float), np.array([930., 1560]), np.array([1010., 700]), np.array([x, y])]; b = [(1-k_)**3, 3*k_*(1-k_)**2, 3*k_**2*(1-k_), k_**3]; p = sum(a*c for a, c in zip(b, P)) + max(u - 1, 0)*3*(P[3] - P[2])*.35
        s *= .13 + .87*np.clip((u - .05)/.95, 0, 1.03)**3; d = .47 + (d - .47)*min(u, 1)**.8; x, y = p
    e = np.clip((f - (OUT + [0, 1, 2, 4][k]))/9., 0, 1)        # leave upwards, oldest first
    y -= 1150*e**2.4; w = f*.085 + k*1.7; return dict(x=x, y=y, s=s, d=d, lay=lay, gone=e >= 1, rx=-13 + 1.1*np.sin(w) - 22*e, ry=12*(1 - .25*(k == 3)) + 1.2*np.cos(w*.8), rz=[-1.1, .8, -.7, -1.6][k] + 9*lay)
def pulse(f):
    """screen light 0..1: on in 2 frames, fades over about 18"""
    return max([0.] + [min((f - m["f"] + 1)/2., 1)*np.exp(-max(f - m["f"] - 3, 0)/6.5)*np.clip((m["f"] + 30 - f)/12., 0, 1)*(1.25 if k == 3 else 1) for k, m in enumerate(MSG) if f >= m["f"]])
def shake(f):
    for k, m in enumerate(MSG):
        t = f - m["f"]
        if 0 <= t < 10: a = (2. if k == 3 else 1.5)*(1 - t/10.)**.6; return a*[1, -1][t % 2], .45*a*[1, 1, -1, -1][t % 4]
    return 0., 0.
zoom = lambda f: 1.04 - .04*(.5 - .5*np.cos(np.pi*min(f/120., 1)))
if __name__ == "__main__":
    os.makedirs("frames/a/cards", exist_ok=True)
    for k in range(4): texture(k).save(f"frames/a/cards/card{k}.png")
