"""Finish stills: light bloom, vignette, grain, then all on-screen text (never Blender text).
usage: python 04_text.py <clean_dir> <out_dir>"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, OUT = sys.argv[1:3]; F = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fonts")
AMBER, WHITE, YEL = (232, 146, 12), (255, 250, 242), (255, 217, 15)
def font(w, px): return ImageFont.truetype(f"{F}/Poppins-{w}.ttf", px)
def grade(im, seed):
    a = np.asarray(im, np.float32)/255; h, w = a.shape[:2]
    hi = Image.fromarray((np.clip(a-.72, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(h*.022)); a = a+np.asarray(hi, np.float32)/255*.55
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x-w/2)/(w/2), (y-h/2)/(h/2)); a *= (1-.20*np.clip(r-.55, 0, 1)**1.6)[..., None]
    a += np.random.default_rng(seed).normal(0, .0045, (h, w, 1)); return Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8))
def width(s, f, tr): return sum(f.getlength(c)+tr for c in s)-tr
def text(im, xy, s, f, col, tr=0, glow=None, shadow=.55):
    def lay(c):
        L = Image.new("RGBA", im.size, (*c, 0)); d = ImageDraw.Draw(L); x = xy[0]
        if tr == 0: d.text(xy, s, font=f, fill=(*c, 255), anchor="ls")
        else:
            for ch in s: d.text((x, xy[1]), ch, font=f, fill=(*c, 255), anchor="ls"); x += f.getlength(ch)+tr
        return L
    b = im.convert("RGBA"); u = im.size[1]/1080
    if shadow:
        s1 = lay((0, 0, 0)).filter(ImageFilter.GaussianBlur(10*u)); s1.putalpha(s1.getchannel("A").point(lambda v: int(min(255, v*1.6)*shadow))); b = Image.alpha_composite(b, s1)
    if glow:
        for r, k in ((22, .9), (8, .55)):
            g = lay(glow).filter(ImageFilter.GaussianBlur(r*u)); g.putalpha(g.getchannel("A").point(lambda v: int(min(255, v*k*1.5)))); b = Image.alpha_composite(b, g)
    return Image.alpha_composite(b, lay(col)).convert("RGB")
def line(im, x0, y, x1, col, t): ImageDraw.Draw(im).rectangle([x0, y, x1, y+max(1, t)], fill=col); return im
def kicker(im, num, words, x, y):
    u = im.size[1]/1080; f = font(600, round(40*u)); fn = font(500, round(26*u)); tr = 3.2*u
    im = text(im, (x, y-52*u), num+" /", fn, AMBER, 3*u); im = text(im, (x, y), words, f, WHITE, tr); return line(im, x, y+20*u, x+64*u, AMBER, round(3*u))
for s in range(1, 9):
    p = f"{SRC}/S{s}.png"
    if not os.path.exists(p): continue
    im = grade(Image.open(p).convert("RGB"), s); W, H = im.size; u = H/1080; m = .06*W
    if s == 3: im = kicker(im, "01", "JIM CORBETT", W-m-width("JIM CORBETT", font(600, round(40*u)), 3.2*u), H-.115*H)
    if s == 4: im = kicker(im, "02", "MULTI-FLORAL", W-m-width("MULTI-FLORAL", font(600, round(40*u)), 3.2*u), .60*H)
    if s == 6: im = kicker(im, "03", "LOCAL BEEKEEPERS", m, .60*H)
    if s == 7:
        f = font(600, round(44*u)); a, b = "Raw", "No added sugar"; x = W-m-width(b, f, 1*u); y = .30*H
        sep = x-34*u; im = text(im, (sep-34*u-width(a, f, u), y), a, f, WHITE, u, shadow=.8); im = text(im, (x, y), b, f, WHITE, u, shadow=.8)
        ImageDraw.Draw(im).rectangle([sep-1*u, y-36*u, sep+2*u, y+6*u], fill=AMBER)
    if s == 8:
        g = np.clip(1-np.arange(W)/(W*.58), 0, 1)**.8*.42; im = Image.fromarray((np.asarray(im)*(1-g[None, :, None])).astype(np.uint8))      # calm dark side for the card
        y = .36*H; im = text(im, (m, y), "KIWI Kisan Window", font(700, round(74*u)), WHITE, 0, glow=AMBER); line(im, m+3*u, y+34*u, m+110*u, AMBER, round(4*u))
        im = text(im, (m, y+112*u), "Organic Jim Corbett Forest Honey", font(500, round(40*u)), YEL); im = text(im, (m, y+180*u), "500 g - Rs 499", font(600, round(40*u)), WHITE)
        im = text(im, (m, y+250*u), "kiwikisanwindow.com", font(400, round(32*u)), WHITE, .5*u)
    os.makedirs(OUT, exist_ok=True); im.save(f"{OUT}/S{s}.png")
