"""Part C, output frames 225-374 (local 0-149): freeze at source 3.5 s, Sam's introduction in comic-book style -> renders/part1/####.png
Graphics move on twos, Sam and the camera move smoothly. Usage: comp_part_c.py FRAMES (output numbers). Needs cut_sam.py and comic_art.py first."""
import os, sys, cv2, numpy as np
A0, N = 225, 150; W, H = 1080, 1920; D = "frames/c/art/"
hexc = lambda s: np.array([int(s[i:i+2], 16) for i in (5, 3, 1)], np.float32)/255; BLUE, NAVY, SKY, YEL, AMB, PAPER, INK = map(hexc, ("#1A5194", "#10284D", "#8DB6DF", "#F8C63F", "#EFA52B", "#FBF4E2", "#0E1526"))
orig = cv2.imread("renders/table/0105.png").astype(np.float32)/255; clean = cv2.imread("frames/c/clean.png").astype(np.float32)/255; sam = np.load("frames/c/sam.npy")
G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s); E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1)); cl = lambda x: np.clip(x, 0, 1); ss = lambda x: (lambda t: t*t*(3 - 2*t))(cl(x)); eo = lambda x: 1 - (1 - cl(x))**3
sm_ = cl((G(sam[..., 3], 3.2) - .53)*2.6 + .5); k_ = cl((np.arange(H)[:, None] - 775)/50.).astype(np.float32); sam[..., 3] = sam[..., 3]*(1 - k_) + sm_*k_      # below the hair: one smooth edge
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# ---- print look
def screen(h, w, cell, ang, ox=0., oy=0.):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); c, s = np.cos(np.radians(ang)), np.sin(np.radians(ang)); u, v = (x*c - y*s + ox)*2*np.pi/cell, (x*s + y*c + oy)*2*np.pi/cell; return (.5 + .25*(np.cos(u) + np.cos(v))).astype(np.float32)       # 0-1
def comic(im, cell=11, lines=1., lo=.12, hi=.80, warm=.20, mid=SKY, edge=130):
    """photo -> flat inks: navy, shoe blue, light blue, off-white, yellow where warm light falls; dots between the steps, ink contours"""
    h, w = im.shape[:2]; s = np.uint8(cl(im)*255)
    for _ in range(4): s = cv2.bilateralFilter(s, 11, 36, 8)
    s = s.astype(np.float32)/255; g = s @ np.array([.11, .59, .30], np.float32); t = cl((g - lo)/(hi - lo)); sc = screen(h, w, cell, 22); aa = 5.0
    dot = lambda cov: cl((cov - sc)*aa + .5)[..., None]; o = np.broadcast_to(NAVY, (h, w, 3)).astype(np.float32)
    o = o + (BLUE - o)*dot((t - .10)/.16); o = o + (mid - o)*dot((t - .36)/.24); o = o + (PAPER - o)*dot((t - .66)/.20)
    wm = G(((s[..., 2] - s[..., 0]) > warm).astype(np.float32)*(t > .42), 2.2); o = o + (YEL - o)*(cl((wm - .5)*6 + .5)*cl((t - .40)*9))[..., None]
    e = G(g, 1.1) - .985*G(g, 2.6); ln = cl((-e - .0045)*edge)*lines; ln = G(cv2.morphologyEx(ln.astype(np.float32), cv2.MORPH_OPEN, np.ones((2, 2))), .6); return o*(1 - ln[..., None]) + INK*ln[..., None]
rng = np.random.default_rng(2); fib = G(rng.standard_normal((H, W)).astype(np.float32), .8); fib = fib/fib.std(); fib2 = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), sigmaX=7, sigmaY=1.2); fib2 /= fib2.std(); cloud = cv2.resize(G(rng.standard_normal((H//20, W//20)).astype(np.float32), 3), (W, H), interpolation=cv2.INTER_CUBIC); cloud /= cloud.std()
TEX = (1 + .020*fib + .016*fib2 + .022*cloud)[..., None]
ROOM = comic(clean); ROOM = ROOM*.90 + NAVY*.10
# flat rays from behind his head, so that the title sits on a bold shape
an = np.degrees(np.arctan2(yy - 790, xx - 450)); rd = np.hypot(xx - 450, yy - 790); ray = cl((np.sin(np.radians(an*11 + 12)) + .05)*14)*ss((rd - 120)/130)*cl((1180 - rd)/620); rs = screen(H, W, 15, 40); RAY = cl((ray*.80 - rs)*6 + .5)[..., None]; ROOM = ROOM*(1 - RAY*.94) + BLUE*RAY*.94
def misreg(a, d=1.3):
    """cyan plate left, magenta plate right, yellow and black in the middle"""
    o = a.copy(); o[..., 2] = cv2.warpAffine(a[..., 2], np.float32([[1, 0, -d], [0, 1, .5]]), (W, H), borderMode=cv2.BORDER_REPLICATE); o[..., 1] = cv2.warpAffine(a[..., 1], np.float32([[1, 0, d], [0, 1, -.5]]), (W, H), borderMode=cv2.BORDER_REPLICATE); return o
def over(o, L, mis=1.1):
    """put a premultiplied RGBA layer on the picture, with its own misprint"""
    if L is None: return o
    o = o.copy()
    for c, d in ((0, 0), (1, mis), (2, -mis)): P = cv2.warpAffine(L[..., [c, 3]], np.float32([[1, 0, d], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REPLICATE) if d else L[..., [c, 3]]; o[..., c] = o[..., c]*(1 - P[..., 1]) + P[..., 0]
    return o
# ---- artwork
ART = {}
def art(n):
    if n not in ART: a = cv2.imread(D + n + ".png", -1).astype(np.float32)/255; a[..., :3] *= a[..., 3:]; ART[n] = a
    return ART[n]
def place(a, x, y, s=1., r=0., sy=1.):
    """centre of the 2x artwork at (x, y)"""
    if s*.5 < .72: q = .5; a = cv2.resize(a, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    else: q = 1.
    k = s*.5/q; h, w = a.shape[:2]; c, n = np.cos(np.radians(r)), np.sin(np.radians(r)); M = np.float32([[k*c, -k*n*sy, 0], [k*n, k*c*sy, 0]]); M[:, 2] = np.array([x, y]) - M[:, :2] @ np.array([w/2 - .5, h/2 - .5]); return cl(cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC))
def fold(L, q, ang=0., curl=95):
    """peel a printed layer off: the paper folds back along a moving line, direction `ang`"""
    if L is None or q <= 0: return L
    if q >= 1: return None
    ys, xs = np.where(L[..., 3] > .02); curl = curl*min(1., 2.4*(1 - q) + .05)                   # the curl gets smaller as the piece comes off
    if not len(xs): return None
    dx, dy = np.cos(np.radians(ang)), np.sin(np.radians(ang)); s = xx*dx + yy*dy; v = xs*dx + ys*dy; f = v.max() - (v.max() - v.min() + curl)*q; keep = cl(f - s + .5)[..., None]; o = L*keep; u = f - s; on = (u > 0) & (u < curl)
    b = cv2.remap(L[..., 3], np.float32(xx + 2*u*dx), np.float32(yy + 2*u*dy), cv2.INTER_LINEAR, borderValue=0)*on; sh = cl(1 - u/(curl*1.5))*(u > 0)*.45; o[..., :3] *= (1 - sh)[..., None]; back = PAPER*(.80 + .20*np.sin(np.pi*cl(u/curl)))[..., None]; o[..., :3] = o[..., :3]*(1 - b[..., None]) + back*b[..., None]; o[..., 3] = o[..., 3]*(1 - b) + b; return o
def inside(L):
    """Reel safe area: push an oversized slam back inside x 84-952, y 276-1244"""
    ys, xs = np.where(L[..., 3] > .02); dx = max(84 - xs.min(), 0) + min(952 - xs.max(), 0); dy = max(276 - ys.min(), 0) + min(1244 - ys.max(), 0); return np.roll(L, (dy, dx), (0, 1)) if dx or dy else L
def panel(im, w, h, **k):
    """comic panel from a piece of footage: off-white border, ink frame, hard shadow"""
    m = comic(cv2.resize(im, (2*w, 2*h), interpolation=cv2.INTER_CUBIC), cell=13, **k); b, p = 18, 30; a = np.zeros((2*h + 2*p + 2*b, 2*w + 2*p + 2*b, 4), np.float32); HH, WW = a.shape[:2]
    def rect(x0, y0, x1, y1, c): a[y0:y1, x0:x1, :3] = c; a[y0:y1, x0:x1, 3] = 1
    rect(p, p, WW - 6, HH - 6, NAVY); rect(6, 6, WW - p, HH - p, INK); rect(14, 14, WW - p - 8, HH - p - 8, PAPER); rect(28, 28, WW - p - 22, HH - p - 22, INK); y, x = 36, 36; hh, ww = HH - p - 30 - y, WW - p - 30 - x; a[y:y+hh, x:x+ww, :3] = cv2.resize(m, (ww, hh), interpolation=cv2.INTER_AREA); return G(a, .6)
t0 = cv2.imread("renders/table/0000.png").astype(np.float32)/255
PAN = [panel(orig[733:803, 384:540], 430, 193, lo=.13, hi=.60, warm=9., mid=YEL, edge=260), panel(t0[962:1392, 262:692], 250, 250, lo=.10, hi=.66, warm=.27), panel(t0[1392:1752, 196:736], 300, 200, lo=.03, hi=.50, warm=.15)]
#       first frame, front stop (x, y, rot), swing-out point, resting place behind him (x, y, rot, size)
PK = [(30, (430, 1034, -3), (-60, 950), (156, 886, -8, .80)), (36, (650, 1074, 4), (1150, 960), (938, 1052, 8, .86)), (42, (440, 1050, -2), (-120, 1060), (160, 1085, 6, .84))]
def panels(d):
    """-> (behind, front) layers for drawing time d"""
    b, f = [], []
    for P, (t, c, o, r) in zip(PAN, PK):
        u = d - t
        if u < 0: continue
        if u < 8: x = {0: c[0] + 560, 2: c[0] + 120, 4: c[0], 6: c[0] - 14}[u]; f.append(place(P, x, c[1], 1., c[2] + (3 if u < 2 else 0)))
        elif u < 10: f.append(place(P, (c[0] + 2*o[0])/3, (c[1] + 2*o[1])/3, .92, c[2]*2))
        else: b.append(place(P, o[0] + (r[0] - o[0])*{10: .55, 12: .93}.get(u, 1), r[1], r[3], r[2]))
    return b, f
# ---- Sam
g = G(sam[..., :3] @ np.array([.11, .59, .30], np.float32), 2.5); fc = np.exp(-(((xx - 452)/120)**2 + ((yy - 775)/150)**2)**2); SH = cl((ss((.40 - g)/.24)*.62 - screen(H, W, 8, 45))*5 + .5)*(1 - .72*fc)*.34                    # light dots in the shadows, hardly any on the face
SAMC = np.minimum(sam[..., :3]*1.05, 1)*(1 - SH[..., None]) + NAVY*SH[..., None]
hard = (cv2.resize(G(sam[..., 3], 2.), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC) > .45).astype(np.uint8); hard = cv2.morphologyEx(hard, cv2.MORPH_CLOSE, E(6)); dist2 = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
def ink(i):
    """ink outline; thicker on the shadow side"""
    r = np.random.default_rng(60 + i); n = cv2.resize(G(r.standard_normal((H//16, W//16)).astype(np.float32), 3), (2*W, 2*H), interpolation=cv2.INTER_CUBIC); n /= n.std(); th = 2*(6.2 + 1.1*n + 2.2*cl((cv2.resize(xx, (2*W, 2*H)) - 430)/300)); return G(cv2.resize(cl(th - dist2 + .5), (W, H), interpolation=cv2.INTER_AREA), .6)
OUT = ink(0); dsam = cv2.distanceTransform((sam[..., 3] < .5).astype(np.uint8), cv2.DIST_L2, 5); SPREAD = screen(H, W, 26, 30)
AX, AY = 470, 1150
def aff(im, s, b=cv2.BORDER_CONSTANT): return im if s == 1 else cv2.warpAffine(im, np.float32([[s, 0, AX*(1-s)], [0, s, AY*(1-s)]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=b)
LET = [("S", 212, 604, -4, 10, .82), ("A", 462, 596, 2, 16, .82), ("M", 746, 602, 3, 22, .82)]
BOX = [("b0", 286, 312, -1.5, 70), ("b1", 768, 906, 2.0, 88), ("b2", 222, 986, -2.5, 106)]; ZZZ = [("z0", 836, 800, -6, 76), ("z1", 868, 745, 4, 80), ("z2", 894, 682, 10, 84)]
LOG = None                                                     # check_part_c.py sets a list here to collect every front and text layer
def note(kind, L):
    if LOG is not None and L is not None: LOG.append((kind, L[..., 3]))
    return L
def frame(n):
    l = n - A0
    if l <= 0 or l >= N - 1: return np.uint8(orig*255 + .5)
    d = min(l - l % 2, 130) if l < 142 else 130; boil = (d//4) % 3; end = cl((l - 141)/8.) if l > 141 else 0.                       # d: the drawing on screen (twos); l: smooth time
    sS = float(1 + .07*ss(l/130.)*(1 - ss(end))); sB = float(1 + .025*ss(l/130.)*(1 - ss(end))); real = cl(aff(orig, sS, cv2.BORDER_REPLICATE)); pop = lambda t, q=(1.28, .94, 1.02, 1.): q[min((d - t)//2, len(q) - 1)]
    # 1. everything behind him, as one printed sheet
    B = ROOM
    for i, (c, x, y, r, t, s) in enumerate(LET):
        if d >= t + 2: u = {2: .55, 4: 1.0, 6: 1.10}.get(d - t, 1.06); B = over(B, place(art(f"splash{i}"), x + (6 - 6*i), y - 30 + 12*(i == 1), .78*u, 14*i + {2: -8}.get(d - t, 0)), 0)
    for i, (c, x, y, r, t, s) in enumerate(LET):
        if d >= t: p = pop(t); B = over(B, note("text", inside(place(art("L_" + c), x, y, s*p, r - (7 if d == t else 0), 1.05))), 0)
    pb, pf = panels(d)
    for P in pb: B = over(B, P, 0)
    if d >= 74 and not end: B = over(B, place(art(f"act{boil}"), 540, 960), 0)
    for z, x, y, r, t in ZZZ:
        if d >= t: B = over(B, note("text", place(art(z), x, y, pop(t, (.5, 1.1, 1.)), r + [-2, 0, 2][boil]*(d < 130))), 0)
    B = cl(aff(misreg(B)*TEX, sB, cv2.BORDER_REPLICATE))
    if d <= 10: R = {0: 0, 2: 70, 4: 230, 6: 520, 8: 950, 10: 1900}[d]; m = cl(((R - aff(dsam, sS))/170. - SPREAD + .5)*5)[..., None]; o = real*(1 - m) + B*m                         # the print spreads from him in growing dots
    elif end: L = fold(np.dstack([B, np.ones((H, W), np.float32)]), float(ss(end)), -38, 150); o = real if L is None else real*(1 - L[..., 3:]) + L[..., :3]
    else: o = B
    # 2. Sam: photo, ink line, a few dots
    k = float(ss((l - 1)/7.)*(1 - ss((end - .25)/.6))); a = aff(sam[..., 3], sS)[..., None]; a = cl(a); q = (aff(OUT, sS)*k)[..., None]; o = o*(1 - q) + INK*q; o = o*(1 - a) + cl(aff(sam[..., :3]*(1 - k) + SAMC*k, sS, cv2.BORDER_REPLICATE))*a
    if k < 1: w = ss(k*1.6)*1.; o = real*(1 - w) + o*w if l < 4 or l > N - 4 else o
    # 3. in front: torn paper over the lower edge, panels passing, tape, captions
    e = lambda a_, b_: float(cl((end*8 - a_)/(b_ - a_))) if end else 0.
    if d >= 4: o = over(o, note("front", fold(place(art("paper"), 540, 1244 + {4: 760, 6: 210, 8: 40, 10: -12}.get(d, 0), 1.), e(1.5, 7.2), -84, 130)))      # peels downwards, away from his face
    for P in pf: o = over(o, note("front", P))
    if d >= 50:
        T = place(art("tape"), 528, 1141, .94, -3.6); wi = {50: 210, 52: 620, 54: 980}.get(d, 1400); edge = wi + 16*np.sign(np.sin(yy/5.5)); T = T*cl(edge - xx + .5)[..., None] if d < 56 else T; o = over(o, note("front", fold(T, e(.5, 5.5), -3.6, 110)))
    for i, (b, x, y, r, t) in enumerate(BOX):
        if d >= t: o = over(o, note("box", fold(place(art(b), x, y, pop(t, (.6, .92, 1.)), r), e(i*.5, 4 + i*.5), 180 if b == "b1" else 0, 60)))
    gr = np.random.default_rng(5000 + n).standard_normal((H, W, 1)).astype(np.float32); gr = G(gr, .95)[..., None]; w = float(ss(l/8.)*(1 - end)); return np.uint8(np.clip(o*255 + gr*(1.1*w/gr.std()) + .5, 0, 255))
if __name__ == "__main__":
    os.makedirs("renders/part1", exist_ok=True)
    for n in [j for a in sys.argv[1:] for j in (range(*map(int, a.split(":"))) if ":" in a else [int(a)])]: cv2.imwrite(f"renders/part1/{n:04d}.png", frame(n))
