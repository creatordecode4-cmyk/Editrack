"""Finish: grade every frame, animate all on-screen text, fades, then encode H.264 with the soundtrack.
usage: python 07_comp.py <frames_root> <W> <H> <mix.wav> <out.mp4> [--guide] [--crf 17] [--only 3:20,40 out_dir] [--range a-b]
<frames_root> holds S1..S8 and the lens wipes from 09_wipes.py (W_honey, W_leaf). --only and --range help checking: --range writes just those film frames, without sound.
--guide burns a small TEMP VO line at the top left (animatic only). Missing in-between frames are blended from their neighbours."""
import sys, os, math, subprocess, argparse
from functools import lru_cache
from multiprocessing import Pool
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); F = HERE+"/fonts/Poppins-%d.ttf"
AMBER, WHITE, YEL = np.array((232, 146, 12.)), np.array((255, 250, 242.)), np.array((255, 217, 15.)); LEN = [120, 150, 150, 150, 180, 120, 180, 150]
ap = argparse.ArgumentParser(); [ap.add_argument(x) for x in ("root", "W", "H", "mix", "out")]; ap.add_argument("--guide", action="store_true"); ap.add_argument("--crf", default="17"); ap.add_argument("--only"); ap.add_argument("--range"); A = ap.parse_args(); W, H = int(A.W), int(A.H); u = H/1080; M = .06*W
_f = {}
def font(w, px): return _f.setdefault((w, round(px)), ImageFont.truetype(F % w, round(px)))
def ease(x): x = min(1, max(0, x)); return 1-(1-x)**3
def smoother(x): x = min(1, max(0, x)); return x**3*(x*(6*x-15)+10)
def sm(x, a, b): x = min(1, max(0, (x-a)/(b-a))); return x*x*(3-2*x)
yy, xx = np.mgrid[0:H, 0:W]; VIG = (1-.20*np.clip(np.hypot((xx-W/2)/(W/2), (yy-H/2)/(H/2))-.55, 0, 1)**1.6)[..., None].astype(np.float32); CARD = (np.clip(1-np.arange(W)/(W*.58), 0, 1)**.8*.42)[None, :, None].astype(np.float32)

GUIDE = ["Is boond ko zara dhyaan se dekhiye.", "Isme ek poora jungle band hai.", "Woh jungle, jahan raja dikhta kam hai, mehsoos zyada hota hai.", "Phool anek. Shahad ek.", "Pahaad, jungle, aur woh haath jo ise ikattha karte hain.", "Sthaniya madhumakkhi paalakon se.", "Kachcha shahad. Upar se koi cheeni nahi.", "KIWI Kisan Window. Jungle se ghar tak."]


def grade(im, seed):
    a = np.asarray(im, np.float32)/255; q = im.resize((W//4, H//4), Image.BILINEAR); hi = Image.fromarray((np.clip(np.asarray(q, np.float32)/255-.72, 0, 1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(H*.0055)).resize((W, H), Image.BICUBIC)
    a = (a+np.asarray(hi, np.float32)/255*.55)*VIG; return a+np.random.default_rng(seed).normal(0, .0045, (H, W, 1)).astype(np.float32)


def measure(s, f, tr=0): return sum(f.getlength(c)+tr for c in s)-tr if tr else f.getlength(s)
def word(buf, x, y, s, f, tr, alpha, heat, shadow=.6, base=WHITE):
    """One word on float RGB. heat 1 = glowing amber, 0 = settled base colour. Only a cropped box is touched."""
    if alpha <= .004: return
    w = measure(s, f, tr); p = int(60*u)+4; x0, y0 = int(x)-p, int(y-f.size*1.1)-p; bw, bh = int(w)+2*p+2, int(f.size*1.5)+2*p; L = Image.new("L", (bw, bh), 0); d = ImageDraw.Draw(L); cx, cy = x-x0, y-y0
    if tr:
        for ch in s: d.text((cx, cy), ch, font=f, fill=255, anchor="ls"); cx += f.getlength(ch)+tr
    else: d.text((cx, cy), s, font=f, fill=255, anchor="ls")
    B = lambda r: np.asarray(L.filter(ImageFilter.GaussianBlur(r*u)), np.float32)[..., None]/255
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0+bw), min(H, y0+bh)
    if X1 <= X0 or Y1 <= Y0: return
    c = (slice(Y0-y0, Y1-y0), slice(X0-x0, X1-x0)); t = buf[Y0:Y1, X0:X1]; t *= 1-np.minimum(1, B(10)[c]*1.6)*shadow*alpha
    if heat > .01: t += (np.minimum(1, B(22)[c]*1.3)*.75+B(7)[c]*.55)*(AMBER/255).astype(np.float32)*heat*alpha
    m = np.asarray(L, np.float32)[..., None][c]/255*alpha; col = (base*(1-heat*.75)+AMBER*heat*.75)/255; t *= 1-m; t += m*col.astype(np.float32)


def bar(buf, x, y, w, h, a, col=AMBER):
    if w < .5 or a <= 0: return
    x0, x1, y0, y1 = int(round(x)), int(round(x+w)), int(round(y)), int(round(y+max(1, h))); t = buf[y0:y1, x0:x1]; t *= 1-a; t += (col/255*a).astype(np.float32)


def words(buf, f, t0, items, slide=70, gap=7, hold_heat=14):
    """items: (x, y, text, font, tracking, colour). Slides in from the right, one word at a time (9 frames, ease-out); newest word glows amber, then settles."""
    for i, (x, y, s, fo, tr, col) in enumerate(items):
        k = (f-t0-i*gap)/9; e = ease(k)
        if k > 0: word(buf, x+(1-e)*slide*u, y, s, fo, tr, min(1, k*1.6)*OUT, 1-sm(f, t0+i*gap+9, t0+i*gap+9+hold_heat), base=col)


OUT = 1.0
def split(x, y, s, f, tr, col=WHITE):
    r = []
    for w in s.split(" "): r.append((x, y, w, f, tr, col)); x += measure(w+" ", f, tr)+tr
    return r


def kicker(buf, f, t0, t1, num, s, x, y):
    global OUT
    OUT = 1-sm(f, t1, t1+10); fo, fn, tr = font(600, 40*u), font(500, 26*u), 3.2*u
    if x is None: x = W-M-measure(s, fo, tr)
    k = ease((f-t0)/9)
    if f > t0: word(buf, x+(1-k)*50*u, y-52*u, num+" /", fn, 3*u, k*OUT, 0, base=AMBER)
    words(buf, f, t0+5, split(x, y, s, fo, tr)); bar(buf, x, y+20*u, 64*u*ease((f-t0-12)/12), 3*u, OUT); OUT = 1.0


def finish(s, f, im):
    global OUT
    b = grade(im, s*1000+f).copy()
    if s == 3: kicker(b, f, 20, 132, "01", "JIM CORBETT", None, H*.885)
    if s == 4: kicker(b, f, 66, 138, "02", "MULTI-FLORAL", None, H*.60)
    if s == 6: kicker(b, f, 14, 78, "03", "LOCAL BEEKEEPERS", M, H*.60)
    if s == 7:
        OUT = 1-sm(f, 164, 176); fo = font(600, 44*u); x = W-M-measure("No added sugar", fo, u); y = .17*H; sep = x-34*u; a = split(sep-34*u-measure("Raw", fo, u), y, "Raw", fo, u)
        words(b, f, 66, a, gap=8); words(b, f, 80, split(x, y, "No added sugar", fo, u), gap=8); h = 42*u*ease((f-76)/10); bar(b, sep-u, y-36*u+(42*u-h)/2, 3*u, h, OUT*(f > 76)); OUT = 1.0
    if s == 8:
        b *= 1-CARD*sm(f, 0, 24); y = .36*H; L = [(8, split(M, y, "KIWI Kisan Window", font(700, 74*u), 0)), (40, split(M, y+112*u, "Organic Jim Corbett Forest Honey", font(500, 40*u), 0, YEL)), (68, split(M, y+180*u, "500 g - Rs 499", font(600, 40*u), 0)), (88, split(M, y+250*u, "kiwikisanwindow.com", font(400, 32*u), .5*u))]
        for i, (t0, it) in enumerate(L): words(b, f, t0, it, slide=0, gap=6 if i < 1 else 4, hold_heat=22 if i < 1 else 12)
        bar(b, M+3*u, y+34*u, 107*u*ease((f-26)/14), 4*u, 1.0)
    if A.guide: word(b, 14*u*1.5, 40*u, "TEMP VO: "+GUIDE[s-1], font(400, 25*u), 0, .8, 0)
    g = 1.0
    if s == 1: g = sm(f, 0, 22)
    if s == 8: g = 1-sm(f, 134, 148)
    return Image.fromarray((np.clip(b*g, 0, 1)*255).astype(np.uint8))


def load(s, f):
    p = lambda i: f"{A.root}/S{s}/f{i:04d}.png"; g = lambda i: Image.open(p(i)).convert("RGB").resize((W, H), Image.LANCZOS)
    if os.path.exists(p(f)): return g(f)
    a = next((i for i in range(f, -1, -1) if os.path.exists(p(i))), None); b = next((i for i in range(f, LEN[s-1]) if os.path.exists(p(i))), None)
    if a is None or b is None: return g(a if b is None else b)
    return Image.blend(g(a), g(b), (f-a)/(b-a))


def calm(s, f, im):
    """Shot 3: tone down honey glints that flash for one frame only (brighter than anything within 4 px in the frames before and after)."""
    n = [f"{A.root}/S3/f{i:04d}.png" for i in (f-1, f+1)]
    if s != 3 or not all(map(os.path.exists, n)): return im
    m = np.maximum(*[np.asarray(load(3, i).filter(ImageFilter.MaxFilter(9)), np.int16) for i in (f-1, f+1)])
    return Image.fromarray(np.minimum(np.asarray(im, np.int16), m+12).astype(np.uint8))


# ------------------------------------------------------------------------------------------------ transitions: every cut is carried by a movement
CUT = np.cumsum([0]+LEN)                                      # first film frame of each shot
@lru_cache(12)
def shot(s, f): f = min(LEN[s-1]-1, max(0, f)); return np.asarray(finish(s, f, calm(s, f, load(s, f))), np.float32)/255
def warp(im, zoom=1.0, dx=0.0, dy=0.0, cx=.5, cy=.5, edge=cv2.BORDER_REFLECT_101):
    """Zoom about (cx, cy) and slide by (dx, dy) in picture widths / heights. Edges mirror, so no border ever shows."""
    M = np.float32([[1/zoom, 0, cx*W-(cx*W+dx*W)/zoom], [0, 1/zoom, cy*H-(cy*H+dy*H)/zoom]]); return cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=edge)
def path_blur(fn, a, b, px):
    """Average fn(q) over the open shutter, q from a to b. px = travel in pixels, sets the number of samples."""
    n = int(min(28, max(1, px/5))); return fn((a+b)/2) if n < 2 else sum(fn(a+(b-a)*(i+.5)/n) for i in range(n))/n


def t_drop(i):
    """1 -> 2: the camera goes through the drop. The comb is seen inside it, bent like in a glass bead, and the drop opens over the whole frame."""
    k = i-CUT[1]; q = max(0, k+1)/6; a, b = warp(shot(1, i), 1+.5*q*q, 0, 0, .5, .50), shot(2, k); R = (.300 if k < -8 else .300+.0062*(k+8) if k < -1 else .343+.60*q**1.7)*W*(.93 if k < 0 else 1)
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); ux, uy = (X-.5*W)/R, (Y-.50*H)/R; d = np.sqrt(ux*ux+uy*uy); g = 1-sm(k, -2, 6); bend = 1+g*.55*np.clip(d, 0, 1.2)**3
    b = cv2.remap(b, np.float32(.5*W+ux*bend*(R*(1-g)+.60*W*g)), np.float32(.5*H+uy*bend*(R*(1-g)+.60*W*g)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101); m = np.clip((1.02-d)/.30, 0, 1)[..., None]; m = m*m*(3-2*m); m = m*sm(k, -13, -3) if k < 4 else np.maximum(m, sm(k, 3, 7)); return a*(1-m)+b*m


def pan(A_, B_, k, a, b, axis, soft=.16):
    """A real camera swing: both pictures lie side by side (B left of / above A), the frame slides from A to B and the shutter smears it. Nothing is mirrored."""
    N = W if axis else H; e = lambda x: smoother((x-a)/(b-a)); n = max(2, int(soft*N*2*math.sqrt(e(k)*(1-e(k))))); m = np.linspace(0, 1, n, dtype=np.float32); m = m*m*(3-2*m); A_, B_ = (A_, B_) if axis else (A_.transpose(1, 0, 2), B_.transpose(1, 0, 2))
    S = np.concatenate([B_[:, :N-n], B_[:, N-n:]*(1-m[None, :, None])+A_[:, :n]*m[None, :, None], A_[:, n:]], 1); L = S.shape[1]-N                           # the two pictures melt together over a soft seam
    p0, p1 = (1-e(k-.45))*L, (1-e(k+.45))*L; c = np.concatenate([np.zeros((S.shape[0], 1, 3), np.float64), np.cumsum(S, 1, dtype=np.float64)], 1)
    w = max(1., abs(p1-p0)); x0 = np.clip(np.arange(N)+(p0+p1)/2-w/2+.5, 0, S.shape[1]); x1 = np.clip(x0+w, 0, S.shape[1])                                      # exact box blur along the swing, so no ghost copies
    def at(x): i = np.minimum(x.astype(int), S.shape[1]-1); f = (x-i)[None, :, None]; return c[:, i]*(1-f)+c[:, i+1]*f
    if w < 1.5: x = np.arange(N)+(p0+p1)/2; i = np.minimum(x.astype(int), S.shape[1]-2); f = (x-i)[None, :, None]; r = S[:, i]*(1-f)+S[:, i+1]*f
    else: r = (at(x1)-at(x0))/np.maximum(1e-6, x1-x0)[None, :, None]
    r = r.astype(np.float32); return r if axis else r.transpose(1, 0, 2)
def t_whip(i):
    """2 -> 3: the bee shoots off to the left, the camera whips after her and lands on the stripes."""
    k = i-CUT[2]; return pan(shot(2, min(149, LEN[1]+k)), shot(3, max(0, k)), k, -6, 8, 1)


rng_ = np.random.default_rng(4); BL = [(x+rng_.uniform(-.02, .02), rng_.uniform(-.22, .22), rng_.uniform(.75, 1.25), rng_.uniform(0, 6.3)) for x in np.linspace(-.08, 1.08, 13)]
def t_stripes(i):
    """3 -> 4: tiger stripes of shadow thicken until the frame is black, then thin out on the first jar shot. The deep hit sits on the cut."""
    k = i-CUT[3]; im = shot(3, LEN[2]+k) if k < 0 else shot(4, k); g = sm(k, -14, 0) if k < 0 else 1-sm(k, 0, 12); y, x = np.mgrid[0:H//2, 0:W//2].astype(np.float32); y = y/(H//2); x = x/(W//2)+.010*k; D = np.zeros_like(x)
    for c, lean, wd, ph in BL:
        for wrap in (-1.16, 0, 1.16):
            e = c+wrap+lean*(y-.5)+.016*np.sin(y*7+ph)+.007*np.sin(y*19+ph*2); w = wd*(.058*g*(.55+.45*np.sin(y*np.pi+ph*.3)**2)+.028*max(0, g-.6)*2.5); D = np.maximum(D, np.clip((w-np.abs(x-e))/(.006+.012*(1-g))+.5, 0, 1)*(g > .01))
    D = cv2.GaussianBlur(D, (0, 0), 2.2*u*2); D = cv2.resize(D, (W, H))[..., None]; return im*(1-D*min(1, g*3)*.995)*(1-sm(g, .88, 1))


def t_push(i):
    """4 -> 5: one push-in that starts in shot 4 and ends in shot 5, the jar stays under the lens."""
    k = i-CUT[4]; Z, cx, cy, dx, dy = 1.24, .447, .98, .053, -.055; e = lambda x: smoother((x+11)/20)                     # these numbers lay the jar of shot 4 exactly on the jar of shot 5
    A_ = path_blur(lambda q: warp(shot(4, LEN[3]+k), 1+(Z-1)*e(q), dx*e(q), dy*e(q), cx, cy), k-.5, k+.5, (e(k+.5)-e(k-.5))*W*.12) if k < 3 else 0
    def inv(q): r = 1-e(q); z = 1/(1+(Z-1)*r); return warp(shot(5, max(0, k)), z, -dx*r*z, -dy*r*z, cx+dx, cy+dy, cv2.BORDER_REPLICATE)
    m = sm(k, -5, 2); return A_*(1-m)+(path_blur(inv, k-.5, k+.5, (e(k+.5)-e(k-.5))*W*.12)*m if k > -5 else 0)


ramp = lambda n: np.clip(np.minimum(np.arange(n)+.5, n-np.arange(n)-.5)/(.12*n), 0, 1).astype(np.float32); EDGE = np.minimum(ramp(H)[:, None], ramp(W)[None])[..., None]; TILT = (1.165, .447, .394, .187, .46)
def glide(A_, B_, k, a, b, Z, cx, cy, dx, dy):
    """One move across the cut: the jar of A_ is carried onto the jar of B_ (zoom Z, slide dx, dy) while one melts into the other. Outside its own picture each shot lends to the other."""
    e = lambda x: smoother((x-a)/(b-a)); C, R = cv2.BORDER_CONSTANT, cv2.BORDER_REPLICATE
    def at(q):
        s = e(q); z = 1+(Z-1)*s; fa, fb = (z, dx*s, dy*s, cx, cy), (z/Z, -dx*(1-s), -dy*(1-s), cx+dx, cy+dy); m = sm(s, .22, .78)
        va, vb = [v*v*(3-2*v) for v in (1-(1-warp(EDGE, *fa, C)[..., None])*min(1, s*9), 1-(1-warp(EDGE, *fb, C)[..., None])*min(1, (1-s)*9))]
        r = m*vb+(1-m)*(1-va); return warp(A_, *fa, R)*(1-r)+warp(B_, *fb, R)*r
    if e(k) <= 0: return A_
    return B_ if e(k) >= 1 else path_blur(at, k-.45, k+.45, 2.2*abs(e(k+.45)-e(k-.45))*max(abs(dx)*W, abs(dy)*H))
def t_tilt(i):
    """5 -> 6: the camera flicks up from the label to the neck, the lid is already on its way down."""
    k = i-CUT[5]; return glide(shot(5, min(LEN[4]-1, LEN[4]+k)), shot(6, max(0, k)), k, -8, 9, *TILT)


def wipe(kind, f, blur=0):
    im = cv2.imread(f"{A.root}/W_{kind}/f{f:04d}.png", cv2.IMREAD_UNCHANGED); im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32)/255; a = im[..., 3:]; c = im[..., 2::-1]*a; q = np.concatenate([c, a], 2); return cv2.GaussianBlur(q, (0, 0), blur*u) if blur else q


def t_honey(i):
    """6 -> 7: a wave of honey runs across the lens and leaves the forest behind it."""
    k = i-CUT[6]; q = wipe("honey", k+15); al = q[..., 3:]; im = shot(6, LEN[5]+k) if k < 0 else shot(7, k)
    g = cv2.GaussianBlur(al[..., 0], (0, 0), 30*u); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=5); X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); s = 11*u
    im = cv2.remap(im, np.float32(X+gx*s), np.float32(Y+gy*s), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101); sh = cv2.GaussianBlur(al[..., 0], (0, 0), 26*u)[..., None]; return im*(1-.45*sh*(1-al))*(1-al)+q[..., :3]


def t_leaf(i):
    """7 -> 8: the camera slides past sal leaves close to the lens, from the hero set-up to the end card."""
    k = i-CUT[7]; q = wipe("leaf", k+15, 9); al = q[..., 3:]; o = (lambda x: .10*max(0, (x+15)/15)**2) if k < 0 else (lambda x: -.10*max(0, 1-(x+1)/18)**3); im = warp(shot(7, LEN[6]+k) if k < 0 else shot(8, k), 1, o(k)); return im*(1-al)+q[..., :3]*np.float32((.80, .92, .70))


TR = [(1, -13, 7, t_drop), (2, -6, 9, t_whip), (3, -14, 14, t_stripes), (4, -11, 11, t_push), (5, -8, 10, t_tilt), (6, -15, 14, t_honey), (7, -15, 14, t_leaf)]
def film(i):
    for c, a, b, fn in TR:
        if a <= i-CUT[c] <= b: return (np.clip(fn(i), 0, 1)*255).astype(np.uint8).tobytes()
    s = int(np.searchsorted(CUT, i, "right")); f = i-CUT[s-1]; return finish(s, f, calm(s, f, load(s, f))).tobytes()


if __name__ == "__main__":
    if A.only:
        os.makedirs(A.out, exist_ok=True)
        for q in A.only.split(";"): s, fs = q.split(":"); [finish(int(s), int(f), calm(int(s), int(f), load(int(s), int(f)))).save(f"{A.out}/S{s}_{int(f):03d}.png") for f in fs.split(",")]
        sys.exit()
    r0, r1 = map(int, A.range.split("-")) if A.range else (0, int(CUT[-1])-1); snd = [] if A.range else ["-i", A.mix]; cv2.setNumThreads(1)
    e = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-", *snd, "-c:v", "libx264", "-preset", "slow", "-crf", A.crf, "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-vf", "scale=out_color_matrix=bt709:out_range=tv", *([] if A.range else ["-c:a", "aac", "-b:a", "256k", "-t", "40"]), "-movflags", "+faststart", A.out], stdin=subprocess.PIPE)
    with Pool(4) as P:
        for b in P.imap(film, range(r0, r1+1), chunksize=6): e.stdin.write(b)
    e.stdin.close(); sys.exit(e.wait())
